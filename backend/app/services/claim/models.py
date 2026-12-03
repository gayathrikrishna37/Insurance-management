from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    purchase_id: Mapped[int] = mapped_column(Integer, index=True)
    policy_name: Mapped[str] = mapped_column(String(120))
    policy_number: Mapped[str | None] = mapped_column(String(30))
    amount: Mapped[float] = mapped_column(Float)  # amount requested
    approved_amount: Mapped[float | None] = mapped_column(Float)  # may be less than requested (partial)
    incident_date: Mapped[date] = mapped_column(Date)
    description: Mapped[str] = mapped_column(Text)
    # Details from the claim form (personal info is pre-filled from the profile but can be corrected)
    claim_type: Mapped[str] = mapped_column(String(30), default="other")  # e.g. hospitalisation, theft (see assessment.py)
    claimant_name: Mapped[str | None] = mapped_column(String(100))
    claimant_phone: Mapped[str | None] = mapped_column(String(20))
    claimant_address: Mapped[str | None] = mapped_column(String(255))
    affected_name: Mapped[str | None] = mapped_column(String(100))  # the patient / insured person it happened to
    affected_relation: Mapped[str | None] = mapped_column(String(20))  # Self, Spouse, Mother...
    place: Mapped[str | None] = mapped_column(String(150))  # hospital, garage, police station or location
    decided_by: Mapped[str | None] = mapped_column(String(10))  # "AI" or "ADMIN" (None = not decided yet)
    # PENDING -> UNDER_REVIEW -> APPROVED / REJECTED ; APPROVED -> SETTLED
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    admin_remarks: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Documents belong to the claim service, so a real foreign key is fine here
    documents: Mapped[list["ClaimDocument"]] = relationship(
        back_populates="claim", lazy="selectin", order_by="ClaimDocument.id", cascade="all, delete-orphan"
    )
    assessment: Mapped["ClaimAssessment | None"] = relationship(
        back_populates="claim", lazy="selectin", uselist=False, cascade="all, delete-orphan"
    )


class ClaimDocument(Base):
    """A file (bill, photo, report) uploaded as proof for a claim."""

    __tablename__ = "claim_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(200))  # original name shown to users
    stored_name: Mapped[str] = mapped_column(String(100))  # random name on disk (safe)
    content_type: Mapped[str] = mapped_column(String(60))
    size_bytes: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20), default="other")  # bill, medical, report or other
    extracted: Mapped[dict] = mapped_column(JSON, default=dict)  # what the AI read (filled by the assessment)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    claim: Mapped[Claim] = relationship(back_populates="documents")


class ClaimAssessment(Base):
    """The automatic (AI + Python rules) assessment of a claim. One per claim; kept even after an admin override,
    so everyone can see what the AI recommended and why."""

    __tablename__ = "claim_assessments"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id", ondelete="CASCADE"), unique=True)
    recommendation: Mapped[str] = mapped_column(String(20))  # APPROVED, REJECTED or MANUAL_REVIEW
    reasons: Mapped[list] = mapped_column(JSON, default=list)  # plain-English reasons (shown to client and admin)
    checks: Mapped[list] = mapped_column(JSON, default=list)  # [{"name", "result": pass/fail/unsure, "detail"}]
    bill_total: Mapped[float | None] = mapped_column(Float)  # sum of the bill totals the AI read
    remaining_cover: Mapped[float] = mapped_column(Float)  # sum insured minus earlier approved claims
    payout: Mapped[float | None] = mapped_column(Float)  # what Python calculated could be paid
    coverage_verdict: Mapped[str | None] = mapped_column(String(20))  # from Policy Help: likely_covered / ...
    coverage_reason: Mapped[str | None] = mapped_column(Text)
    coverage_sources: Mapped[list] = mapped_column(JSON, default=list)  # "Document · section · page" citations
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    claim: Mapped[Claim] = relationship(back_populates="assessment")
