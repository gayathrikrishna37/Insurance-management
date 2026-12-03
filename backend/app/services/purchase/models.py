from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Purchase(Base):
    __tablename__ = "purchases"

    id: Mapped[int] = mapped_column(primary_key=True)
    policy_number: Mapped[str | None] = mapped_column(String(30), unique=True)  # e.g. SL-2026-000012
    user_id: Mapped[int] = mapped_column(Integer, index=True)  # plain IDs: no cross-service FKs
    policy_id: Mapped[int] = mapped_column(Integer, index=True)
    # Snapshot of policy details at time of purchase (the policy may change later)
    policy_name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(30))
    premium: Mapped[float] = mapped_column(Float)  # total payable incl. loadings + GST
    coverage_amount: Mapped[float] = mapped_column(Float)
    duration_months: Mapped[int] = mapped_column(Integer)
    # Details collected in the purchase wizard
    insured_age: Mapped[int] = mapped_column(Integer)
    members: Mapped[int] = mapped_column(Integer, default=1)
    nominee_name: Mapped[str] = mapped_column(String(100))
    nominee_relation: Mapped[str] = mapped_column(String(30))
    renewed_from_id: Mapped[int | None] = mapped_column(Integer)
    # New purchase:  PENDING_VERIFICATION -> (KYC check) -> PENDING_PAYMENT | MANUAL_REVIEW | KYC_REJECTED
    # then:          PENDING_PAYMENT -> (paid) -> ACTIVE -> EXPIRED ; refunded -> CANCELLED
    # A renewal skips KYC (the client was verified on the first purchase) and starts at PENDING_PAYMENT.
    status: Mapped[str] = mapped_column(String(20), default="PENDING_PAYMENT")
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseDocument(Base):
    """A KYC file uploaded for a purchase (ID proof, vehicle RC...), plus what the AI read from it
    and the result of each Python check. Only the latest upload per purchase is kept."""

    __tablename__ = "purchase_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Same service, so a real foreign key is fine: deleting a purchase deletes its documents
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id", ondelete="CASCADE"), index=True)
    slot: Mapped[str] = mapped_column(String(20))  # which requirement it answers: "id_proof", "vehicle_rc"
    filename: Mapped[str] = mapped_column(String(200))  # original name shown to users
    stored_name: Mapped[str] = mapped_column(String(100))  # random name on disk (safe)
    content_type: Mapped[str] = mapped_column(String(60))
    size_bytes: Mapped[int] = mapped_column(Integer)
    extracted: Mapped[dict] = mapped_column(JSON, default=dict)  # fields read by the AI (Aadhaar masked to last 4)
    checks: Mapped[list] = mapped_column(JSON, default=list)  # [{"name", "result": pass/fail/unsure, "detail"}]
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseVerification(Base):
    """The KYC decision for one purchase. decided_by is "AI" for the automatic check, "ADMIN" after an override."""

    __tablename__ = "purchase_verifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id", ondelete="CASCADE"), unique=True)
    decision: Mapped[str] = mapped_column(String(20))  # APPROVED, REJECTED, MANUAL_REVIEW
    reasons: Mapped[list] = mapped_column(JSON, default=list)  # plain-English reasons shown to client and admin
    decided_by: Mapped[str] = mapped_column(String(10), default="AI")  # AI or ADMIN
    admin_remarks: Mapped[str | None] = mapped_column(String(500))
    attempts: Mapped[int] = mapped_column(Integer, default=0)  # how many times documents were uploaded
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
