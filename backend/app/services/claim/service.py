"""Claim service business logic: the claim workflow and supporting documents."""
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dates import last_months
from app.core.security import CurrentUser
from app.services.claim.models import Claim, ClaimDocument
from app.services.claim.schemas import ClaimCreate, ClaimDecision, ClaimOut
from app.services.notification import service as notification_service
from app.services.purchase import service as purchase_service
from app.services.user import service as user_service

ALLOWED_TYPES = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png"}
MAX_DOCUMENTS_PER_CLAIM = 5
OPEN_STATUSES = ("PENDING", "UNDER_REVIEW")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _upload_dir(claim_id: int) -> Path:
    path = Path(settings.UPLOAD_DIR) / "claims" / str(claim_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_claim(db: Session, claim_id: int) -> Claim:
    claim = db.get(Claim, claim_id)
    if not claim:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Claim not found")
    return claim


def get_claim_for(db: Session, claim_id: int, user: CurrentUser) -> Claim:
    """Admins can open any claim; clients only their own."""
    claim = get_claim(db, claim_id)
    if user.role != "admin" and claim.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Claim not found")
    return claim


# ---------- Client actions ----------
def submit_claim(db: Session, user: CurrentUser, data: ClaimCreate) -> Claim:
    purchase = purchase_service.get_owned_purchase(db, data.purchase_id, user.id)  # "call" to Purchase Service
    if purchase.status != "ACTIVE":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Claims can only be filed on an active policy")
    if data.amount > purchase.coverage_amount:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"Claim amount exceeds coverage of {purchase.coverage_amount:,.0f}"
        )
    if data.incident_date > date.today():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incident date cannot be in the future")
    if purchase.start_date and data.incident_date < purchase.start_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incident happened before the policy started")

    claim = Claim(
        user_id=user.id,
        purchase_id=purchase.id,
        policy_name=purchase.policy_name,
        policy_number=purchase.policy_number,
        amount=data.amount,
        incident_date=data.incident_date,
        description=data.description,
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    notification_service.notify(
        db, user.id, "Claim submitted", f"Claim #{claim.id} for {claim.policy_name} has been received."
    )
    notification_service.notify_many(
        db, user_service.get_admin_ids(db), "New claim to review",
        f"Claim #{claim.id} from {user.name} for ₹{claim.amount:,.0f}.",
    )
    notification_service.log_activity(db, user, "CLAIM_SUBMITTED", "claim", claim.id, claim.policy_name)
    return claim


async def add_documents(db: Session, user: CurrentUser, claim_id: int, files: list[UploadFile]) -> Claim:
    claim = get_claim_for(db, claim_id, user)
    if claim.user_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the claim owner can upload documents")
    if claim.status not in OPEN_STATUSES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Documents can only be added while the claim is open")
    if len(claim.documents) + len(files) > MAX_DOCUMENTS_PER_CLAIM:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"A claim can have at most {MAX_DOCUMENTS_PER_CLAIM} documents")

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    folder = _upload_dir(claim.id)
    for file in files:
        if file.content_type not in ALLOWED_TYPES:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{file.filename}: only PDF, JPG and PNG are allowed")
        content = await file.read()
        if len(content) > max_bytes:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{file.filename}: larger than {settings.MAX_UPLOAD_MB} MB")
        stored_name = f"{uuid.uuid4().hex}{ALLOWED_TYPES[file.content_type]}"  # never trust the user's filename on disk
        (folder / stored_name).write_bytes(content)
        claim.documents.append(
            ClaimDocument(
                filename=Path(file.filename or "document").name[:200],
                stored_name=stored_name,
                content_type=file.content_type,
                size_bytes=len(content),
            )
        )
    db.commit()
    db.refresh(claim)
    notification_service.log_activity(db, user, "CLAIM_DOCUMENTS_ADDED", "claim", claim.id, f"{len(files)} file(s)")
    return claim


def get_document(db: Session, user: CurrentUser, document_id: int) -> tuple[ClaimDocument, Path]:
    document = db.get(ClaimDocument, document_id)
    if not document:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    get_claim_for(db, document.claim_id, user)  # permission check
    path = Path(settings.UPLOAD_DIR) / "claims" / str(document.claim_id) / document.stored_name
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File is missing on the server")
    return document, path


# ---------- Admin workflow ----------
def start_review(db: Session, admin: CurrentUser, claim_id: int) -> Claim:
    claim = get_claim(db, claim_id)
    if claim.status != "PENDING":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only new claims can be moved to review")
    claim.status = "UNDER_REVIEW"
    claim.reviewed_at = _now()
    db.commit()
    db.refresh(claim)
    notification_service.notify(db, claim.user_id, "Claim under review", f"An officer is now reviewing claim #{claim.id}.")
    notification_service.log_activity(db, admin, "CLAIM_REVIEW_STARTED", "claim", claim.id)
    return claim


def decide(db: Session, admin: CurrentUser, claim_id: int, data: ClaimDecision) -> Claim:
    claim = get_claim(db, claim_id)
    if claim.status not in OPEN_STATUSES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Claim is already {claim.status.lower()}")
    if data.status == "REJECTED" and not (data.admin_remarks or "").strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please give a reason for rejecting the claim")

    claim.status = data.status
    claim.admin_remarks = data.admin_remarks
    claim.decided_at = _now()
    claim.reviewed_at = claim.reviewed_at or claim.decided_at
    if data.status == "APPROVED":
        approved = data.approved_amount or claim.amount
        if approved > claim.amount:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Approved amount cannot exceed the requested amount")
        claim.approved_amount = approved
    db.commit()
    db.refresh(claim)

    if claim.status == "APPROVED":
        partial = " (partially)" if claim.approved_amount < claim.amount else ""
        message = f"Claim #{claim.id} was approved{partial} for ₹{claim.approved_amount:,.0f}."
    else:
        message = f"Claim #{claim.id} was rejected. Reason: {claim.admin_remarks}"
    notification_service.notify(db, claim.user_id, f"Claim {claim.status.lower()}", message)
    notification_service.log_activity(
        db, admin, f"CLAIM_{claim.status}", "claim", claim.id,
        f"₹{claim.approved_amount:,.0f} of ₹{claim.amount:,.0f}" if claim.approved_amount else (claim.admin_remarks or ""),
    )
    return claim


def settle(db: Session, admin: CurrentUser, claim_id: int) -> Claim:
    claim = get_claim(db, claim_id)
    if claim.status != "APPROVED":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only approved claims can be settled")
    claim.status = "SETTLED"
    claim.settled_at = _now()
    db.commit()
    db.refresh(claim)
    notification_service.notify(
        db, claim.user_id, "Claim settled",
        f"₹{claim.approved_amount:,.0f} for claim #{claim.id} has been transferred to your bank account (simulated).",
    )
    notification_service.log_activity(db, admin, "CLAIM_SETTLED", "claim", claim.id, f"₹{claim.approved_amount:,.0f}")
    return claim


# ---------- Lists & stats ----------
def list_for_user(db: Session, user_id: int) -> list[Claim]:
    return list(db.scalars(select(Claim).where(Claim.user_id == user_id).order_by(Claim.id.desc())))


def list_all_with_names(db: Session, user_id: int | None = None) -> list[ClaimOut]:
    query = select(Claim).order_by(Claim.id.desc())
    if user_id is not None:
        query = query.where(Claim.user_id == user_id)
    claims = list(db.scalars(query))
    names = user_service.get_names(db, {c.user_id for c in claims})
    return [ClaimOut.model_validate(c).model_copy(update={"client_name": names.get(c.user_id)}) for c in claims]


def stats(db: Session) -> dict:
    rows = dict(db.execute(select(Claim.status, func.count()).group_by(Claim.status)).all())
    approved_amount = db.scalar(
        select(func.coalesce(func.sum(Claim.approved_amount), 0)).where(Claim.status.in_(["APPROVED", "SETTLED"]))
    )
    month_col = func.to_char(Claim.created_at, "YYYY-MM")
    monthly_rows = dict(db.execute(select(month_col, func.count()).group_by(month_col)).all())
    return {
        "total": sum(rows.values()),
        "pending": rows.get("PENDING", 0),
        "under_review": rows.get("UNDER_REVIEW", 0),
        "approved": rows.get("APPROVED", 0),
        "rejected": rows.get("REJECTED", 0),
        "settled": rows.get("SETTLED", 0),
        "approved_amount": float(approved_amount),
        "monthly": [{"month": m, "count": monthly_rows.get(m, 0)} for m in last_months()],
    }
