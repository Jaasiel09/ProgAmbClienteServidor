from typing import Optional
from sqlalchemy.orm import Session
from app.domain.entities import (
    ActorContext,
    IncidentEntity,
    IncidentPriority,
    IncidentStatus,
    UserRole,
)
from app.domain.repositories import IncidentRepository
from app.models.models import Incident


class SqlAlchemyIncidentRepository(IncidentRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_entity(model: Incident) -> IncidentEntity:
        return IncidentEntity(
            id=model.id,
            folio=model.folio,
            title=model.title,
            description=model.description,
            category=model.category,
            location=model.location,
            priority=IncidentPriority(model.priority.value),
            status=IncidentStatus(model.status.value),
            is_confidential=model.is_confidential,
            reporter_id=model.reporter_id,
            assignee_id=model.assignee_id,
            created_at=model.created_at,
            resolved_at=model.resolved_at,
        )

    def list_for_actor(
        self,
        actor: ActorContext,
        status: Optional[IncidentStatus] = None,
        priority: Optional[IncidentPriority] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[IncidentEntity], int]:
        query = self._db.query(Incident)
        if actor.role == UserRole.REPORTANTE:
            query = query.filter(Incident.reporter_id == actor.user_id)
        elif actor.role == UserRole.RESPONSABLE:
            query = query.filter((Incident.is_confidential.is_(False)) | (Incident.assignee_id == actor.user_id))

        if status:
            query = query.filter(Incident.status == status.value)
        if priority:
            query = query.filter(Incident.priority == priority.value)
        if search:
            like = f"%{search.strip()}%"
            query = query.filter(
                (Incident.title.ilike(like)) | (Incident.folio.ilike(like)) | (Incident.location.ilike(like))
            )

        total = query.count()
        rows = (
            query.order_by(Incident.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return [self._to_entity(r) for r in rows], total

    def get_by_id(self, incident_id: int) -> Optional[IncidentEntity]:
        row = self._db.query(Incident).filter(Incident.id == incident_id).first()
        return self._to_entity(row) if row else None

    def save(self, incident: IncidentEntity) -> IncidentEntity:
        row = self._db.query(Incident).filter(Incident.id == incident.id).first()
        if not row:
            raise ValueError("Incident not found")
        row.status = incident.status.value
        row.priority = incident.priority.value
        row.assignee_id = incident.assignee_id
        row.resolved_at = incident.resolved_at
        self._db.commit()
        self._db.refresh(row)
        return self._to_entity(row)
