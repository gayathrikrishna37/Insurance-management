"""Purchase service business logic.
Talks to Policy, User and Notification services only through their service functions."""
import calendar
from datetime import date, timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.security import CurrentUser
from app.services.notification import service as notification_service
from app.services.policy import service as policy_service
from app.services.purchase.models import Purchase
from app.services.purchase.schemas import PurchaseCreate, PurchaseOut
from app.services.user import service as user_service

RENEWAL_WINDOW_DAYS = 30


def add_months(start: date, months: int) -> date:
    month_index = start.month - 1 + months
    year, month = start.year + month_index // 12, month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _expire_old_policies(db: Session) -> None:
    """Policies whose end date has passed become EXPIRED (checked whenever lists are loaded)."""
    db.execute(
        update(Purchase)
        .where(Purchase.status == "ACTIVE", Purchase.end_date < date.today())
        .values(status="EXPIRED")
    )
    db.commit()


def _new_purchase(db: Session, user_id: int, policy_id: int, age: int, members: int,
                  coverage: float | None, nominee_name: str, nominee_relation: str,
                  renewed_from_id: int | None = None) -> Purchase:
    policy = policy_service.get_active_policy(db, policy_id)  # "call" to Policy Service
    quote = policy_service.calculate_quote(policy, age, members, coverage)  # server decides the price
    purchase = Purchase(
        user_id=user_id,
        policy_id=policy.id,
        policy_name=policy.name,
        category=policy.category,
        premium=quote["total_premium"],
        coverage_amount=quote["coverage_amount"],
        duration_months=policy.duration_months,
        insured_age=age,
        members=quote["members"],
        nominee_name=nominee_name,
        nominee_relation=nominee_relation,
        renewed_from_id=renewed_from_id,
        status="PENDING_PAYMENT",
    )
    db.add(purchase)
    db.flush()  # gives us purchase.id so we can build the policy number
    purchase.policy_number = f"SL-{date.today().year}-{purchase.id:06d}"
    db.commit()
    db.refresh(purchase)
    return purchase


def create_purchase(db: Session, user: CurrentUser, data: PurchaseCreate) -> Purchase:
    purchase = _new_purchase(
        db, user.id, data.policy_id, data.age, data.members, data.coverage_amount,
        data.nominee_name, data.nominee_relation,
    )
    notification_service.log_activity(db, user, "POLICY_PURCHASED", "purchase", purchase.id, purchase.policy_number)
    return purchase


def renew_purchase(db: Session, user: CurrentUser, purchase_id: int) -> Purchase:
    old = get_owned_purchase(db, purchase_id, user.id)
    _expire_old_policies(db)
    db.refresh(old)
    if old.status not in ("ACTIVE", "EXPIRED"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only active or expired policies can be renewed")
    if old.status == "ACTIVE" and (old.end_date - date.today()).days > RENEWAL_WINDOW_DAYS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Renewal opens {RENEWAL_WINDOW_DAYS} days before expiry")
    existing = db.scalar(select(Purchase).where(Purchase.renewed_from_id == old.id, Purchase.status != "CANCELLED"))
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, f"A renewal already exists ({existing.policy_number})")
    renewal = _new_purchase(
        db, user.id, old.policy_id, old.insured_age, old.members, old.coverage_amount,
        old.nominee_name, old.nominee_relation, renewed_from_id=old.id,
    )
    notification_service.log_activity(db, user, "POLICY_RENEWAL_STARTED", "purchase", renewal.id, renewal.policy_number)
    return renewal


def get_purchase(db: Session, purchase_id: int) -> Purchase:
    purchase = db.get(Purchase, purchase_id)
    if not purchase:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Purchase not found")
    return purchase


def get_owned_purchase(db: Session, purchase_id: int, user_id: int) -> Purchase:
    purchase = get_purchase(db, purchase_id)
    if purchase.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Purchase not found")
    return purchase


def activate_purchase(db: Session, purchase_id: int) -> Purchase:
    """Called by the Payment Service after a successful payment."""
    purchase = get_purchase(db, purchase_id)
    start = date.today()
    if purchase.renewed_from_id:  # a renewal starts the day after the old policy ends
        old = db.get(Purchase, purchase.renewed_from_id)
        if old and old.end_date and old.end_date >= start:
            start = old.end_date + timedelta(days=1)
    purchase.status = "ACTIVE"
    purchase.start_date = start
    purchase.end_date = add_months(start, purchase.duration_months) - timedelta(days=1)
    db.commit()
    db.refresh(purchase)
    notification_service.notify(
        db, purchase.user_id, "Policy activated",
        f"{purchase.policy_name} ({purchase.policy_number}) is active from {purchase.start_date} to {purchase.end_date}.",
    )
    return purchase


def cancel_purchase(db: Session, purchase_id: int) -> Purchase:
    """Called by the Payment Service when a payment is refunded."""
    purchase = get_purchase(db, purchase_id)
    purchase.status = "CANCELLED"
    db.commit()
    db.refresh(purchase)
    notification_service.notify(
        db, purchase.user_id, "Policy cancelled",
        f"{purchase.policy_name} ({purchase.policy_number}) was cancelled and the premium refunded.",
    )
    return purchase


def list_for_user(db: Session, user_id: int) -> list[Purchase]:
    _expire_old_policies(db)
    query = select(Purchase).where(Purchase.user_id == user_id).order_by(Purchase.id.desc())
    return list(db.scalars(query))


def list_active_for_user(db: Session, user_id: int) -> list[Purchase]:
    """Only this user's ACTIVE policies (expires overdue ones first). Used by the Assistant service."""
    _expire_old_policies(db)
    query = select(Purchase).where(Purchase.user_id == user_id, Purchase.status == "ACTIVE")
    return list(db.scalars(query))


def list_all_with_names(db: Session, user_id: int | None = None) -> list[PurchaseOut]:
    _expire_old_policies(db)
    query = select(Purchase).order_by(Purchase.id.desc())
    if user_id is not None:
        query = query.where(Purchase.user_id == user_id)
    purchases = list(db.scalars(query))
    names = user_service.get_names(db, {p.user_id for p in purchases})  # "call" to User Service
    return [
        PurchaseOut.model_validate(p).model_copy(update={"client_name": names.get(p.user_id)})
        for p in purchases
    ]


def stats(db: Session) -> dict:
    _expire_old_policies(db)
    rows = dict(db.execute(select(Purchase.status, func.count()).group_by(Purchase.status)).all())
    by_category = db.execute(
        select(Purchase.category, func.count())
        .where(Purchase.status.in_(["ACTIVE", "EXPIRED"]))
        .group_by(Purchase.category)
        .order_by(func.count().desc())
    ).all()
    return {
        "total": sum(rows.values()),
        "active": rows.get("ACTIVE", 0),
        "pending_payment": rows.get("PENDING_PAYMENT", 0),
        "expired": rows.get("EXPIRED", 0),
        "cancelled": rows.get("CANCELLED", 0),
        "by_category": [{"category": c, "count": n} for c, n in by_category],
    }
