"""Purchase service business logic, including the KYC document check before payment.
Talks to Policy, User and Notification services only through their service functions."""
import calendar
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core import documents
from app.core.config import settings
from app.core.security import CurrentUser
from app.services.notification import service as notification_service
from app.services.policy import service as policy_service
from app.services.purchase import kyc
from app.services.purchase.models import Purchase, PurchaseDocument, PurchaseVerification
from app.services.purchase.schemas import (PurchaseCreate, PurchaseDocumentOut, PurchaseOut, RequiredDocument,
                                           VerificationOut, VerificationOverride)
from app.services.user import service as user_service

RENEWAL_WINDOW_DAYS = 30


def add_months(start: date, months: int) -> date:
    month_index = start.month - 1 + months
    year, month = start.year + month_index // 12, month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _expire_old_policies(db: Session) -> None:
    """Policies whose end date has passed become EXPIRED (checked whenever lists are loaded)."""
    db.execute(
        update(Purchase)
        .where(Purchase.status == "ACTIVE", Purchase.end_date < date.today())
        .values(status="EXPIRED")
    )
    db.commit()


def _new_purchase(db: Session, user_id: int, policy_id: int, age: int, members: int,
                  coverage: float | None, nominee_name: str, nominee_relation: str,
                  renewed_from_id: int | None = None, status_: str = "PENDING_VERIFICATION") -> Purchase:
    policy = policy_service.get_active_policy(db, policy_id)  # "call" to Policy Service
    quote = policy_service.calculate_quote(policy, age, members, coverage)  # server decides the price
    purchase = Purchase(
        user_id=user_id,
        policy_id=policy.id,
        policy_name=policy.name,
        category=policy.category,
        premium=quote["total_premium"],
        coverage_amount=quote["coverage_amount"],
        duration_months=policy.duration_months,
        insured_age=age,
        members=quote["members"],
        nominee_name=nominee_name,
        nominee_relation=nominee_relation,
        renewed_from_id=renewed_from_id,
        status=status_,
    )
    db.add(purchase)
    db.flush()  # gives us purchase.id so we can build the policy number
    purchase.policy_number = f"SL-{date.today().year}-{purchase.id:06d}"
    db.commit()
    db.refresh(purchase)
    return purchase


def create_purchase(db: Session, user: CurrentUser, data: PurchaseCreate) -> Purchase:
    purchase = _new_purchase(
        db, user.id, data.policy_id, data.age, data.members, data.coverage_amount,
        data.nominee_name, data.nominee_relation,
    )
    notification_service.log_activity(db, user, "POLICY_PURCHASED", "purchase", purchase.id, purchase.policy_number)
    return purchase


def renew_purchase(db: Session, user: CurrentUser, purchase_id: int) -> Purchase:
    old = get_owned_purchase(db, purchase_id, user.id)
    _expire_old_policies(db)
    db.refresh(old)
    if old.status not in ("ACTIVE", "EXPIRED"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only active or expired policies can be renewed")
    if old.status == "ACTIVE" and (old.end_date - date.today()).days > RENEWAL_WINDOW_DAYS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Renewal opens {RENEWAL_WINDOW_DAYS} days before expiry")
    existing = db.scalar(select(Purchase).where(Purchase.renewed_from_id == old.id, Purchase.status != "CANCELLED"))
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, f"A renewal already exists ({existing.policy_number})")
    renewal = _new_purchase(
        db, user.id, old.policy_id, old.insured_age, old.members, old.coverage_amount,
        old.nominee_name, old.nominee_relation, renewed_from_id=old.id,
        status_="PENDING_PAYMENT",  # the client was already verified when buying the original policy
    )
    notification_service.log_activity(db, user, "POLICY_RENEWAL_STARTED", "purchase", renewal.id, renewal.policy_number)
    return renewal


def get_purchase(db: Session, purchase_id: int) -> Purchase:
    purchase = db.get(Purchase, purchase_id)
    if not purchase:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Purchase not found")
    return purchase


def get_owned_purchase(db: Session, purchase_id: int, user_id: int) -> Purchase:
    purchase = get_purchase(db, purchase_id)
    if purchase.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Purchase not found")
    return purchase


def activate_purchase(db: Session, purchase_id: int) -> Purchase:
    """Called by the Payment Service after a successful payment."""
    purchase = get_purchase(db, purchase_id)
    start = date.today()
    if purchase.renewed_from_id:  # a renewal starts the day after the old policy ends
        old = db.get(Purchase, purchase.renewed_from_id)
        if old and old.end_date and old.end_date >= start:
            start = old.end_date + timedelta(days=1)
    purchase.status = "ACTIVE"
    purchase.start_date = start
    purchase.end_date = add_months(start, purchase.duration_months) - timedelta(days=1)
    db.commit()
    db.refresh(purchase)
    notification_service.notify(
        db, purchase.user_id, "Policy activated",
        f"{purchase.policy_name} ({purchase.policy_number}) is active from {purchase.start_date} to {purchase.end_date}.",
    )
    return purchase


def cancel_purchase(db: Session, purchase_id: int) -> Purchase:
    """Called by the Payment Service when a payment is refunded."""
    purchase = get_purchase(db, purchase_id)
    purchase.status = "CANCELLED"
    db.commit()
    db.refresh(purchase)
    notification_service.notify(
        db, purchase.user_id, "Policy cancelled",
        f"{purchase.policy_name} ({purchase.policy_number}) was cancelled and the premium refunded.",
    )
    return purchase


def list_for_user(db: Session, user_id: int) -> list[Purchase]:
    _expire_old_policies(db)
    query = select(Purchase).where(Purchase.user_id == user_id).order_by(Purchase.id.desc())
    return list(db.scalars(query))


def list_active_for_user(db: Session, user_id: int) -> list[Purchase]:
    """Only this user's ACTIVE policies (expires overdue ones first). Used by the Assistant service."""
    _expire_old_policies(db)
    query = select(Purchase).where(Purchase.user_id == user_id, Purchase.status == "ACTIVE")
    return list(db.scalars(query))


def list_all_with_names(db: Session, user_id: int | None = None) -> list[PurchaseOut]:
    _expire_old_policies(db)
    query = select(Purchase).order_by(Purchase.id.desc())
    if user_id is not None:
        query = query.where(Purchase.user_id == user_id)
    purchases = list(db.scalars(query))
    names = user_service.get_names(db, {p.user_id for p in purchases})  # "call" to User Service
    return [
        PurchaseOut.model_validate(p).model_copy(update={"client_name": names.get(p.user_id)})
        for p in purchases
    ]


def stats(db: Session) -> dict:
    _expire_old_policies(db)
    rows = dict(db.execute(select(Purchase.status, func.count()).group_by(Purchase.status)).all())
    by_category = db.execute(
        select(Purchase.category, func.count())
        .where(Purchase.status.in_(["ACTIVE", "EXPIRED"]))
        .group_by(Purchase.category)
        .order_by(func.count().desc())
    ).all()
    return {
        "total": sum(rows.values()),
        "active": rows.get("ACTIVE", 0),
        "pending_payment": rows.get("PENDING_PAYMENT", 0),
        "expired": rows.get("EXPIRED", 0),
        "cancelled": rows.get("CANCELLED", 0),
        "manual_review": rows.get("MANUAL_REVIEW", 0),
        "by_category": [{"category": c, "count": n} for c, n in by_category],
    }


# ---------- KYC: documents checked before payment ----------
KYC_UPLOAD_STATUSES = ("PENDING_VERIFICATION", "KYC_REJECTED")  # when the client may (re)upload documents
OVERRIDE_STATUSES = ("MANUAL_REVIEW", "KYC_REJECTED", "PENDING_PAYMENT")  # when an admin may change the decision
STATUS_AFTER = {"APPROVED": "PENDING_PAYMENT", "REJECTED": "KYC_REJECTED", "MANUAL_REVIEW": "MANUAL_REVIEW"}


def _kyc_dir(purchase_id: int) -> Path:
    path = Path(settings.UPLOAD_DIR) / "kyc" / str(purchase_id)  # private: served only after a permission check
    path.mkdir(parents=True, exist_ok=True)
    return path


def _read_upload(slot: str, file: UploadFile) -> tuple[str, str, str, bytes]:
    """Checks type and size of one uploaded file. Returns (slot, original name, content type, bytes)."""
    content = file.file.read()
    if not documents.is_allowed(file.content_type, content):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{file.filename}: only PDF, JPG and PNG files are allowed")
    if len(content) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{file.filename}: larger than {settings.MAX_UPLOAD_MB} MB")
    return slot, Path(file.filename or "document").name[:200], file.content_type, content


def _verification(db: Session, purchase_id: int) -> PurchaseVerification | None:
    return db.scalar(select(PurchaseVerification).where(PurchaseVerification.purchase_id == purchase_id))


def _documents(db: Session, purchase_id: int) -> list[PurchaseDocument]:
    query = select(PurchaseDocument).where(PurchaseDocument.purchase_id == purchase_id).order_by(PurchaseDocument.id)
    return list(db.scalars(query))


def _verification_out(db: Session, purchase: Purchase, client_name: str | None = None) -> VerificationOut:
    v = _verification(db, purchase.id)
    return VerificationOut(
        purchase_id=purchase.id, policy_number=purchase.policy_number, policy_name=purchase.policy_name,
        category=purchase.category, insured_age=purchase.insured_age, members=purchase.members,
        purchase_status=purchase.status, client_name=client_name,
        required_documents=[RequiredDocument(slot=s, label=kyc.SLOTS[s]) for s in kyc.required_slots(purchase.category)],
        decision=v.decision if v else None, reasons=v.reasons if v else [], decided_by=v.decided_by if v else None,
        admin_remarks=v.admin_remarks if v else None, attempts=v.attempts if v else 0,
        decided_at=v.decided_at if v else None,
        documents=[PurchaseDocumentOut.model_validate(d) for d in _documents(db, purchase.id)],
    )


def submit_kyc(db: Session, user: CurrentUser, purchase_id: int,
               files: dict[str, UploadFile | None]) -> VerificationOut:
    """Client uploads the documents for a new purchase. The AI reads each one, Python checks the fields,
    and the purchase moves to PENDING_PAYMENT (approved), KYC_REJECTED or MANUAL_REVIEW. Takes ~5-10 s per file."""
    purchase = get_owned_purchase(db, purchase_id, user.id)
    if purchase.status not in KYC_UPLOAD_STATUSES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Documents cannot be uploaded now (the purchase is "
                                                         f"{purchase.status.replace('_', ' ').lower()})")
    slots = kyc.required_slots(purchase.category)
    missing = [kyc.SLOTS[s] for s in slots if files.get(s) is None]
    if missing:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please upload: " + "; ".join(missing))
    uploads = [_read_upload(slot, files[slot]) for slot in slots]  # validate everything before storing anything

    profile_name = user_service.get_user(db, user.id).full_name  # "call" to User Service
    today = date.today()
    old_documents = _documents(db, purchase.id)  # only the latest upload counts: the old ones are replaced
    old_files = [_kyc_dir(purchase.id) / d.stored_name for d in old_documents]
    for old in old_documents:
        db.delete(old)

    all_checks: list[kyc.Check] = []
    new_files: list[tuple[Path, bytes]] = []
    for slot, filename, content_type, content in uploads:
        pdf_text = documents.pdf_text(content) if content_type == "application/pdf" else None
        reading = kyc.read_document(content, content_type, pdf_text)  # AI reads (never decides)
        checks = kyc.check_document(slot, reading, profile_name=profile_name, insured_age=purchase.insured_age,
                                    members=purchase.members, today=today)  # Python decides
        all_checks += checks
        extracted = {}
        if reading is not None:
            extracted = reading.model_dump()
            extracted["id_number"] = kyc.mask_id(reading.document_type, reading.id_number)  # never store full Aadhaar
        stored_name = f"{uuid.uuid4().hex}{documents.extension(content_type)}"  # never trust the user's filename
        new_files.append((_kyc_dir(purchase.id) / stored_name, content))
        db.add(PurchaseDocument(purchase_id=purchase.id, slot=slot, filename=filename, stored_name=stored_name,
                                content_type=content_type, size_bytes=len(content), extracted=extracted,
                                checks=[c.as_dict() for c in checks]))

    decision, reasons = kyc.decide(all_checks)
    verification = _verification(db, purchase.id) or PurchaseVerification(purchase_id=purchase.id, attempts=0)
    db.add(verification)
    verification.decision, verification.reasons, verification.decided_by = decision, reasons, "AI"
    verification.admin_remarks, verification.attempts = None, verification.attempts + 1
    verification.decided_at = datetime.now(timezone.utc)
    purchase.status = STATUS_AFTER[decision]
    for path, content in new_files:
        path.write_bytes(content)
    db.commit()
    for path in old_files:
        path.unlink(missing_ok=True)

    _tell_client_about_kyc(db, purchase, decision, reasons)
    if decision == "MANUAL_REVIEW":
        notification_service.notify_many(db, user_service.get_admin_ids(db), "KYC documents to review",
                                         f"{purchase.policy_number} ({purchase.policy_name}) needs a manual check.")
    # Only the decision is logged, never what is written on the documents
    notification_service.log_activity(db, user, f"KYC_{decision}", "purchase", purchase.id,
                                      f"{purchase.policy_number} (checked by AI)")
    return _verification_out(db, purchase)


def _tell_client_about_kyc(db: Session, purchase: Purchase, decision: str, reasons: list[str]) -> None:
    titles = {"APPROVED": "Documents verified", "REJECTED": "Documents not accepted",
              "MANUAL_REVIEW": "Documents under review"}
    messages = {
        "APPROVED": f"Your documents for {purchase.policy_name} ({purchase.policy_number}) are verified. "
                    "You can now pay to activate the policy.",
        "REJECTED": f"We could not accept the documents for {purchase.policy_number}: {' '.join(reasons)} "
                    "You can upload new documents from My Policies.",
        "MANUAL_REVIEW": f"Our team is checking the documents for {purchase.policy_number}. "
                         "We will notify you when it is done (usually within one working day).",
    }
    notification_service.notify(db, purchase.user_id, titles[decision], messages[decision])


def get_verification(db: Session, user: CurrentUser, purchase_id: int) -> VerificationOut:
    """The KYC status of one purchase, for its owner or an admin (others get 404)."""
    if user.role == "admin":
        purchase = get_purchase(db, purchase_id)
        return _verification_out(db, purchase, user_service.get_names(db, {purchase.user_id}).get(purchase.user_id))
    return _verification_out(db, get_owned_purchase(db, purchase_id, user.id))


def list_verifications(db: Session) -> list[VerificationOut]:
    """Admin queue: every purchase whose documents were checked; the ones waiting for an admin come first."""
    purchase_ids = db.scalars(select(PurchaseVerification.purchase_id).order_by(PurchaseVerification.decided_at.desc()))
    purchases = [db.get(Purchase, pid) for pid in purchase_ids]
    names = user_service.get_names(db, {p.user_id for p in purchases})
    result = [_verification_out(db, p, names.get(p.user_id)) for p in purchases]
    return sorted(result, key=lambda v: v.purchase_status != "MANUAL_REVIEW")  # sorted() keeps newest-first otherwise


def override_verification(db: Session, admin: CurrentUser, purchase_id: int,
                          data: VerificationOverride) -> VerificationOut:
    """An admin approves or rejects, replacing the AI decision (only before the policy is paid for)."""
    purchase = get_purchase(db, purchase_id)
    verification = _verification(db, purchase.id)
    if verification is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No documents have been uploaded for this purchase yet")
    if purchase.status not in OVERRIDE_STATUSES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The decision can no longer be changed (the purchase is "
                                                         f"{purchase.status.replace('_', ' ').lower()})")
    remarks = (data.remarks or "").strip()
    if data.decision == "REJECTED" and not remarks:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please give a reason for rejecting the documents")
    verification.decision, verification.decided_by = data.decision, "ADMIN"
    verification.admin_remarks = remarks or None
    verification.reasons = [remarks] if remarks else ["Approved by our verification team."]
    verification.decided_at = datetime.now(timezone.utc)
    purchase.status = STATUS_AFTER[data.decision]
    db.commit()
    _tell_client_about_kyc(db, purchase, data.decision, verification.reasons)
    notification_service.log_activity(db, admin, f"KYC_OVERRIDE_{data.decision}", "purchase", purchase.id,
                                      purchase.policy_number)
    return get_verification(db, admin, purchase.id)


def get_kyc_document(db: Session, user: CurrentUser, document_id: int) -> tuple[PurchaseDocument, Path]:
    document = db.get(PurchaseDocument, document_id)
    if not document:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    get_verification(db, user, document.purchase_id)  # permission check: the owner or an admin, else 404
    path = _kyc_dir(document.purchase_id) / document.stored_name
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File is missing on the server")
    return document, path
