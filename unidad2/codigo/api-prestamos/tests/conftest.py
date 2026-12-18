import os

os.environ["DATABASE_URL"] = (
    "postgresql+psycopg2://postgres:postgres@127.0.0.1:5432/prestamos_test"
)

import pytest
from fastapi.testclient import TestClient

from database import Base, SessionLocal, engine
from models import Equipo, Usuario
import main


def _preparar_base_test():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.add_all(
            [
                Usuario(
                    nombre="Ana López",
                    correo="ana.lopez@itchina.edu.mx",
                    activo=True,
                ),
                Usuario(
                    nombre="Carlos Pérez",
                    correo="carlos.perez@itchina.edu.mx",
                    activo=True,
                ),
                Usuario(
                    nombre="Luis Gómez",
                    correo="luis.gomez@itchina.edu.mx",
                    activo=False,
                ),
                Equipo(
                    nombre="Dell Latitude 5540",
                    tipo="laptop",
                    marca="Dell",
                    modelo="Latitude 5540",
                    numero_inventario="INV-001",
                    estado="disponible",
                ),
                Equipo(
                    nombre="Epson PowerLite X49",
                    tipo="proyector",
                    marca="Epson",
                    modelo="PowerLite X49",
                    numero_inventario="INV-002",
                    estado="disponible",
                ),
                Equipo(
                    nombre="Lenovo ThinkPad E14",
                    tipo="laptop",
                    marca="Lenovo",
                    modelo="ThinkPad E14",
                    numero_inventario="INV-003",
                    estado="mantenimiento",
                ),
            ]
        )
        db.commit()
    finally:
        db.close()


@pytest.fixture()
def client():
    _preparar_base_test()
    with TestClient(main.app) as c:
        yield c
