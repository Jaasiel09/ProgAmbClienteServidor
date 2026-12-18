"""Pruebas de la Práctica 02: JWT, RBAC y BOLA.

9 pruebas de la guía + 4 del reto individual (supervisor y préstamo 103).
"""
import os
from datetime import datetime, timedelta, timezone

os.environ.setdefault("JWT_SECRET", "clave-de-pruebas-con-mas-de-32-caracteres-1234")

import jwt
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


# ---------------------------------------------------------------------------
# 9 pruebas de la guía
# ---------------------------------------------------------------------------
def test_login_invalid():
    r = client.post("/login", json={"usuario": "ana", "password": "incorrecta"})
    assert r.status_code == 401


def test_missing_token():
    r = client.get("/prestamos/101")
    assert r.status_code == 401


def test_allowed():
    token = login("ana", "u1")
    r = client.get("/prestamos/101", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["id"] == 101


def test_object_denied():
    token = login("ana", "u1")
    r = client.get("/prestamos/102", headers=auth(token))
    assert r.status_code == 403
    assert r.json()["detail"] == "Objeto no autorizado"


def test_role_denied():
    token = login("ana", "u1")
    r = client.get("/admin/prestamos", headers=auth(token))
    assert r.status_code == 403


def test_admin():
    token = login("admin", "u3")
    r = client.get("/admin/prestamos", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["total"] >= 2


def test_missing_object():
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


def test_expired():
    r = client.get("/prestamos/101", headers=auth(_token_expirado()))
    assert r.status_code == 401
    assert r.json()["detail"] == "Token expirado"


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


# ---------------------------------------------------------------------------
# Reto individual: rol supervisor y préstamo 103 de Ana (4 pruebas nuevas)
# ---------------------------------------------------------------------------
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


def test_luis_denegado_en_prestamo_101_de_ana():
    token = login("luis", "u2")
    r = client.get("/prestamos/101", headers=auth(token))
    assert r.status_code == 403
    assert r.json()["detail"] == "Objeto no autorizado"
