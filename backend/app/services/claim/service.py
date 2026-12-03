"""Claim service business logic: the claim workflow, supporting documents and the automatic (AI) assessment.
The AI decides basic claims; complex ones go to an admin, who can override any decision until it is settled."""
import logging
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import documents
from app.core.config import settings
from app.core.dates import last_months
from app.core.security import CurrentUser
from app.services.assistant import service as assistant_service
from app.services.claim import assessment
from app.services.claim.models import Claim, ClaimAssessment, ClaimDocument
from app.services.claim.schemas import ClaimCreate, ClaimDecision, ClaimOut
from app.services.notification import service as notification_service
from app.services.purchase import service as purchase_service
from app.services.user import service as user_service

log = logging.getLogger(__name__)

MAX_DOCUMENTS_PER_CLAIM = 8
OPEN_STATUSES = ("PENDING", "UNDER_REVIEW")
DECIDABLE_STATUSES = ("PENDING", "UNDER_REVIEW", "APPROVED", "REJECTED")  # an admin may override until SETTLED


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
def _check_incident_date(purchase, incident_date: date) -> None:
    if incident_date > date.today():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incident date cannot be in the future")
    if purchase.start_date and incident_date < purchase.start_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incident happened before the policy started")
    if purchase.end_date and incident_date > purchase.end_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incident happened after the policy ended")


def submit_claim(db: Session, user: CurrentUser, data: ClaimCreate) -> Claim:
    purchase = purchase_service.get_owned_purchase(db, data.purchase_id, user.id)  # "call" to Purchase Service
    if purchase.status != "ACTIVE":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Claims can only be filed on an active policy")
    if data.amount > purchase.coverage_amount:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"Claim amount exceeds coverage of {purchase.coverage_amount:,.0f}"
        )
    _check_incident_date(purchase, data.incident_date)
    ctype = assessment.claim_type(purchase.category, data.claim_type)
    if ctype is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown claim type for a {purchase.category} policy")
    affected_name = (data.affected_name or "").strip()
    if data.affected_relation == "Self" or not ctype.about_person:
        affected_name = data.claimant_name.strip()
    elif len(affected_name) < 2:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please enter the name of the person this happened to")

    claim = Claim(
        user_id=user.id,
        purchase_id=purchase.id,
        policy_name=purchase.policy_name,
        policy_number=purchase.policy_number,
        amount=data.amount,
        incident_date=data.incident_date,
        description=data.description,
        claim_type=data.claim_type,
        claimant_name=data.claimant_name.strip(),
        claimant_phone=(data.claimant_phone or "").strip() or None,
        claimant_address=(data.claimant_address or "").strip() or None,
        affected_name=affected_name,
        affected_relation=data.affected_relation if ctype.about_person else "Self",
        place=(data.place or "").strip() or None,
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    notification_service.notify(
        db, user.id, "Claim submitted", f"Claim #{claim.id} for {claim.policy_name} has been received."
    )
    notification_service.log_activity(db, user, "CLAIM_SUBMITTED", "claim", claim.id, claim.policy_name)
    return claim


async def add_documents(db: Session, user: CurrentUser, claim_id: int, files: list[UploadFile],
                        kind: str = "other") -> Claim:
    """kind = which box the files were uploaded in: bill, medical, report or other."""
    if kind not in assessment.DOCUMENT_KINDS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown document kind")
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
        content = await file.read()
        if not documents.is_allowed(file.content_type, content):  # declared type AND the file's first bytes
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{file.filename}: only PDF, JPG and PNG are allowed")
        if len(content) > max_bytes:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{file.filename}: larger than {settings.MAX_UPLOAD_MB} MB")
        stored_name = f"{uuid.uuid4().hex}{documents.extension(file.content_type)}"  # never trust the user's filename
        (folder / stored_name).write_bytes(content)
        claim.documents.append(
            ClaimDocument(
                filename=Path(file.filename or "document").name[:200],
                stored_name=stored_name,
                content_type=file.content_type,
                size_bytes=len(content),
                kind=kind,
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


# ---------- Automatic assessment (AI reads + Policy Help + Python rules) ----------
def claim_types() -> dict:
    """The claim types per plan category and the documents each needs (used to build the claim form)."""
    return {
        "by_category": {
            category: [{"key": key, "label": t.label, "needs": list(t.needs), "about_person": t.about_person,
                        "always_review": t.always_review} for key, t in types.items()]
            for category, types in assessment.CLAIM_TYPES.items()
        },
        "document_kinds": [{"key": k, "label": v} for k, v in assessment.DOCUMENT_KINDS.items()],
        "auto_approve_limit": settings.CLAIM_AUTO_APPROVE_LIMIT,
    }


def _claim_facts(db: Session, claim: Claim, purchase) -> assessment.ClaimFacts:
    """Collects the numbers the checks need: earlier payouts on this policy and the client's claim history."""
    others = [c for c in list_for_user(db, claim.user_id) if c.id != claim.id and c.status != "REJECTED"]
    year_ago = _now() - timedelta(days=365)
    return assessment.ClaimFacts(
        category=purchase.category, type_key=claim.claim_type, amount=claim.amount,
        incident_date=claim.incident_date, affected_name=claim.affected_name or claim.claimant_name or "",
        affected_relation=claim.affected_relation or "Self", members=purchase.members,
        coverage_amount=purchase.coverage_amount,
        already_approved=sum(c.approved_amount or 0 for c in others
                             if c.purchase_id == purchase.id and c.status in ("APPROVED", "SETTLED")),
        recent_claims=sum(1 for c in others if c.purchase_id == purchase.id and c.created_at >= year_ago),
        possible_duplicate=any(_same_incident(c, claim) for c in others),
    )


def _same_incident(other: Claim, claim: Claim) -> bool:
    """Same policy, same kind of claim, same person and (almost) the same day = maybe claimed twice."""
    return (other.purchase_id == claim.purchase_id and other.claim_type == claim.claim_type
            and assessment.same_person(other.affected_name or "", claim.affected_name or "")
            and abs((other.incident_date - claim.incident_date).days) <= 1)


def _situation(claim: Claim, ctype: assessment.ClaimType, readings: list[assessment.ClaimDocReading | None],
               purchase) -> str:
    """The claim described in words for Policy Help (who, what happened, what the medical documents say).
    The policy start date is included so the model does not hedge about waiting periods (Python checks them)."""
    who = "the policy holder" if (claim.affected_relation or "Self") == "Self" else \
        f"the policy holder's {claim.affected_relation.lower()}"
    facts = sorted({r.diagnosis_or_cause for r in readings if r and r.readable and r.diagnosis_or_cause})
    text = (f"Claim for: {ctype.label}. It happened to {who} on {claim.incident_date:%d %b %Y}"
            f" (the policy started on {purchase.start_date:%d %b %Y}"
            + (f" and covers {purchase.members} people; our system has already checked that this person is one of them"
               if purchase.members > 1 and who != "the policy holder" else "")
            + f"). {claim.description}")
    if claim.place:
        text += f" Place: {claim.place}."
    if facts:
        text += " The documents mention: " + "; ".join(facts)[:500] + "."
    return text


def _coverage(db: Session, claim: Claim, situation: str) -> dict | None:
    try:  # "call" to the Assistant Service (Policy Help engine)
        return assistant_service.assess_claim_coverage(db, claim.user_id, claim.purchase_id, situation,
                                                       claim.incident_date)
    except HTTPException as exc:  # assistant / AI offline: an admin checks the policy wording instead
        log.warning("Claim %s: coverage check unavailable (%s)", claim.id, exc.status_code)
        return None


def _read_documents(claim: Claim) -> list[assessment.DocInput]:
    """The AI reads every uploaded file; what it read is also saved on the document (for the admin)."""
    docs = []
    for doc in claim.documents:
        content = (_upload_dir(claim.id) / doc.stored_name).read_bytes()
        pdf_text = documents.pdf_text(content) if doc.content_type == "application/pdf" else None
        reading = assessment.read_document(content, doc.content_type, pdf_text)
        doc.extracted = reading.model_dump() if reading else {}
        docs.append(assessment.DocInput(kind=doc.kind, filename=doc.filename, reading=reading))
    return docs


def assess(db: Session, user: CurrentUser, claim_id: int) -> Claim:
    """Runs the automatic assessment of a new claim (after its documents are uploaded). Takes ~10-20 s.
    APPROVED / REJECTED are final unless an admin overrides; MANUAL_REVIEW puts the claim UNDER_REVIEW for an admin."""
    claim = get_claim_for(db, claim_id, user)
    if claim.user_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the claim owner can submit it for assessment")
    if claim.status != "PENDING":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This claim has already been assessed")
    purchase = purchase_service.get_owned_purchase(db, claim.purchase_id, user.id)  # "call" to Purchase Service
    ctype = assessment.claim_type(purchase.category, claim.claim_type)
    if ctype is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This claim has no valid claim type")
    missing = [assessment.DOCUMENT_KINDS[k] for k in ctype.needs if not any(d.kind == k for d in claim.documents)]
    if missing:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please upload: " + "; ".join(missing))

    docs = _read_documents(claim)  # 1. READ every document (AI)

    # 2. COVERAGE (Policy Help engine, judged on the incident date)
    coverage = _coverage(db, claim, _situation(claim, ctype, [d.reading for d in docs], purchase))

    # 3. DECIDE (Python)
    facts = _claim_facts(db, claim, purchase)
    amount_list, payout, total = assessment.amount_checks(docs, facts, settings.CLAIM_AUTO_APPROVE_LIMIT)
    checks = (assessment.person_check(facts) + [assessment.coverage_check(coverage)]
              + assessment.document_checks(docs, facts) + amount_list + assessment.history_checks(facts))
    recommendation, reasons = assessment.decide(checks, ctype)

    claim.assessment = ClaimAssessment(
        recommendation=recommendation, reasons=reasons, checks=[c.as_dict() for c in checks],
        bill_total=total or None, remaining_cover=max(0.0, facts.coverage_amount - facts.already_approved),
        payout=payout, coverage_verdict=coverage["verdict"] if coverage else None,
        coverage_reason=coverage["reason"] if coverage else None,
        coverage_sources=coverage["sources"] if coverage else [],
    )
    claim.reviewed_at = _now()
    if recommendation == "MANUAL_REVIEW":
        claim.status = "UNDER_REVIEW"
    else:
        claim.status, claim.decided_by, claim.decided_at = recommendation, "AI", _now()
        claim.approved_amount = payout if recommendation == "APPROVED" else None
        claim.admin_remarks = " ".join(reasons)[:500]
    db.commit()
    db.refresh(claim)
    _tell_about_assessment(db, claim, reasons)
    # The activity log gets the outcome only, never the medical details
    notification_service.log_activity(db, user, f"CLAIM_AI_{recommendation}", "claim", claim.id,
                                      f"₹{claim.approved_amount:,.0f}" if claim.approved_amount else claim.policy_name)
    return claim


def _tell_about_assessment(db: Session, claim: Claim, reasons: list[str]) -> None:
    if claim.status == "APPROVED":
        partial = " (partially)" if claim.approved_amount < claim.amount else ""
        notification_service.notify(db, claim.user_id, "Claim approved",
                                    f"Claim #{claim.id} was approved{partial} for ₹{claim.approved_amount:,.0f}. "
                                    "The payment will be made shortly.")
    elif claim.status == "REJECTED":
        notification_service.notify(db, claim.user_id, "Claim rejected",
                                    f"Claim #{claim.id} was not accepted: {' '.join(reasons)} "
                                    "Contact Help & Support if you think this is wrong.")
    else:
        notification_service.notify(db, claim.user_id, "Claim under review",
                                    f"Claim #{claim.id} needs a check by our claims team. We will let you know soon.")
        notification_service.notify_many(db, user_service.get_admin_ids(db), "Claim needs review",
                                         f"Claim #{claim.id} ({claim.policy_name}, ₹{claim.amount:,.0f}) "
                                         "was sent to the claims desk by the AI.")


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
    """The admin's decision. It can also REPLACE an earlier decision (the AI's or another admin's) at any time
    until the claim is settled, because after settlement the money has been paid."""
    claim = get_claim(db, claim_id)
    if claim.status not in DECIDABLE_STATUSES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Claim is already {claim.status.lower()} and cannot be changed")
    if data.status == "REJECTED" and not (data.admin_remarks or "").strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please give a reason for rejecting the claim")
    approved = None
    if data.status == "APPROVED":
        approved = data.approved_amount or claim.amount
        if approved > claim.amount:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Approved amount cannot exceed the requested amount")
    replaced = claim.status in ("APPROVED", "REJECTED")  # overriding a decision that was already made

    claim.status = data.status
    claim.admin_remarks = data.admin_remarks
    claim.approved_amount = approved
    claim.decided_by = "ADMIN"
    claim.decided_at = _now()
    claim.reviewed_at = claim.reviewed_at or claim.decided_at
    db.commit()
    db.refresh(claim)

    if claim.status == "APPROVED":
        partial = " (partially)" if claim.approved_amount < claim.amount else ""
        message = f"Claim #{claim.id} was approved{partial} for ₹{claim.approved_amount:,.0f} by our claims team."
    else:
        message = f"Claim #{claim.id} was rejected by our claims team. Reason: {claim.admin_remarks}"
    if replaced:
        message += " This replaces the earlier decision."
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
