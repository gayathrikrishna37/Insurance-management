from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_admin, require_client
from app.services.purchase import service
from app.services.purchase.schemas import (PurchaseCreate, PurchaseOut, PurchaseStats, VerificationOut,
                                           VerificationOverride)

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


# ---------- KYC documents (checked before payment) ----------
# A normal (non-async) function: FastAPI runs it in a worker thread, so the slow AI reading does not block the server
@router.post("/{purchase_id}/documents", response_model=VerificationOut)
def upload_kyc_documents(
    purchase_id: int,
    id_proof: UploadFile | None = File(None),
    vehicle_rc: UploadFile | None = File(None),  # only for Motor plans
    user: CurrentUser = Depends(require_client),
    db: Session = Depends(get_db),
):
    return service.submit_kyc(db, user, purchase_id, {"id_proof": id_proof, "vehicle_rc": vehicle_rc})


@router.get("/{purchase_id}/verification", response_model=VerificationOut)
def kyc_status(purchase_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.get_verification(db, user, purchase_id)


@router.get("/documents/{document_id}/download")
def download_kyc_document(document_id: int, user: CurrentUser = Depends(get_current_user),
                          db: Session = Depends(get_db)):
    document, path = service.get_kyc_document(db, user, document_id)
    return FileResponse(path, media_type=document.content_type, filename=document.filename)


# ---------- Admin ----------
@router.get("/verifications", response_model=list[VerificationOut])
def kyc_queue(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.list_verifications(db)


@router.patch("/{purchase_id}/verification", response_model=VerificationOut)
def override_kyc(purchase_id: int, data: VerificationOverride, admin: CurrentUser = Depends(require_admin),
                 db: Session = Depends(get_db)):
    return service.override_verification(db, admin, purchase_id, data)


@router.get("/stats", response_model=PurchaseStats)
def purchase_stats(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.stats(db)


@router.get("", response_model=list[PurchaseOut])
def all_purchases(
    user_id: int | None = None, _: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)
):
    return service.list_all_with_names(db, user_id)
