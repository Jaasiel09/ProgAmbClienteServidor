from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _login(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_rbac_confidential_visibility():
    with TestClient(app) as c:
        rep_token = c.post(
            "/api/v1/auth/login",
            data={"username": "reportante@institucion.edu.mx", "password": "Reportante123!"},
        ).json()["access_token"]

        sup_token = c.post(
            "/api/v1/auth/login",
            data={"username": "supervisor@institucion.edu.mx", "password": "Supervisor123!"},
        ).json()["access_token"]

        # Crear reporte confidencial como reportante
        created = c.post(
            "/api/v1/incidents",
            headers={"Authorization": f"Bearer {rep_token}"},
            json={
                "title": "Incidente confidencial de prueba",
                "description": "Detalle reservado para verificación de acceso.",
                "category": "Seguridad Física",
                "location": "SITE",
                "priority": "alta",
                "is_confidential": True,
            },
        )
        assert created.status_code == 201
        inc_id = created.json()["id"]

        # Supervisor sí puede verlo
        sup_get = c.get(f"/api/v1/incidents/{inc_id}", headers={"Authorization": f"Bearer {sup_token}"})
        assert sup_get.status_code == 200

        # Trazabilidad registrada
        audit = c.get(f"/api/v1/incidents/{inc_id}/audit", headers={"Authorization": f"Bearer {sup_token}"})
        assert audit.status_code == 200
        assert len(audit.json()) >= 1


def test_metrics_endpoint():
    with TestClient(app) as c:
        sup_token = c.post(
            "/api/v1/auth/login",
            data={"username": "supervisor@institucion.edu.mx", "password": "Supervisor123!"},
        ).json()["access_token"]
        res = c.get("/api/v1/metrics", headers={"Authorization": f"Bearer {sup_token}"})
        assert res.status_code == 200
        data = res.json()
        assert "total_incidents" in data
        assert data["total_incidents"] >= 4
