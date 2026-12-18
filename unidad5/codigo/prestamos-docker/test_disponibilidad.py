"""Prueba de disponibilidad (actividad integradora de la Práctica 01).

Verifica el catálogo de 3 equipos directamente sobre la app de Inventario.
Uso: PYTHONPATH=../../.pylibs python3 -m pytest -q test_disponibilidad.py
"""
from fastapi.testclient import TestClient

from inventory import app

cliente = TestClient(app)


def test_health():
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_equipo_1_disponible():
    r = cliente.get("/equipos/1")
    assert r.status_code == 200
    assert r.json()["disponible"] is True


def test_equipo_2_no_disponible():
    r = cliente.get("/equipos/2")
    assert r.status_code == 200
    assert r.json()["disponible"] is False


def test_equipo_3_disponible():
    r = cliente.get("/equipos/3")
    assert r.status_code == 200
    assert r.json()["disponible"] is True


def test_equipo_99_no_existe():
    r = cliente.get("/equipos/99")
    assert r.status_code == 404
