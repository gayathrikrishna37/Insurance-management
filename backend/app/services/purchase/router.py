from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, require_admin, require_client
from app.services.purchase import service
from app.services.purchase.schemas import PurchaseCreate, PurchaseOut, PurchaseStats

router = APIRouter(prefix="/api/purchases", tags=["Purchase Service"])


@router.post("", response_model=PurchaseOut, status_code=status.HTTP_201_CREATED)
def buy_policy(data: PurchaseCreate, user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.create_purchase(db, user, data)


@router.get("/my", response_model=list[PurchaseOut])
def my_purchases(user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.list_for_user(db, user.id)


@router.post("/{purchase_id}/renew", response_model=PurchaseOut, status_code=status.HTTP_201_CREATED)
def renew_policy(purchase_id: int, user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.renew_purchase(db, user, purchase_id)


# ---------- Admin ----------
@router.get("/stats", response_model=PurchaseStats)
def purchase_stats(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.stats(db)


@router.get("", response_model=list[PurchaseOut])
def all_purchases(
    user_id: int | None = None, _: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)
):
    return service.list_all_with_names(db, user_id)
