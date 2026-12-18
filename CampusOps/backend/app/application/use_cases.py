from dataclasses import dataclass
from app.domain.entities import ActorContext, IncidentEntity, IncidentStatus
from app.domain.repositories import IncidentRepository


@dataclass(frozen=True)
class MetricsSummary:
    total_incidents: int
    open_incidents: int
    in_progress_incidents: int
    resolved_incidents: int
    confidential_incidents: int
    avg_resolution_hours: float
    by_priority: dict[str, int]
    by_category: dict[str, int]


class GetMetricsUseCase:
    def __init__(self, repository: IncidentRepository) -> None:
        self._repository = repository

    def execute(self, actor: ActorContext) -> MetricsSummary:
        incidents, _ = self._repository.list_for_actor(actor=actor, page=1, page_size=10000)
        total = len(incidents)
        open_count = sum(1 for i in incidents if i.status == IncidentStatus.ABIERTA)
        in_progress = sum(1 for i in incidents if i.status == IncidentStatus.EN_PROGRESO)
        resolved = sum(1 for i in incidents if i.status in (IncidentStatus.RESUELTA, IncidentStatus.CERRADA))
        confidential = sum(1 for i in incidents if i.is_confidential)

        resolution_hours = [
            (i.resolved_at - i.created_at).total_seconds() / 3600.0
            for i in incidents
            if i.resolved_at is not None and i.created_at is not None
        ]
        avg_hours = round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else 0.0

        by_priority: dict[str, int] = {}
        by_category: dict[str, int] = {}
        for inc in incidents:
            p = inc.priority.value
            by_priority[p] = by_priority.get(p, 0) + 1
            by_category[inc.category] = by_category.get(inc.category, 0) + 1

        return MetricsSummary(
            total_incidents=total,
            open_incidents=open_count,
            in_progress_incidents=in_progress,
            resolved_incidents=resolved,
            confidential_incidents=confidential,
            avg_resolution_hours=avg_hours,
            by_priority=by_priority,
            by_category=by_category,
        )


class CheckIncidentAccessUseCase:
    def __init__(self, repository: IncidentRepository) -> None:
        self._repository = repository

    def execute(self, actor: ActorContext, incident_id: int) -> IncidentEntity | None:
        incident = self._repository.get_by_id(incident_id)
        if not incident or not incident.can_be_viewed_by(actor):
            return None
        return incident
