"""Policy service business logic, including the premium quote calculator."""
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser
from app.services.notification import service as notification_service
from app.services.policy.models import Policy
from app.services.policy.schemas import PolicyCreate, PolicyUpdate

GST_RATE = 0.18
MEMBER_LOADING_RATE = 0.35  # each extra family member on a Health plan adds 35% of base


def list_policies(db: Session, only_active: bool) -> list[Policy]:
    query = select(Policy).order_by(Policy.id)
    if only_active:
        query = query.where(Policy.is_active.is_(True))
    return list(db.scalars(query))


def get_policy(db: Session, policy_id: int) -> Policy:
    policy = db.get(Policy, policy_id)
    if not policy:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Policy not found")
    return policy


def get_active_policy(db: Session, policy_id: int) -> Policy:
    policy = get_policy(db, policy_id)
    if not policy.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Policy not found")
    return policy


def _age_factor(category: str, age: int) -> float:
    """Older customers pay more for health/life risk; motor and home are not age-based."""
    if category in ("Health", "Life"):
        if age < 30:
            return 0.0
        if age <= 45:
            return 0.2
        if age <= 60:
            return 0.5
        return 0.9
    if category == "Travel":
        return 0.5 if age > 60 else 0.0
    return 0.0


def calculate_quote(policy: Policy, age: int, members: int = 1, coverage_amount: float | None = None) -> dict:
    """Price = base premium scaled to chosen cover, plus age and family loadings, plus 18% GST."""
    if not policy.min_age <= age <= policy.max_age:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"This plan is available for ages {policy.min_age}–{policy.max_age}"
        )
    coverage = coverage_amount or policy.coverage_amount
    if not 0.5 * policy.coverage_amount <= coverage <= 2 * policy.coverage_amount:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cover must be between 50% and 200% of the standard cover")
    members = members if policy.category == "Health" else 1

    base = policy.premium * (coverage / policy.coverage_amount)
    age_loading = base * _age_factor(policy.category, age)
    member_loading = base * MEMBER_LOADING_RATE * (members - 1)
    subtotal = base + age_loading + member_loading
    gst = subtotal * GST_RATE
    return {
        "policy_id": policy.id,
        "policy_name": policy.name,
        "category": policy.category,
        "age": age,
        "members": members,
        "coverage_amount": round(coverage),
        "base_premium": round(base),
        "age_loading": round(age_loading),
        "member_loading": round(member_loading),
        "gst": round(gst),
        "total_premium": round(subtotal + gst),
    }


def create_policy(db: Session, admin: CurrentUser, data: PolicyCreate) -> Policy:
    policy = Policy(**data.model_dump())
    db.add(policy)
    db.commit()
    db.refresh(policy)
    notification_service.log_activity(db, admin, "POLICY_CREATED", "policy", policy.id, policy.name)
    return policy


def update_policy(db: Session, admin: CurrentUser, policy_id: int, data: PolicyUpdate) -> Policy:
    policy = get_policy(db, policy_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(policy, field, value)
    if policy.min_age > policy.max_age:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "min_age cannot be greater than max_age")
    db.commit()
    db.refresh(policy)
    notification_service.log_activity(db, admin, "POLICY_UPDATED", "policy", policy.id, policy.name)
    return policy


def deactivate_policy(db: Session, admin: CurrentUser, policy_id: int) -> Policy:
    """Soft delete: existing purchases still refer to this policy, so we only hide it."""
    policy = get_policy(db, policy_id)
    policy.is_active = False
    db.commit()
    db.refresh(policy)
    notification_service.log_activity(db, admin, "POLICY_HIDDEN", "policy", policy.id, policy.name)
    return policy
