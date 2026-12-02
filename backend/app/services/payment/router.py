from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, require_admin, require_client
from app.services.payment import service
from app.services.payment.schemas import PaymentCreate, PaymentOut, PaymentSummary

router = APIRouter(prefix="/api/payments", tags=["Payment Service"])


@router.post("", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def make_payment(data: PaymentCreate, user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    # A declined payment is still recorded and returned with status "FAILED"
    return service.pay(db, user, data)


@router.get("/my", response_model=list[PaymentOut])
def my_payments(user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.list_for_user(db, user.id)


# ---------- Admin ----------
@router.get("/summary", response_model=PaymentSummary)
def payment_summary(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.summary(db)


@router.get("", response_model=list[PaymentOut])
def all_payments(
    user_id: int | None = None, _: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)
):
    return service.list_all_with_names(db, user_id)


@router.patch("/{payment_id}/refund", response_model=PaymentOut)
def refund_payment(payment_id: int, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.refund(db, admin, payment_id)
