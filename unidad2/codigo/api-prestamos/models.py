from sqlalchemy import Boolean, CheckConstraint, Column, Date, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from database import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True)
    nombre = Column(String)
    correo = Column(String, unique=True)
    activo = Column(Boolean, default=True)
    prestamos = relationship("Prestamo", back_populates="usuario")


class Equipo(Base):
    __tablename__ = "equipos"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('disponible', 'prestado', 'mantenimiento')",
            name="ck_equipo_estado",
        ),
    )

    id = Column(Integer, primary_key=True)
    nombre = Column(String)
    tipo = Column(String)
    marca = Column(String)
    modelo = Column(String)
    numero_inventario = Column(String, unique=True)
    estado = Column(String, default="disponible")
    prestamos = relationship("Prestamo", back_populates="equipo")


class Prestamo(Base):
    __tablename__ = "prestamos"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('activo', 'devuelto', 'cancelado')",
            name="ck_prestamo_estado",
        ),
    )

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    equipo_id = Column(Integer, ForeignKey("equipos.id"))
    fecha_prestamo = Column(Date)
    fecha_devolucion = Column(Date, nullable=True)
    estado = Column(String, default="activo")

    usuario = relationship("Usuario", back_populates="prestamos")
    equipo = relationship("Equipo", back_populates="prestamos")
