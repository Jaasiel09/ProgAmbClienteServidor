from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.security import get_password_hash
from app.models.models import AuditLog, Incident, IncidentPriority, IncidentStatus, User, UserRole


def seed_database(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    users = [
        User(
            email="reportante@institucion.edu.mx",
            full_name="Ana López",
            department="Ingeniería Informática",
            role=UserRole.REPORTANTE,
            hashed_password=get_password_hash("Reportante123!"),
        ),
        User(
            email="responsable@institucion.edu.mx",
            full_name="Carlos Méndez",
            department="Mantenimiento e Infraestructura",
            role=UserRole.RESPONSABLE,
            hashed_password=get_password_hash("Responsable123!"),
        ),
        User(
            email="supervisor@institucion.edu.mx",
            full_name="Laura Gómez",
            department="Dirección de Operaciones",
            role=UserRole.SUPERVISOR,
            hashed_password=get_password_hash("Supervisor123!"),
        ),
    ]
    db.add_all(users)
    db.flush()

    reportante, responsable, supervisor = users
    now = datetime.now(timezone.utc)

    incidents = [
        Incident(
            folio="INC-2026-0001",
            title="Falla eléctrica en Laboratorio de Redes",
            description="Los contactos del ala norte no tienen suministro eléctrico desde las 08:00 hrs.",
            category="Eléctrico",
            location="Edificio B - Lab. Redes",
            priority=IncidentPriority.ALTA,
            status=IncidentStatus.EN_PROGRESO,
            is_confidential=False,
            reporter_id=reportante.id,
            assignee_id=responsable.id,
            created_at=now - timedelta(hours=5),
        ),
        Incident(
            folio="INC-2026-0002",
            title="Fuga de agua en sanitarios de planta baja",
            description="Llave mezcladora dañada generando encharcamiento constante.",
            category="Plomería",
            location="Edificio A - Planta Baja",
            priority=IncidentPriority.MEDIA,
            status=IncidentStatus.ABIERTA,
            is_confidential=False,
            reporter_id=reportante.id,
            created_at=now - timedelta(hours=2),
        ),
        Incident(
            folio="INC-2026-0003",
            title="Acceso no autorizado a cuarto de servidores",
            description="Se detectó cerradura forzada en el rack principal. Requiere revisión confidencial.",
            category="Seguridad Física",
            location="SITE Principal",
            priority=IncidentPriority.CRITICA,
            status=IncidentStatus.ABIERTA,
            is_confidential=True,
            reporter_id=reportante.id,
            assignee_id=responsable.id,
            created_at=now - timedelta(hours=1),
        ),
        Incident(
            folio="INC-2026-0004",
            title="Mantenimiento preventivo de aire acondicionado",
            description="Limpieza de filtros y recarga de gas en Aula 4.",
            category="Climatización",
            location="Edificio C - Aula 4",
            priority=IncidentPriority.BAJA,
            status=IncidentStatus.RESUELTA,
            is_confidential=False,
            reporter_id=supervisor.id,
            assignee_id=responsable.id,
            created_at=now - timedelta(days=2),
            resolved_at=now - timedelta(days=1),
        ),
    ]
    db.add_all(incidents)
    db.flush()

    logs = [
        AuditLog(
            incident_id=incidents[0].id,
            actor_id=reportante.id,
            action="CREACION",
            detail="Incidencia registrada en mesa de ayuda",
        ),
        AuditLog(
            incident_id=incidents[0].id,
            actor_id=supervisor.id,
            action="ASIGNACION",
            detail=f"Asignada a {responsable.full_name}",
        ),
        AuditLog(
            incident_id=incidents[2].id,
            actor_id=reportante.id,
            action="CREACION_CONFIDENCIAL",
            detail="Reporte confidencial registrado con acceso restringido",
        ),
    ]
    db.add_all(logs)
    db.commit()
