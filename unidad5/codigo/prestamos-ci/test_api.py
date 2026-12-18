"""Pruebas críticas de Préstamos e Inventario (6 casos).

3 de Inventario (health, equipo 1 disponible, equipo 2 no disponible) y
3 de Préstamos (health, validación de equipo 1, Inventario caído -> 503).
Las pruebas de Préstamos usan un Stub de httpx.AsyncClient que sirve las
respuestas reales de la app de Inventario en proceso.
"""
import httpx
import pytest
from fastapi.testclient import TestClient

import loans
from inventory import app as inventory_app
from loans import app as loans_app

inv_cliente = TestClient(inventory_app)
loans_cliente = TestClient(loans_app)


class StubAsyncClient:
    """Stub de httpx.AsyncClient: delega en la app de Inventario en proceso."""

    def __init__(self, timeout=None):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def get(self, url, headers=None):
        equipo_id = url.rstrip("/").split("/")[-1]
        r = inv_cliente.get(f"/equipos/{equipo_id}")
        return httpx.Response(
            status_code=r.status_code,
            json=r.json(),
            request=httpx.Request("GET", url),
        )


class StubCaido:
    """Stub que simula Inventario caído (error de conexión)."""

    def __init__(self, timeout=None):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def get(self, url, headers=None):
        raise httpx.ConnectError("Inventario no disponible", request=httpx.Request("GET", url))


# --- Inventario (3) -------------------------------------------------------

def test_inventory_health():
    r = inv_cliente.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_inventory_equipo_1_disponible():
    r = inv_cliente.get("/equipos/1")
    assert r.status_code == 200
    assert r.json()["disponible"] is True


def test_inventory_equipo_2_no_disponible():
    r = inv_cliente.get("/equipos/2")
    assert r.status_code == 200
    assert r.json()["disponible"] is False


# --- Préstamos (3) --------------------------------------------------------

def test_loans_validar_equipo_1(monkeypatch):
    monkeypatch.setattr(loans.httpx, "AsyncClient", StubAsyncClient)
    r = loans_cliente.get("/prestamos/1/validar")
    assert r.status_code == 200
    assert r.json()["puede_prestarse"] is True


def test_loans_validar_equipo_2(monkeypatch):
    monkeypatch.setattr(loans.httpx, "AsyncClient", StubAsyncClient)
    r = loans_cliente.get("/prestamos/2/validar")
    assert r.status_code == 200
    assert r.json()["puede_prestarse"] is False


def test_loans_inventario_caido(monkeypatch):
    monkeypatch.setattr(loans.httpx, "AsyncClient", StubCaido)
    r = loans_cliente.get("/prestamos/1/validar")
    assert r.status_code == 503
    assert r.json()["detail"] == "Servicio temporalmente no disponible"


# --- Cambio en vivo: GET /version (P05) -----------------------------------

def test_version():
    r = loans_cliente.get("/version")
    assert r.status_code == 200
    assert r.json() == {"api": "prestamos", "version": "1"}
