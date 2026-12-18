"""Pruebas del laboratorio OWASP API Top 10 (2023).

Ejecutar:
    PYTHONPATH=/srv/neex/proyectos/TareasAngel/.pylibs pytest -qs test_lab.py
"""
import pytest
from fastapi.testclient import TestClient

from laboratorio import crear_api


@pytest.fixture
def cliente_antes():
    return TestClient(crear_api(corregida=False))


@pytest.fixture
def cliente_despues():
    return TestClient(crear_api(corregida=True))


# ---------------------------------------------------------------------------
# API1 · BOLA
# ---------------------------------------------------------------------------
def test_api1_antes_bola(cliente_antes):
    r = cliente_antes.get("/prestamos/102", headers={"X-Usuario": "demo-ana"})
    assert r.status_code == 200
    assert r.json()["titular"] == "luis"


def test_api1_despues_bolla(cliente_despues):
    r = cliente_despues.get("/prestamos/102", headers={"X-Usuario": "demo-ana"})
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# API3 · Exposición de datos sensibles
# ---------------------------------------------------------------------------
def test_api3_antes_expone_nota_interna(cliente_antes):
    r = cliente_antes.get("/prestamos/101", headers={"X-Usuario": "demo-ana"})
    assert r.status_code == 200
    assert "nota_interna" in r.json()


def test_api3_despues_omite_nota_interna(cliente_despues):
    r = cliente_despues.get("/prestamos/101", headers={"X-Usuario": "demo-ana"})
    assert r.status_code == 200
    assert "nota_interna" not in r.json()
    assert set(r.json()) == {"id", "titular", "equipo", "estado"}


# ---------------------------------------------------------------------------
# API4 · Consumo excesivo de recursos
# ---------------------------------------------------------------------------
def test_api4_antes_acepta_limite_21(cliente_antes):
    r = cliente_antes.get("/catalogo", params={"limite": 21})
    assert r.status_code == 200
    assert len(r.json()["items"]) == 21


def test_api4_despues_rechaza_limite_21(cliente_despues):
    r = cliente_despues.get("/catalogo", params={"limite": 21})
    assert r.status_code == 422


@pytest.mark.parametrize("limite,esperado", [(20, 200), (0, 422)])
def test_api4_fronteras_despues(cliente_despues, limite, esperado):
    r = cliente_despues.get("/catalogo", params={"limite": limite})
    assert r.status_code == esperado


# ---------------------------------------------------------------------------
# API5 · BFLA (función administrativa)
# ---------------------------------------------------------------------------
def test_api5_antes_alumno_ve_admin(cliente_antes):
    r = cliente_antes.get("/admin/prestamos", headers={"X-Usuario": "demo-ana"})
    assert r.status_code == 200


def test_api5_despues_alumno_denegado(cliente_despues):
    r = cliente_despues.get("/admin/prestamos", headers={"X-Usuario": "demo-ana"})
    assert r.status_code == 403


def test_api5_despues_admin_permitido(cliente_despues):
    r = cliente_despues.get("/admin/prestamos", headers={"X-Usuario": "demo-admin"})
    assert r.status_code == 200


# ---------------------------------------------------------------------------
# API8 · Mala configuración de seguridad
# ---------------------------------------------------------------------------
def test_api8_antes_filtra_debug(cliente_antes):
    r = cliente_antes.get("/estado")
    assert r.status_code == 200
    assert "debug" in r.json()
    assert "ruta_interna" in r.json()


def test_api8_despues_solo_estado(cliente_despues):
    r = cliente_despues.get("/estado")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok"}
