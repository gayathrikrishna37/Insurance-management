"""Notification service: user notifications, the admin activity log and support tickets.
Other services call notify(), notify_many() and log_activity()."""
from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.security import CurrentUser
from app.services.notification.models import ActivityLog, Notification, SupportTicket
from app.services.notification.schemas import TicketCreate, TicketReply


# ---------- Notifications ----------
def notify(db: Session, user_id: int, title: str, message: str) -> Notification:
    note = Notification(user_id=user_id, title=title, message=message)
    db.add(note)
    db.commit()
    return note


def notify_many(db: Session, user_ids: list[int], title: str, message: str) -> None:
    db.add_all(Notification(user_id=uid, title=title, message=message) for uid in user_ids)
    db.commit()


def list_for_user(db: Session, user_id: int, limit: int = 50) -> list[Notification]:
    query = (
        select(Notification).where(Notification.user_id == user_id).order_by(Notification.id.desc()).limit(limit)
    )
    return list(db.scalars(query))


def unread_count(db: Session, user_id: int) -> int:
    query = select(func.count()).select_from(Notification).where(
        Notification.user_id == user_id, Notification.is_read.is_(False)
    )
    return db.scalar(query) or 0


def mark_read(db: Session, user_id: int, notification_id: int) -> Notification:
    note = db.get(Notification, notification_id)
    if not note or note.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    note.is_read = True
    db.commit()
    db.refresh(note)
    return note


def mark_all_read(db: Session, user_id: int) -> None:
    db.execute(update(Notification).where(Notification.user_id == user_id).values(is_read=True))
    db.commit()


# ---------- Activity log (audit trail) ----------
def log_activity(
    db: Session, actor: CurrentUser, action: str, entity: str, entity_id: int | None, details: str = ""
) -> None:
    db.add(
        ActivityLog(
            actor_id=actor.id, actor_name=actor.name, actor_role=actor.role,
            action=action, entity=entity, entity_id=entity_id, details=details[:500],
        )
    )
    db.commit()


def list_activity(db: Session, limit: int = 300) -> list[ActivityLog]:
    return list(db.scalars(select(ActivityLog).order_by(ActivityLog.id.desc()).limit(limit)))


# ---------- Support tickets ----------
def create_ticket(db: Session, user: CurrentUser, data: TicketCreate, admin_ids: list[int]) -> SupportTicket:
    ticket = SupportTicket(user_id=user.id, user_name=user.name, **data.model_dump())
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    notify_many(db, admin_ids, "New support request", f"{user.name}: {ticket.subject}")
    log_activity(db, user, "TICKET_CREATED", "ticket", ticket.id, ticket.subject)
    return ticket


def list_tickets(db: Session, user_id: int | None = None) -> list[SupportTicket]:
    query = select(SupportTicket).order_by(SupportTicket.id.desc())
    if user_id is not None:
        query = query.where(SupportTicket.user_id == user_id)
    return list(db.scalars(query))


def reply_ticket(db: Session, admin: CurrentUser, ticket_id: int, data: TicketReply) -> SupportTicket:
    ticket = db.get(SupportTicket, ticket_id)
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found")
    if ticket.status == "CLOSED":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Ticket is already closed")
    ticket.admin_reply = data.reply
    ticket.status = "CLOSED" if data.close else "ANSWERED"
    db.commit()
    db.refresh(ticket)
    notify(db, ticket.user_id, "Support replied", f"Re: {ticket.subject} — {data.reply[:120]}")
    log_activity(db, admin, "TICKET_ANSWERED", "ticket", ticket.id, ticket.subject)
    return ticket
