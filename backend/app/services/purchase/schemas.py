from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Relation = Literal["Spouse", "Father", "Mother", "Son", "Daughter", "Brother", "Sister", "Other"]


class PurchaseCreate(BaseModel):
    policy_id: int
    age: int = Field(ge=0, le=100)
    members: int = Field(default=1, ge=1, le=6)
    coverage_amount: float | None = Field(default=None, gt=0)
    nominee_name: str = Field(min_length=2, max_length=100)
    nominee_relation: Relation


class PurchaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    policy_number: str | None
    user_id: int
    policy_id: int
    policy_name: str
    category: str
    premium: float
    coverage_amount: float
    duration_months: int
    insured_age: int
    members: int
    nominee_name: str
    nominee_relation: str
    renewed_from_id: int | None
    status: str
    start_date: date | None
    end_date: date | None
    created_at: datetime
    client_name: str | None = None  # filled in for admin views


class CategoryCount(BaseModel):
    category: str
    count: int


class PurchaseStats(BaseModel):
    total: int
    active: int
    pending_payment: int
    expired: int
    cancelled: int
    by_category: list[CategoryCount]
