from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    message: str
    is_read: bool
    created_at: datetime


class UnreadCount(BaseModel):
    count: int


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: int
    actor_name: str
    actor_role: str
    action: str
    entity: str
    entity_id: int | None
    details: str
    created_at: datetime


class TicketCreate(BaseModel):
    category: Literal["Policy", "Payment", "Claim", "Account", "Other"]
    subject: str = Field(min_length=5, max_length=150)
    message: str = Field(min_length=10, max_length=3000)


class TicketReply(BaseModel):
    reply: str = Field(min_length=2, max_length=3000)
    close: bool = False


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_name: str
    category: str
    subject: str
    message: str
    status: str
    admin_reply: str | None
    created_at: datetime
    updated_at: datetime
