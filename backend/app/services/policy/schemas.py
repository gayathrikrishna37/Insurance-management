from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal["Health", "Life", "Motor", "Home", "Travel"]


class PolicyCreate(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    category: Category
    description: str = Field(default="", max_length=2000)
    coverage_amount: float = Field(gt=0)
    premium: float = Field(gt=0)
    duration_months: int = Field(default=12, ge=1, le=120)
    covered: list[str] = Field(default_factory=list, max_length=20)
    exclusions: list[str] = Field(default_factory=list, max_length=20)
    min_age: int = Field(default=18, ge=0, le=100)
    max_age: int = Field(default=65, ge=0, le=100)
    is_active: bool = True

    @model_validator(mode="after")
    def check_ages(self):
        if self.min_age > self.max_age:
            raise ValueError("min_age cannot be greater than max_age")
        return self


class PolicyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=120)
    category: Category | None = None
    description: str | None = Field(default=None, max_length=2000)
    coverage_amount: float | None = Field(default=None, gt=0)
    premium: float | None = Field(default=None, gt=0)
    duration_months: int | None = Field(default=None, ge=1, le=120)
    covered: list[str] | None = Field(default=None, max_length=20)
    exclusions: list[str] | None = Field(default=None, max_length=20)
    min_age: int | None = Field(default=None, ge=0, le=100)
    max_age: int | None = Field(default=None, ge=0, le=100)
    is_active: bool | None = None


class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    description: str
    coverage_amount: float
    premium: float
    duration_months: int
    covered: list[str]
    exclusions: list[str]
    min_age: int
    max_age: int
    is_active: bool
    created_at: datetime


class QuoteRequest(BaseModel):
    age: int = Field(ge=0, le=100)
    members: int = Field(default=1, ge=1, le=6)
    coverage_amount: float | None = Field(default=None, gt=0)


class QuoteOut(BaseModel):
    policy_id: int
    policy_name: str
    category: str
    age: int
    members: int
    coverage_amount: float
    base_premium: float
    age_loading: float
    member_loading: float
    gst: float
    total_premium: float
