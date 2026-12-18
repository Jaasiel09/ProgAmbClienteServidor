from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from database import get_db
from schemas import EquipoCreate, EquipoOut, EquipoUpdate
from services import equipos as equipos_service

router = APIRouter(prefix="/equipos", tags=["Equipos"])


@router.post("", status_code=201, response_model=EquipoOut)
def crear_equipo(datos: EquipoCreate, db: Session = Depends(get_db)):
    return equipos_service.crear(db, datos)


@router.get("", response_model=list[EquipoOut])
def listar_equipos(
    estado: Optional[str] = None,
    tipo: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return equipos_service.listar(db, estado, tipo, q, limit, offset)


@router.get("/{equipo_id}", response_model=EquipoOut)
def obtener_equipo(equipo_id: int, db: Session = Depends(get_db)):
    return equipos_service.obtener(db, equipo_id)


@router.patch("/{equipo_id}", response_model=EquipoOut)
def actualizar_equipo(equipo_id: int, datos: EquipoUpdate, db: Session = Depends(get_db)):
    return equipos_service.actualizar(db, equipo_id, datos)


@router.delete("/{equipo_id}")
def eliminar_equipo(equipo_id: int, db: Session = Depends(get_db)):
    equipos_service.eliminar(db, equipo_id)
    return Response(status_code=204)
