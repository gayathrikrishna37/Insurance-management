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
    manual_review: int  # purchases whose KYC documents wait for an admin
    by_category: list[CategoryCount]


# ---------- KYC document verification ----------
class KycCheckOut(BaseModel):
    name: str
    result: Literal["pass", "fail", "unsure"]
    detail: str


class PurchaseDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slot: str
    filename: str
    content_type: str
    size_bytes: int
    extracted: dict  # what the AI read (Aadhaar number masked)
    checks: list[KycCheckOut]
    uploaded_at: datetime


class RequiredDocument(BaseModel):
    slot: str
    label: str


class VerificationOut(BaseModel):
    purchase_id: int
    policy_number: str | None
    policy_name: str
    category: str
    insured_age: int
    members: int
    purchase_status: str
    client_name: str | None = None
    required_documents: list[RequiredDocument]
    # None until the first documents are uploaded
    decision: Literal["APPROVED", "REJECTED", "MANUAL_REVIEW"] | None = None
    reasons: list[str] = []
    decided_by: Literal["AI", "ADMIN"] | None = None
    admin_remarks: str | None = None
    attempts: int = 0
    decided_at: datetime | None = None
    documents: list[PurchaseDocumentOut] = []


class VerificationOverride(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    remarks: str | None = Field(default=None, max_length=500)
