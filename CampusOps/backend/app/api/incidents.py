import csv
import io
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.logging import correlation_id_ctx
from app.core.security import get_current_user
from app.models.models import (
    Attachment,
    AuditLog,
    Incident,
    IncidentComment,
    IncidentPriority,
    IncidentStatus,
    Notification,
    User,
    UserRole,
)
from app.schemas.schemas import (
    AttachmentOut,
    AuditLogOut,
    CommentCreate,
    CommentOut,
    IncidentCreate,
    IncidentListOut,
    IncidentOut,
    IncidentUpdate,
    NotificationOut,
)
from app.services.queue import enqueue_notification
from app.services.realtime import manager

router = APIRouter(prefix="/api/v1", tags=["Incidencias"])

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
    "text/plain",
}


def _can_access_incident(user: User, incident: Incident) -> bool:
    if user.role == UserRole.SUPERVISOR:
        return True
    if incident.is_confidential:
        return user.id in (incident.reporter_id, incident.assignee_id)
    if user.role == UserRole.RESPONSABLE:
        return True
    return incident.reporter_id == user.id


SLA_HOURS = {
    IncidentPriority.CRITICA: 2,
    IncidentPriority.ALTA: 8,
    IncidentPriority.MEDIA: 24,
    IncidentPriority.BAJA: 72,
}


def _compute_sla(incident: Incident) -> tuple[str, float]:
    if incident.status in (IncidentStatus.RESUELTA, IncidentStatus.CERRADA):
        return "cumplido", 0.0
    created = incident.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    deadline = created + timedelta(hours=SLA_HOURS.get(incident.priority, 24))
    hours_left = round((deadline - datetime.now(timezone.utc)).total_seconds() / 3600.0, 1)
    if hours_left < 0:
        return "vencido", hours_left
    if hours_left <= 2:
        return "por_vencer", hours_left
    return "en_tiempo", hours_left


def _to_incident_out(incident: Incident) -> IncidentOut:
    sla_status, sla_hours_left = _compute_sla(incident)
    return IncidentOut(
        id=incident.id,
        folio=incident.folio,
        title=incident.title,
        description=incident.description,
        category=incident.category,
        location=incident.location,
        priority=incident.priority,
        status=incident.status,
        is_confidential=incident.is_confidential,
        reporter_id=incident.reporter_id,
        assignee_id=incident.assignee_id,
        reporter_name=incident.reporter.full_name if incident.reporter else None,
        assignee_name=incident.assignee.full_name if incident.assignee else None,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
        resolved_at=incident.resolved_at,
        sla_status=sla_status,
        sla_hours_left=sla_hours_left,
        attachments=[AttachmentOut.model_validate(a) for a in incident.attachments],
    )


def _record_audit(db: Session, incident_id: int, actor_id: int, action: str, detail: str) -> None:
    db.add(
        AuditLog(
            incident_id=incident_id,
            actor_id=actor_id,
            action=action,
            detail=detail,
            correlation_id=correlation_id_ctx.get("-"),
        )
    )


@router.get("/incidents", response_model=IncidentListOut)
def list_incidents(
    status_filter: Optional[IncidentStatus] = Query(default=None, alias="status"),
    priority: Optional[IncidentPriority] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Incident)

    if current_user.role == UserRole.REPORTANTE:
        query = query.filter(Incident.reporter_id == current_user.id)
    elif current_user.role == UserRole.RESPONSABLE:
        query = query.filter((Incident.is_confidential.is_(False)) | (Incident.assignee_id == current_user.id))

    if status_filter:
        query = query.filter(Incident.status == status_filter)
    if priority:
        query = query.filter(Incident.priority == priority)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            (Incident.title.ilike(like)) | (Incident.folio.ilike(like)) | (Incident.location.ilike(like))
        )

    total = query.count()
    items = (
        query.order_by(Incident.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return IncidentListOut(
        items=[_to_incident_out(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/incidents", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
async def create_incident(
    payload: IncidentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    count = db.query(Incident).count() + 1
    folio = f"INC-2026-{count:04d}"

    incident = Incident(
        folio=folio,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        location=payload.location,
        priority=payload.priority,
        status=IncidentStatus.ABIERTA,
        is_confidential=payload.is_confidential,
        reporter_id=current_user.id,
    )
    db.add(incident)
    db.flush()

    action = "CREACION_CONFIDENCIAL" if payload.is_confidential else "CREACION"
    _record_audit(db, incident.id, current_user.id, action, f"Ticket {folio} registrado")
    db.commit()
    db.refresh(incident)

    out = _to_incident_out(incident)

    # Notificar a supervisores mediante worker asíncrono
    supervisors = db.query(User).filter(User.role == UserRole.SUPERVISOR).all()
    for sup in supervisors:
        enqueue_notification(
            db,
            recipient_id=sup.id,
            incident_id=incident.id,
            title=f"Nueva incidencia {folio}",
            message=f"{incident.title} ({incident.priority.value.upper()})",
        )

    await manager.broadcast_incident_event(
        "incident.created",
        out.model_dump(mode="json"),
        is_confidential=incident.is_confidential,
        reporter_id=incident.reporter_id,
        assignee_id=incident.assignee_id,
    )
    return out


@router.get("/incidents/{incident_id}", response_model=IncidentOut)
def get_incident(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incidencia no encontrada")
    if not _can_access_incident(current_user, incident):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sin acceso a esta incidencia")
    return _to_incident_out(incident)


@router.patch("/incidents/{incident_id}", response_model=IncidentOut)
async def update_incident(
    incident_id: int,
    payload: IncidentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == UserRole.REPORTANTE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo operadores o supervisores pueden actualizar")

    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incidencia no encontrada")
    if not _can_access_incident(current_user, incident):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sin acceso a esta incidencia")

    changes: list[str] = []
    if payload.assignee_id is not None and payload.assignee_id != incident.assignee_id:
        assignee = db.query(User).filter(User.id == payload.assignee_id).first()
        if not assignee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Responsable no encontrado")
        incident.assignee_id = assignee.id
        changes.append(f"Asignado a {assignee.full_name}")
        enqueue_notification(
            db,
            recipient_id=assignee.id,
            incident_id=incident.id,
            title=f"Incidencia asignada: {incident.folio}",
            message=f"Se te asignó '{incident.title}'",
        )

    if payload.priority is not None and payload.priority != incident.priority:
        changes.append(f"Prioridad: {incident.priority.value} -> {payload.priority.value}")
        incident.priority = payload.priority

    if payload.status is not None and payload.status != incident.status:
        changes.append(f"Estado: {incident.status.value} -> {payload.status.value}")
        incident.status = payload.status
        if payload.status in (IncidentStatus.RESUELTA, IncidentStatus.CERRADA):
            incident.resolved_at = datetime.now(timezone.utc)
        enqueue_notification(
            db,
            recipient_id=incident.reporter_id,
            incident_id=incident.id,
            title=f"Actualización en {incident.folio}",
            message=f"El estado cambió a {payload.status.value}",
        )

    if changes:
        _record_audit(db, incident.id, current_user.id, "ACTUALIZACION", "; ".join(changes))
        db.commit()
        db.refresh(incident)

        out = _to_incident_out(incident)
        await manager.broadcast_incident_event(
            "incident.updated",
            out.model_dump(mode="json"),
            is_confidential=incident.is_confidential,
            reporter_id=incident.reporter_id,
            assignee_id=incident.assignee_id,
        )
        return out

    return _to_incident_out(incident)


@router.get("/incidents/{incident_id}/audit", response_model=list[AuditLogOut])
def get_incident_audit(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incidencia no encontrada")
    if not _can_access_incident(current_user, incident):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sin acceso a la trazabilidad")

    logs = (
        db.query(AuditLog)
        .filter(AuditLog.incident_id == incident_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    return [
        AuditLogOut(
            id=log.id,
            actor_id=log.actor_id,
            actor_name=log.actor.full_name if log.actor else None,
            action=log.action,
            detail=log.detail,
            correlation_id=log.correlation_id,
            created_at=log.created_at,
        )
        for log in logs
    ]


@router.post("/incidents/{incident_id}/attachments", response_model=AttachmentOut, status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    incident_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incidencia no encontrada")
    if not _can_access_incident(current_user, incident):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sin acceso para adjuntar evidencias")

    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tipo de archivo no permitido")

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Archivo excede el límite permitido")

    ext = Path(file.filename or "evidencia").suffix[:10]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = Path(settings.UPLOAD_DIR) / stored_name
    dest.write_bytes(content)

    attachment = Attachment(
        incident_id=incident.id,
        uploaded_by_id=current_user.id,
        original_filename=file.filename or "evidencia",
        stored_filename=stored_name,
        content_type=file.content_type,
        size_bytes=len(content),
    )
    db.add(attachment)
    _record_audit(db, incident.id, current_user.id, "ADJUNTO", f"Evidencia subida: {attachment.original_filename}")
    db.commit()
    db.refresh(attachment)
    return attachment


@router.get("/attachments/{attachment_id}/download")
def download_attachment(
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    attachment = db.query(Attachment).filter(Attachment.id == attachment_id).first()
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Adjunto no encontrado")
    if not _can_access_incident(current_user, attachment.incident):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sin acceso a este adjunto")

    file_path = Path(settings.UPLOAD_DIR) / attachment.stored_filename
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Archivo no disponible en almacenamiento")

    return FileResponse(path=file_path, filename=attachment.original_filename, media_type=attachment.content_type)


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Notification)
        .filter(Notification.recipient_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )


@router.patch("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.recipient_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notificación no encontrada")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.get("/incidents/export/csv")
def export_incidents_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Incident)
    if current_user.role == UserRole.REPORTANTE:
        query = query.filter(Incident.reporter_id == current_user.id)
    elif current_user.role == UserRole.RESPONSABLE:
        query = query.filter((Incident.is_confidential.is_(False)) | (Incident.assignee_id == current_user.id))

    incidents = query.order_by(Incident.created_at.desc()).all()
    output = io.StringIO()
    output.write("\ufeff")  # BOM UTF-8 para Excel
    writer = csv.writer(output)
    writer.writerow(["Folio", "Título", "Categoría", "Ubicación", "Prioridad", "Estado", "SLA", "Confidencial", "Responsable", "Fecha Creación"])
    for inc in incidents:
        sla_status, _ = _compute_sla(inc)
        writer.writerow([
            inc.folio,
            inc.title,
            inc.category,
            inc.location,
            inc.priority.value,
            inc.status.value,
            sla_status,
            "Sí" if inc.is_confidential else "No",
            inc.assignee.full_name if inc.assignee else "Sin asignar",
            inc.created_at.isoformat() if inc.created_at else "",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=reporte_incidencias.csv"},
    )


@router.get("/incidents/{incident_id}/comments", response_model=list[CommentOut])
def list_comments(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incidencia no encontrada")
    if not _can_access_incident(current_user, incident):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sin acceso a esta incidencia")

    comments = (
        db.query(IncidentComment)
        .filter(IncidentComment.incident_id == incident_id)
        .order_by(IncidentComment.created_at.asc())
        .all()
    )
    return [
        CommentOut(
            id=c.id,
            incident_id=c.incident_id,
            author_id=c.author_id,
            author_name=c.author.full_name if c.author else None,
            content=c.content,
            created_at=c.created_at,
        )
        for c in comments
    ]


@router.post("/incidents/{incident_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    incident_id: int,
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incidencia no encontrada")
    if not _can_access_incident(current_user, incident):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sin acceso a esta incidencia")

    comment = IncidentComment(
        incident_id=incident.id,
        author_id=current_user.id,
        content=payload.content,
    )
    db.add(comment)
    _record_audit(db, incident.id, current_user.id, "COMENTARIO", "Nuevo comentario agregado")
    db.commit()
    db.refresh(comment)
    return CommentOut(
        id=comment.id,
        incident_id=comment.incident_id,
        author_id=comment.author_id,
        author_name=current_user.full_name,
        content=comment.content,
        created_at=comment.created_at,
    )
