from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PaymentCreate(BaseModel):
    """The full card number never reaches the server — only the last 4 digits (good security practice)."""

    purchase_id: int
    method: Literal["CARD", "UPI", "NETBANKING"]
    card_last4: str | None = Field(default=None, pattern=r"^\d{4}$")
    upi_id: str | None = Field(default=None, pattern=r"^[\w.\-]{2,}@[A-Za-z]{2,}$")
    bank: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def check_method_details(self):
        required = {"CARD": self.card_last4, "UPI": self.upi_id, "NETBANKING": self.bank}
        if not required[self.method]:
            raise ValueError(f"Payment details are missing for {self.method}")
        return self


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_id: int
    user_id: int
    policy_name: str
    policy_number: str | None
    amount: float
    method: str
    method_detail: str
    status: str
    failure_reason: str | None
    transaction_id: str
    created_at: datetime
    client_name: str | None = None


class MonthAmount(BaseModel):
    month: str  # "2026-11"
    amount: float


class PaymentSummary(BaseModel):
    total_revenue: float
    total_refunded: float
    successful_payments: int
    failed_payments: int
    by_method: dict[str, float]
    monthly: list[MonthAmount]
