from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from schemas import PrestamoCreate, PrestamoOut, PrestamoPatch
from services import prestamos as prestamos_service

router = APIRouter(prefix="/prestamos", tags=["Préstamos"])


@router.post("", status_code=201, response_model=PrestamoOut)
def crear_prestamo(datos: PrestamoCreate, db: Session = Depends(get_db)):
    return prestamos_service.crear(db, datos)


@router.get("/{prestamo_id}", response_model=PrestamoOut)
def obtener_prestamo(prestamo_id: int, db: Session = Depends(get_db)):
    return prestamos_service.obtener(db, prestamo_id)


@router.patch("/{prestamo_id}", response_model=PrestamoOut)
def actualizar_prestamo(prestamo_id: int, datos: PrestamoPatch, db: Session = Depends(get_db)):
    return prestamos_service.devolver(db, prestamo_id, datos.estado)
