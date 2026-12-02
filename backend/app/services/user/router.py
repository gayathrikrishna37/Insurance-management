from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_admin
from app.services.user import service
from app.services.user.schemas import (
    LoginRequest,
    PasswordChange,
    ProfileUpdate,
    StatusUpdate,
    TokenResponse,
    UserOut,
    UserRegister,
    UserStats,
)

router = APIRouter(prefix="/api/users", tags=["User Service"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserRegister, db: Session = Depends(get_db)):
    return service.register_client(db, data)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    token, user = service.login(db, data.email, data.password)
    return TokenResponse(access_token=token, user=user)


@router.get("/me", response_model=UserOut)
def my_profile(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.get_user(db, user.id)


@router.put("/me", response_model=UserOut)
def update_my_profile(
    data: ProfileUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.update_profile(db, user.id, data)


@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_my_password(
    data: PasswordChange, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
):
    service.change_password(db, user.id, data.current_password, data.new_password)


# ---------- Admin ----------
@router.get("/stats", response_model=UserStats)
def user_stats(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.stats(db)


@router.get("", response_model=list[UserOut])
def list_clients(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.list_clients(db)


@router.get("/{user_id}", response_model=UserOut)
def client_details(user_id: int, _: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.get_client(db, user_id)


@router.patch("/{user_id}/status", response_model=UserOut)
def change_status(
    user_id: int,
    data: StatusUpdate,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return service.set_active(db, admin, user_id, data.is_active)
