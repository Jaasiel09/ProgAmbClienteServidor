from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.application.use_cases import GetMetricsUseCase
from app.core.database import get_db
from app.core.security import get_current_user
from app.domain.entities import ActorContext, UserRole
from app.infrastructure.incident_repository import SqlAlchemyIncidentRepository
from app.models.models import User
from app.schemas.schemas import MetricsOut

router = APIRouter(prefix="/api/v1/metrics", tags=["Métricas"])


@router.get("", response_model=MetricsOut)
def get_metrics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = SqlAlchemyIncidentRepository(db)
    use_case = GetMetricsUseCase(repo)
    actor = ActorContext(user_id=current_user.id, role=UserRole(current_user.role.value))
    summary = use_case.execute(actor)
    return MetricsOut(
        total_incidents=summary.total_incidents,
        open_incidents=summary.open_incidents,
        in_progress_incidents=summary.in_progress_incidents,
        resolved_incidents=summary.resolved_incidents,
        confidential_incidents=summary.confidential_incidents,
        avg_resolution_hours=summary.avg_resolution_hours,
        by_priority=summary.by_priority,
        by_category=summary.by_category,
    )
