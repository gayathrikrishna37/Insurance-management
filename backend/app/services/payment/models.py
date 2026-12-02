from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    policy_name: Mapped[str] = mapped_column(String(120))
    policy_number: Mapped[str | None] = mapped_column(String(30))
    amount: Mapped[float] = mapped_column(Float)
    method: Mapped[str] = mapped_column(String(20))  # CARD, UPI, NETBANKING
    method_detail: Mapped[str] = mapped_column(String(60), default="")  # masked: "Card •••• 4242"
    status: Mapped[str] = mapped_column(String(20), default="SUCCESS")  # SUCCESS, FAILED, REFUNDED
    failure_reason: Mapped[str | None] = mapped_column(String(200))
    transaction_id: Mapped[str] = mapped_column(String(40), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
