"""URLs of the Assistant service (/api/assistant). Thin: all logic is in service.py."""
from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, require_admin, require_client
from app.services.assistant import service
from app.services.assistant.schemas import (CoverageCheckIn, CoverageCheckOut, DocType, DocumentOut, ReindexOut,
                                            SearchHit, SearchRequest)

router = APIRouter(prefix="/api/assistant", tags=["Assistant Service"])


# Role check first (401/403), then "is the assistant available?" (503)
def admin_ready(admin: CurrentUser = Depends(require_admin)) -> CurrentUser:
    service.ensure_available()
    return admin


def client_ready(client: CurrentUser = Depends(require_client)) -> CurrentUser:
    service.ensure_available()
    return client


# ---------- Client: "Policy Help" coverage check ----------
@router.post("/coverage-check", response_model=CoverageCheckOut)
def coverage_check(data: CoverageCheckIn, client: CurrentUser = Depends(client_ready), db: Session = Depends(get_db)):
    # Only the logged-in client's own active policies are checked (the user id comes from the token)
    return service.check_coverage(db, client, data.situation, data.history)


# ---------- Admin: knowledge documents ----------
@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile = File(...),
    title: str = Form(..., min_length=3, max_length=200),
    doc_type: DocType = Form(...),
    plan_id: int | None = Form(None),  # leave empty for "All plans"
    version: str = Form("1.0", max_length=20),
    admin: CurrentUser = Depends(admin_ready),
    db: Session = Depends(get_db),
):
    # A normal (non-async) function: FastAPI runs it in a worker thread, so slow embedding does not block the server
    return service.add_document(db, admin, filename=file.filename or "", content=file.file.read(), title=title,
                                plan_id=plan_id, doc_type=doc_type, version=version)


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(_: CurrentUser = Depends(admin_ready), db: Session = Depends(get_db)):
    return service.list_documents(db)


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, admin: CurrentUser = Depends(admin_ready), db: Session = Depends(get_db)):
    service.delete_document(db, admin, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/reindex", response_model=ReindexOut)
def reindex(admin: CurrentUser = Depends(admin_ready), db: Session = Depends(get_db)):
    return service.reindex(db, admin)


# ---------- Admin: debug search (see which chunks the assistant would read) ----------
@router.post("/search", response_model=list[SearchHit])
def search(data: SearchRequest, _: CurrentUser = Depends(admin_ready), db: Session = Depends(get_db)):
    return service.hybrid_search(db, data.query, data.plan_ids, data.limit)
