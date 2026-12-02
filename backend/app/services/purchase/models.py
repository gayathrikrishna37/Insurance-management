from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, Integer, String, func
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
    status: Mapped[str] = mapped_column(String(20), default="PENDING_PAYMENT")  # PENDING_PAYMENT, ACTIVE, EXPIRED, CANCELLED
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
