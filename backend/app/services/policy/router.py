from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_admin
from app.services.policy import service
from app.services.policy.schemas import PolicyCreate, PolicyOut, PolicyUpdate, QuoteOut, QuoteRequest

router = APIRouter(prefix="/api/policies", tags=["Policy Service"])


# ---------- Public (no login needed: home page, plan details, quotes) ----------
@router.get("/public", response_model=list[PolicyOut])
def public_policies(db: Session = Depends(get_db)):
    return service.list_policies(db, only_active=True)


@router.get("/public/{policy_id}", response_model=PolicyOut)
def public_policy(policy_id: int, db: Session = Depends(get_db)):
    return service.get_active_policy(db, policy_id)


@router.post("/{policy_id}/quote", response_model=QuoteOut)
def get_quote(policy_id: int, data: QuoteRequest, db: Session = Depends(get_db)):
    policy = service.get_active_policy(db, policy_id)
    return service.calculate_quote(policy, data.age, data.members, data.coverage_amount)


# ---------- Logged-in users ----------
@router.get("", response_model=list[PolicyOut])
def list_policies(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    # Clients only see policies on sale; admins see everything.
    return service.list_policies(db, only_active=user.role != "admin")


@router.get("/{policy_id}", response_model=PolicyOut)
def get_policy(policy_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    policy = service.get_policy(db, policy_id)
    if not policy.is_active and user.role != "admin":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Policy not found")
    return policy


# ---------- Admin ----------
@router.post("", response_model=PolicyOut, status_code=status.HTTP_201_CREATED)
def create_policy(data: PolicyCreate, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.create_policy(db, admin, data)


@router.put("/{policy_id}", response_model=PolicyOut)
def update_policy(
    policy_id: int, data: PolicyUpdate, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)
):
    return service.update_policy(db, admin, policy_id, data)


@router.delete("/{policy_id}", response_model=PolicyOut)
def deactivate_policy(policy_id: int, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.deactivate_policy(db, admin, policy_id)
