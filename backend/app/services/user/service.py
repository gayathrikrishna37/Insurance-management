"""User service business logic. Other services may call these functions
(never the User model directly) — later these become REST calls."""
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser, create_access_token, hash_password, verify_password
from app.services.notification import service as notification_service
from app.services.user.models import User
from app.services.user.schemas import ProfileUpdate, UserRegister


def register_client(db: Session, data: UserRegister) -> User:
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email is already registered")
    user = User(
        full_name=data.full_name,
        email=email,
        password_hash=hash_password(data.password),
        phone=data.phone,
        address=data.address,
        role="client",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def login(db: Session, email: str, password: str) -> tuple[str, User]:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is deactivated. Contact admin.")
    return create_access_token(user.id, user.role, user.full_name), user


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


def update_profile(db: Session, user_id: int, data: ProfileUpdate) -> User:
    user = get_user(db, user_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user_id: int, current_password: str, new_password: str) -> None:
    user = get_user(db, user_id)
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    if current_password == new_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "New password must be different")
    user.password_hash = hash_password(new_password)
    db.commit()


def list_clients(db: Session) -> list[User]:
    return list(db.scalars(select(User).where(User.role == "client").order_by(User.id.desc())))


def get_client(db: Session, user_id: int) -> User:
    user = get_user(db, user_id)
    if user.role != "client":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Client not found")
    return user


def get_admin_ids(db: Session) -> list[int]:
    """Used by other services to notify every admin (e.g. a new claim arrived)."""
    return list(db.scalars(select(User.id).where(User.role == "admin", User.is_active.is_(True))))


def set_active(db: Session, admin: CurrentUser, user_id: int, is_active: bool) -> User:
    user = get_user(db, user_id)
    if user.role == "admin":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot change an admin account")
    user.is_active = is_active
    db.commit()
    db.refresh(user)
    action = "CLIENT_ACTIVATED" if is_active else "CLIENT_DEACTIVATED"
    notification_service.log_activity(db, admin, action, "user", user.id, user.email)
    return user


def get_names(db: Session, user_ids: set[int]) -> dict[int, str]:
    """Used by other services to show client names next to their records."""
    if not user_ids:
        return {}
    rows = db.execute(select(User.id, User.full_name).where(User.id.in_(user_ids)))
    return {row.id: row.full_name for row in rows}


def stats(db: Session) -> dict:
    total = db.scalar(select(func.count()).select_from(User).where(User.role == "client"))
    active = db.scalar(
        select(func.count()).select_from(User).where(User.role == "client", User.is_active.is_(True))
    )
    return {"total_clients": total or 0, "active_clients": active or 0}
