from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EquipoCreate(BaseModel):
    nombre: str = Field(min_length=1)
    tipo: str = Field(min_length=1)
    marca: str = Field(min_length=1)
    modelo: str = Field(min_length=1)
    numero_inventario: str = Field(min_length=1)


class EquipoUpdate(BaseModel):
    nombre: Optional[str] = None
    tipo: Optional[str] = None
    marca: Optional[str] = None
    modelo: Optional[str] = None
    numero_inventario: Optional[str] = None
    estado: Optional[Literal["disponible", "prestado", "mantenimiento"]] = None


class EquipoOut(BaseModel):
    id: int
    nombre: str
    tipo: str
    marca: str
    modelo: str
    numero_inventario: str
    estado: str

    model_config = ConfigDict(from_attributes=True)


class PrestamoCreate(BaseModel):
    usuario_id: int = Field(ge=1)
    equipo_id: int = Field(ge=1)
    fecha_prestamo: date

    @field_validator("fecha_prestamo")
    @classmethod
    def validar_fecha_prestamo(cls, v: date) -> date:
        if v < date.today():
            raise ValueError("La fecha de préstamo no puede ser anterior a hoy")
        return v


class PrestamoOut(BaseModel):
    id: int
    usuario_id: int
    equipo_id: int
    fecha_prestamo: date
    fecha_devolucion: Optional[date] = None
    estado: str

    model_config = ConfigDict(from_attributes=True)


class PrestamoPatch(BaseModel):
    estado: Literal["devuelto", "cancelado"]
