from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import require_roles
from app.models.models import AuditLog, Incident, IncidentComment, Notification, User, UserRole
from app.schemas.schemas import AdminUserUpdate, UserOut

router = APIRouter(prefix="/api/v1/admin", tags=["Administración"])


@router.get("/users", response_model=list[UserOut])
def list_all_users(
    _: User = Depends(require_roles(UserRole.SUPERVISOR)),
    db: Session = Depends(get_db),
):
    return db.query(User).order_by(User.id.asc()).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user_role_or_status(
    user_id: int,
    payload: AdminUserUpdate,
    current_user: User = Depends(require_roles(UserRole.SUPERVISOR)),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
    if user.id == current_user.id and payload.is_active is False:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No puedes desactivar tu propia cuenta")

    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active

    db.commit()
    db.refresh(user)
    return user


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_user: User = Depends(require_roles(UserRole.SUPERVISOR)),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
    if user.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No puedes eliminar tu propia cuenta desde aquí")

    db.query(Incident).filter(Incident.assignee_id == user.id).update({Incident.assignee_id: None})
    db.query(Notification).filter(Notification.recipient_id == user.id).delete()
    db.query(IncidentComment).filter(IncidentComment.author_id == user.id).delete()
    db.query(AuditLog).filter(AuditLog.actor_id == user.id).delete()
    db.query(Incident).filter(Incident.reporter_id == user.id).delete()
    db.delete(user)
    db.commit()
