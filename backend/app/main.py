"""Entry point: one FastAPI app that hosts the seven business services.
Run with:  uvicorn app.main:app --reload --port 8000   (from the backend folder)"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, engine
from app.services.assistant import service as assistant_service
from app.services.assistant.router import router as assistant_router
from app.services.claim.router import router as claim_router
from app.services.notification.router import router as notification_router
from app.services.payment.router import router as payment_router
from app.services.policy.router import router as policy_router
from app.services.purchase.router import router as purchase_router
from app.services.user.router import router as user_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Creates any missing tables on startup (fine for a demo; use Alembic later)
    Base.metadata.create_all(bind=engine)
    # Assistant tables need pgvector; guarded so a problem there never stops the app from starting
    assistant_service.init_storage()
    yield


app = FastAPI(title="Insurance Management System API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (user_router, policy_router, purchase_router, payment_router, claim_router, notification_router,
               assistant_router):
    app.include_router(router)


@app.get("/api/health", tags=["Health"])
def health():
    return {"status": "ok"}
