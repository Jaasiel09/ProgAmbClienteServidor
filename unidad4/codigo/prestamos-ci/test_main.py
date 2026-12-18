"""Pruebas de la API de préstamos para la canalización CI.

Acuerdo crítico C01-C09 (9 casos con @pytest.mark.critical) + N01
(test_missing_object, no crítico). Los 9 críticos son:
  C01 test_login_invalid
  C02 test_missing_token
  C03 test_allowed
  C04 test_object_denied
  C05 test_role_denied
  C06 test_admin
  C07 test_expired
  C08 test_invalid_signature
  C09 test_luis_cannot_read_ana_101 (actividad integradora)
"""
import os
from datetime import datetime, timedelta, timezone

os.environ.setdefault("JWT_SECRET", "clave-de-pruebas-con-mas-de-32-caracteres-1234")

import jwt
import pytest
from fastapi.testclient import TestClient

import main
from main import JWT_AUDIENCE, JWT_ISSUER, app

client = TestClient(app)


def login(usuario: str, password: str) -> str:
    r = client.post("/login", json={"usuario": usuario, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.critical
def test_login_invalid():
    r = client.post("/login", json={"usuario": "ana", "password": "incorrecta"})
    assert r.status_code == 401


@pytest.mark.critical
def test_missing_token():
    r = client.get("/prestamos/101")
    assert r.status_code == 401


@pytest.mark.critical
def test_allowed():
    token = login("ana", "u1")
    r = client.get("/prestamos/101", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["id"] == 101


@pytest.mark.critical
def test_object_denied():
    token = login("ana", "u1")
    r = client.get("/prestamos/102", headers=auth(token))
    assert r.status_code == 403
    assert r.json()["detail"] == "Objeto no autorizado"


@pytest.mark.critical
def test_role_denied():
    token = login("ana", "u1")
    r = client.get("/admin/prestamos", headers=auth(token))
    assert r.status_code == 403


@pytest.mark.critical
def test_admin():
    token = login("admin", "u3")
    r = client.get("/admin/prestamos", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["total"] >= 2


def test_missing_object():
    """N01: caso no crítico."""
    token = login("ana", "u1")
    r = client.get("/prestamos/999", headers=auth(token))
    assert r.status_code == 404


def _token_expirado():
    ahora = datetime.now(timezone.utc)
    payload = {
        "sub": "ana",
        "rol": "alumno",
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": ahora - timedelta(seconds=300),
        "exp": ahora - timedelta(seconds=60),
    }
    return jwt.encode(payload, main.JWT_SECRET, algorithm="HS256")


@pytest.mark.critical
def test_expired():
    r = client.get("/prestamos/101", headers=auth(_token_expirado()))
    assert r.status_code == 401
    assert r.json()["detail"] == "Token expirado"


@pytest.mark.critical
def test_invalid_signature():
    ahora = datetime.now(timezone.utc)
    payload = {
        "sub": "ana",
        "rol": "alumno",
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": ahora,
        "exp": ahora + timedelta(seconds=60),
    }
    token = jwt.encode(
        payload, "otra-firma-secreta-distinta-con-32-caracteres-xyz", algorithm="HS256"
    )
    r = client.get("/prestamos/101", headers=auth(token))
    assert r.status_code == 401
    assert r.json()["detail"] == "Token inválido"


# C09 (actividad integradora): Luis no puede consultar el préstamo 101 de Ana
@pytest.mark.critical
def test_luis_cannot_read_ana_101():
    token = login("luis", "u2")
    r = client.get("/prestamos/101", headers=auth(token))
    assert r.status_code == 403
    assert r.json()["detail"] == "Objeto no autorizado"


# Reto individual (no críticos para el gate)
def test_ana_accede_a_su_prestamo_103():
    token = login("ana", "u1")
    r = client.get("/prestamos/103", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["usuario"] == "ana"


def test_supervisor_lectura_global():
    token = login("sofia", "u4")
    r = client.get("/prestamos/102", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["id"] == 102


def test_supervisor_denegado_en_admin():
    token = login("sofia", "u4")
    r = client.get("/admin/prestamos", headers=auth(token))
    assert r.status_code == 403
