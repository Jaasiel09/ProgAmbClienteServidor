from abc import ABC, abstractmethod
from typing import Optional
from app.domain.entities import ActorContext, IncidentEntity, IncidentPriority, IncidentStatus


class IncidentRepository(ABC):
    @abstractmethod
    def list_for_actor(
        self,
        actor: ActorContext,
        status: Optional[IncidentStatus] = None,
        priority: Optional[IncidentPriority] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[IncidentEntity], int]:
        ...

    @abstractmethod
    def get_by_id(self, incident_id: int) -> Optional[IncidentEntity]:
        ...

    @abstractmethod
    def save(self, incident: IncidentEntity) -> IncidentEntity:
        ...


class NotificationDispatcher(ABC):
    @abstractmethod
    def dispatch(self, recipient_id: int, incident_id: int, title: str, message: str) -> str:
        ...
