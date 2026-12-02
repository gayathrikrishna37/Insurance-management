"""Payment service — SIMULATED payments for the demo (no real payment gateway).
Payments succeed instantly with a fake transaction ID, except the test card ending 0002, which is declined."""
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dates import last_months
from app.core.security import CurrentUser
from app.services.notification import service as notification_service
from app.services.payment.models import Payment
from app.services.payment.schemas import PaymentCreate, PaymentOut
from app.services.purchase import service as purchase_service
from app.services.user import service as user_service

DECLINED_TEST_CARD = "0002"


def _describe_method(data: PaymentCreate) -> str:
    if data.method == "CARD":
        return f"Card •••• {data.card_last4}"
    if data.method == "UPI":
        return f"UPI {data.upi_id}"
    return f"Net banking · {data.bank}"


def pay(db: Session, user: CurrentUser, data: PaymentCreate) -> Payment:
    purchase = purchase_service.get_owned_purchase(db, data.purchase_id, user.id)  # "call" to Purchase Service
    if purchase.status != "PENDING_PAYMENT":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Purchase is already {purchase.status.lower()}")

    declined = data.method == "CARD" and data.card_last4 == DECLINED_TEST_CARD
    payment = Payment(
        purchase_id=purchase.id,
        user_id=user.id,
        policy_name=purchase.policy_name,
        policy_number=purchase.policy_number,
        amount=purchase.premium,
        method=data.method,
        method_detail=_describe_method(data),
        status="FAILED" if declined else "SUCCESS",
        failure_reason="Card declined by the bank (simulated test card)" if declined else None,
        transaction_id=f"TXN-{uuid.uuid4().hex[:12].upper()}",
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    action = "PAYMENT_FAILED" if declined else "PAYMENT_SUCCESS"
    notification_service.log_activity(db, user, action, "payment", payment.id, payment.transaction_id)
    if not declined:
        purchase_service.activate_purchase(db, purchase.id)  # tells Purchase Service it is paid
    return payment


def refund(db: Session, admin: CurrentUser, payment_id: int) -> Payment:
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found")
    if payment.status != "SUCCESS":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only successful payments can be refunded")
    payment.status = "REFUNDED"
    db.commit()
    db.refresh(payment)
    purchase_service.cancel_purchase(db, payment.purchase_id)
    notification_service.log_activity(db, admin, "PAYMENT_REFUNDED", "payment", payment.id, payment.transaction_id)
    return payment


def list_for_user(db: Session, user_id: int) -> list[Payment]:
    return list(db.scalars(select(Payment).where(Payment.user_id == user_id).order_by(Payment.id.desc())))


def list_all_with_names(db: Session, user_id: int | None = None) -> list[PaymentOut]:
    query = select(Payment).order_by(Payment.id.desc())
    if user_id is not None:
        query = query.where(Payment.user_id == user_id)
    payments = list(db.scalars(query))
    names = user_service.get_names(db, {p.user_id for p in payments})
    return [
        PaymentOut.model_validate(p).model_copy(update={"client_name": names.get(p.user_id)})
        for p in payments
    ]


def summary(db: Session) -> dict:
    def total(status_value: str) -> float:
        return db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == status_value))

    def count(status_value: str) -> int:
        return db.scalar(select(func.count()).select_from(Payment).where(Payment.status == status_value)) or 0

    by_method = db.execute(
        select(Payment.method, func.sum(Payment.amount)).where(Payment.status == "SUCCESS").group_by(Payment.method)
    ).all()
    month_col = func.to_char(Payment.created_at, "YYYY-MM")
    monthly_rows = dict(
        db.execute(
            select(month_col, func.sum(Payment.amount)).where(Payment.status == "SUCCESS").group_by(month_col)
        ).all()
    )
    return {
        "total_revenue": float(total("SUCCESS")),
        "total_refunded": float(total("REFUNDED")),
        "successful_payments": count("SUCCESS"),
        "failed_payments": count("FAILED"),
        "by_method": {method: float(amount) for method, amount in by_method},
        "monthly": [{"month": m, "amount": float(monthly_rows.get(m, 0))} for m in last_months()],
    }
