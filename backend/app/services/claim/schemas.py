from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ClaimCreate(BaseModel):
    purchase_id: int
    amount: float = Field(gt=0)
    incident_date: date
    description: str = Field(min_length=10, max_length=2000)


class ClaimDecision(BaseModel):
    status: Literal["APPROVED", "REJECTED"]
    approved_amount: float | None = Field(default=None, gt=0)  # defaults to the full requested amount
    admin_remarks: str | None = Field(default=None, max_length=500)


class ClaimDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    content_type: str
    size_bytes: int
    uploaded_at: datetime


class ClaimOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    purchase_id: int
    policy_name: str
    policy_number: str | None
    amount: float
    approved_amount: float | None
    incident_date: date
    description: str
    status: str
    admin_remarks: str | None
    created_at: datetime
    reviewed_at: datetime | None
    decided_at: datetime | None
    settled_at: datetime | None
    documents: list[ClaimDocumentOut]
    client_name: str | None = None


class MonthCount(BaseModel):
    month: str
    count: int


class ClaimStats(BaseModel):
    total: int
    pending: int
    under_review: int
    approved: int
    rejected: int
    settled: int
    approved_amount: float
    monthly: list[MonthCount]
