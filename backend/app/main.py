"""Entry point: one FastAPI app that hosts the seven business services.
Run with:  uvicorn app.main:app --reload --port 8000   (from the backend folder)
In Docker, the SERVICES setting switches on only one service per container (see docker-compose.yml)."""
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

ROUTERS = {
    "user": user_router, "policy": policy_router, "purchase": purchase_router, "payment": payment_router,
    "claim": claim_router, "notification": notification_router, "assistant": assistant_router,
}
# SERVICES picks which URLs this process answers. In Docker every container runs ONE service
# (SERVICES=user, SERVICES=claim, ...); locally it is empty, so all seven are switched on.
ENABLED = [name.strip() for name in settings.SERVICES.split(",") if name.strip()] or list(ROUTERS)
unknown = [name for name in ENABLED if name not in ROUTERS]
if unknown:
    raise RuntimeError(f"Unknown service name(s) in SERVICES: {unknown}. Choose from {list(ROUTERS)}")
for name in ENABLED:
    app.include_router(ROUTERS[name])


@app.get("/api/health", tags=["Health"])
def health():
    return {"status": "ok", "services": ENABLED}
