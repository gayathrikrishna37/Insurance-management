from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text, func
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


class ClaimDocument(Base):
    """A file (bill, photo, report) uploaded as proof for a claim."""

    __tablename__ = "claim_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(200))  # original name shown to users
    stored_name: Mapped[str] = mapped_column(String(100))  # random name on disk (safe)
    content_type: Mapped[str] = mapped_column(String(60))
    size_bytes: Mapped[int] = mapped_column(Integer)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    claim: Mapped[Claim] = relationship(back_populates="documents")
