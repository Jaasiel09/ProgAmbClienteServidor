from sqlalchemy import or_

from errors import app_error
from models import Equipo


def listar(db, estado=None, tipo=None, q=None, limit=10, offset=0):
    query = db.query(Equipo)
    if estado is not None:
        query = query.filter(Equipo.estado == estado)
    if tipo is not None:
        query = query.filter(Equipo.tipo == tipo)
    if q is not None:
        patron = f"%{q}%"
        query = query.filter(
            or_(
                Equipo.nombre.ilike(patron),
                Equipo.marca.ilike(patron),
                Equipo.numero_inventario.ilike(patron),
            )
        )
    return (
        query.order_by(Equipo.id)
        .offset(offset)
        .limit(limit)
        .all()
    )


def obtener(db, equipo_id):
    equipo = db.get(Equipo, equipo_id)
    if equipo is None:
        raise app_error("EQUIPO_NO_ENCONTRADO", "El equipo no fue encontrado", 404)
    return equipo


def crear(db, datos):
    existe = (
        db.query(Equipo)
        .filter(Equipo.numero_inventario == datos.numero_inventario)
        .first()
    )
    if existe is not None:
        raise app_error("EQUIPO_DUPLICADO", "El número de inventario ya existe", 409)
    equipo = Equipo(
        nombre=datos.nombre,
        tipo=datos.tipo,
        marca=datos.marca,
        modelo=datos.modelo,
        numero_inventario=datos.numero_inventario,
    )
    db.add(equipo)
    db.commit()
    db.refresh(equipo)
    return equipo


def actualizar(db, equipo_id, datos):
    equipo = obtener(db, equipo_id)
    if (
        datos.numero_inventario is not None
        and datos.numero_inventario != equipo.numero_inventario
    ):
        existe = (
            db.query(Equipo)
            .filter(Equipo.numero_inventario == datos.numero_inventario)
            .first()
        )
        if existe is not None:
            raise app_error("EQUIPO_DUPLICADO", "El número de inventario ya existe", 409)
    for campo in ("nombre", "tipo", "marca", "modelo", "numero_inventario", "estado"):
        valor = getattr(datos, campo)
        if valor is not None:
            setattr(equipo, campo, valor)
    db.commit()
    db.refresh(equipo)
    return equipo


def eliminar(db, equipo_id):
    equipo = obtener(db, equipo_id)
    if equipo.estado == "prestado":
        raise app_error("EQUIPO_PRESTADO", "El equipo está prestado", 409)
    db.delete(equipo)
    db.commit()
    return None
