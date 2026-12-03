from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_admin, require_client
from app.services.claim import service
from app.services.claim.schemas import ClaimCreate, ClaimDecision, ClaimOut, ClaimStats, ClaimTypesOut

router = APIRouter(prefix="/api/claims", tags=["Claim Service"])


# ---------- Client ----------
@router.get("/types", response_model=ClaimTypesOut)
def claim_types(_: CurrentUser = Depends(get_current_user)):
    return service.claim_types()


# A normal (non-async) function: FastAPI runs it in a worker thread, so the slow AI work does not block the server
@router.post("/{claim_id}/assess", response_model=ClaimOut)
def assess_claim(claim_id: int, user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.assess(db, user, claim_id)


@router.post("", response_model=ClaimOut, status_code=status.HTTP_201_CREATED)
def submit_claim(data: ClaimCreate, user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.submit_claim(db, user, data)


@router.get("/my", response_model=list[ClaimOut])
def my_claims(user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.list_for_user(db, user.id)


@router.post("/{claim_id}/documents", response_model=ClaimOut)
async def upload_documents(
    claim_id: int,
    files: list[UploadFile] = File(...),
    kind: str = Query("other", description="bill, medical, report or other"),
    user: CurrentUser = Depends(require_client),
    db: Session = Depends(get_db),
):
    return await service.add_documents(db, user, claim_id, files, kind)


# ---------- Client or admin ----------
@router.get("/documents/{document_id}/download")
def download_document(
    document_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
):
    document, path = service.get_document(db, user, document_id)
    return FileResponse(path, media_type=document.content_type, filename=document.filename)


# ---------- Admin ----------
@router.get("/stats", response_model=ClaimStats)
def claim_stats(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.stats(db)


@router.get("", response_model=list[ClaimOut])
def all_claims(user_id: int | None = None, _: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.list_all_with_names(db, user_id)


@router.patch("/{claim_id}/review", response_model=ClaimOut)
def start_review(claim_id: int, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.start_review(db, admin, claim_id)


@router.patch("/{claim_id}/decision", response_model=ClaimOut)
def decide_claim(
    claim_id: int, data: ClaimDecision, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)
):
    return service.decide(db, admin, claim_id, data)


@router.patch("/{claim_id}/settle", response_model=ClaimOut)
def settle_claim(claim_id: int, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.settle(db, admin, claim_id)
