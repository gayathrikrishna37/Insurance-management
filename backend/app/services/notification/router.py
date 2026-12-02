from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_admin, require_client
from app.services.notification import service
from app.services.notification.schemas import (
    ActivityOut,
    NotificationOut,
    TicketCreate,
    TicketOut,
    TicketReply,
    UnreadCount,
)
from app.services.user import service as user_service

router = APIRouter(prefix="/api/notifications", tags=["Notification Service"])


# ---------- Notifications (any logged-in user) ----------
@router.get("/my", response_model=list[NotificationOut])
def my_notifications(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_for_user(db, user.id)


@router.get("/unread-count", response_model=UnreadCount)
def unread_count(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"count": service.unread_count(db, user.id)}


@router.patch("/read-all", status_code=status.HTTP_204_NO_CONTENT)
def mark_all_read(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    service.mark_all_read(db, user.id)


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.mark_read(db, user.id, notification_id)


# ---------- Support tickets ----------
@router.post("/tickets", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(data: TicketCreate, user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.create_ticket(db, user, data, admin_ids=user_service.get_admin_ids(db))


@router.get("/tickets/my", response_model=list[TicketOut])
def my_tickets(user: CurrentUser = Depends(require_client), db: Session = Depends(get_db)):
    return service.list_tickets(db, user.id)


@router.get("/tickets", response_model=list[TicketOut])
def all_tickets(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.list_tickets(db)


@router.patch("/tickets/{ticket_id}/reply", response_model=TicketOut)
def reply_ticket(
    ticket_id: int, data: TicketReply, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)
):
    return service.reply_ticket(db, admin, ticket_id, data)


# ---------- Activity log (admin) ----------
@router.get("/activity", response_model=list[ActivityOut])
def activity_log(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return service.list_activity(db)
