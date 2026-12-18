from datetime import date

from errors import app_error
from models import Equipo, Prestamo, Usuario


def crear(db, datos):
    usuario = db.get(Usuario, datos.usuario_id)
    if usuario is None:
        raise app_error("USUARIO_NO_ENCONTRADO", "El usuario no fue encontrado", 404)
    if not usuario.activo:
        raise app_error("USUARIO_INACTIVO", "El usuario está inactivo", 409)
    activos = (
        db.query(Prestamo)
        .filter(Prestamo.usuario_id == datos.usuario_id, Prestamo.estado == "activo")
        .count()
    )
    if activos >= 2:
        raise app_error(
            "LIMITE_PRESTAMOS", "El usuario ya tiene el máximo de préstamos activos", 409
        )
    equipo = db.get(Equipo, datos.equipo_id)
    if equipo is None:
        raise app_error("EQUIPO_NO_ENCONTRADO", "El equipo no fue encontrado", 404)
    if equipo.estado != "disponible":
        raise app_error("EQUIPO_NO_DISPONIBLE", "El equipo no está disponible", 409)
    prestamo = Prestamo(
        usuario_id=datos.usuario_id,
        equipo_id=datos.equipo_id,
        fecha_prestamo=datos.fecha_prestamo,
        estado="activo",
    )
    equipo.estado = "prestado"
    db.add(prestamo)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return prestamo


def obtener(db, prestamo_id):
    prestamo = db.get(Prestamo, prestamo_id)
    if prestamo is None:
        raise app_error("PRESTAMO_NO_ENCONTRADO", "El préstamo no fue encontrado", 404)
    return prestamo


def devolver(db, prestamo_id, nuevo_estado):
    prestamo = obtener(db, prestamo_id)
    if prestamo.estado != "activo":
        raise app_error(
            "DEVOLUCION_DUPLICADA", "El préstamo ya fue devuelto o cancelado", 409
        )
    prestamo.estado = nuevo_estado
    prestamo.fecha_devolucion = date.today()
    if prestamo.equipo is not None:
        prestamo.equipo.estado = "disponible"
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return prestamo
