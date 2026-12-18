from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class UserRole(str, Enum):
    REPORTANTE = "reportante"
    RESPONSABLE = "responsable"
    SUPERVISOR = "supervisor"


class IncidentPriority(str, Enum):
    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"


class IncidentStatus(str, Enum):
    ABIERTA = "abierta"
    EN_PROGRESO = "en_progreso"
    RESUELTA = "resuelta"
    CERRADA = "cerrada"


@dataclass(frozen=True)
class ActorContext:
    user_id: int
    role: UserRole


@dataclass
class IncidentEntity:
    id: Optional[int]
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
    created_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    def can_be_viewed_by(self, actor: ActorContext) -> bool:
        if actor.role == UserRole.SUPERVISOR:
            return True
        if self.is_confidential:
            return actor.user_id in (self.reporter_id, self.assignee_id)
        if actor.role == UserRole.RESPONSABLE:
            return True
        return self.reporter_id == actor.user_id
