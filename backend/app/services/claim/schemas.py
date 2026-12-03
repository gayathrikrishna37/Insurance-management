from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Relation = Literal["Self", "Spouse", "Father", "Mother", "Son", "Daughter", "Brother", "Sister", "Other"]


class ClaimCreate(BaseModel):
    purchase_id: int
    claim_type: str = Field(min_length=2, max_length=30)  # must be one of the plan category's types (checked)
    amount: float = Field(gt=0)
    incident_date: date
    description: str = Field(min_length=10, max_length=2000)
    # Personal info (pre-filled from the profile in the form, can be corrected)
    claimant_name: str = Field(min_length=2, max_length=100)
    claimant_phone: str | None = Field(default=None, max_length=20)
    claimant_address: str | None = Field(default=None, max_length=255)
    # Who it happened to (health / travel medical / life claims); defaults to the policy holder
    affected_name: str | None = Field(default=None, max_length=100)
    affected_relation: Relation = "Self"
    place: str | None = Field(default=None, max_length=150)


class ClaimTypeOut(BaseModel):
    key: str
    label: str
    needs: list[str]  # required document kinds: bill, medical, report
    about_person: bool
    always_review: str


class DocumentKindOut(BaseModel):
    key: str
    label: str


class ClaimTypesOut(BaseModel):
    by_category: dict[str, list[ClaimTypeOut]]
    document_kinds: list[DocumentKindOut]
    auto_approve_limit: float


class CheckOut(BaseModel):
    name: str
    result: Literal["pass", "fail", "unsure"]
    detail: str


class ClaimAssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    recommendation: str  # APPROVED, REJECTED or MANUAL_REVIEW
    reasons: list[str]
    checks: list[CheckOut]
    bill_total: float | None
    remaining_cover: float
    payout: float | None
    coverage_verdict: str | None
    coverage_reason: str | None
    coverage_sources: list[str]
    assessed_at: datetime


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
    kind: str
    extracted: dict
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
    claim_type: str
    claimant_name: str | None
    claimant_phone: str | None
    claimant_address: str | None
    affected_name: str | None
    affected_relation: str | None
    place: str | None
    decided_by: str | None
    documents: list[ClaimDocumentOut]
    assessment: ClaimAssessmentOut | None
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
