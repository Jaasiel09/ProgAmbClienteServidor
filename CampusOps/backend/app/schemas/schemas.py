from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.models.models import IncidentPriority, IncidentStatus, UserRole


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    department: str
    role: UserRole
    is_active: bool = True

    model_config = ConfigDict(from_attributes=True)


class AdminUserUpdate(BaseModel):
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class CommentCreate(BaseModel):
    content: str = Field(min_length=2, max_length=2000)


class CommentOut(BaseModel):
    id: int
    incident_id: int
    author_id: int
    author_name: Optional[str] = None
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=3, max_length=120)
    department: str = Field(default="General", max_length=100)
    password: str = Field(min_length=8, max_length=72)
    role: UserRole = UserRole.REPORTANTE


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AttachmentOut(BaseModel):
    id: int
    original_filename: str
    content_type: str
    size_bytes: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuditLogOut(BaseModel):
    id: int
    actor_id: int
    actor_name: Optional[str] = None
    action: str
    detail: str
    correlation_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class IncidentCreate(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    description: str = Field(min_length=5, max_length=4000)
    category: str = Field(min_length=2, max_length=80)
    location: str = Field(min_length=2, max_length=150)
    priority: IncidentPriority = IncidentPriority.MEDIA
    is_confidential: bool = False


class IncidentUpdate(BaseModel):
    status: Optional[IncidentStatus] = None
    priority: Optional[IncidentPriority] = None
    assignee_id: Optional[int] = None


class IncidentOut(BaseModel):
    id: int
    folio: str
    title: str
    description: str
    category: str
    location: str
    priority: IncidentPriority
    status: IncidentStatus
    is_confidential: bool
    reporter_id: int
    assignee_id: Optional[int] = None
    reporter_name: Optional[str] = None
    assignee_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    sla_status: str = "en_tiempo"
    sla_hours_left: float = 0.0
    attachments: List[AttachmentOut] = []

    model_config = ConfigDict(from_attributes=True)


class IncidentListOut(BaseModel):
    items: List[IncidentOut]
    total: int
    page: int
    page_size: int


class NotificationOut(BaseModel):
    id: int
    event_id: str
    incident_id: Optional[int]
    title: str
    message: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MetricsOut(BaseModel):
    total_incidents: int
    open_incidents: int
    in_progress_incidents: int
    resolved_incidents: int
    confidential_incidents: int
    avg_resolution_hours: float
    by_priority: dict[str, int]
    by_category: dict[str, int]
