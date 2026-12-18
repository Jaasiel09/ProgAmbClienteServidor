from datetime import date


def test_cp01_get_equipos(client):
    r = client.get("/api/v1/equipos")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) >= 3


def test_cp02_post_equipo_crea(client):
    payload = {
        "nombre": "HP ProBook 450",
        "tipo": "laptop",
        "marca": "HP",
        "modelo": "ProBook 450",
        "numero_inventario": "INV-004",
    }
    r = client.post("/api/v1/equipos", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["id"] == 4
    assert data["nombre"] == "HP ProBook 450"
    assert data["estado"] == "disponible"


def test_filtro_estado_disponible(client):
    r = client.get("/api/v1/equipos?estado=disponible")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 2
    for e in data:
        assert e["estado"] == "disponible"


def test_filtro_q_dell(client):
    r = client.get("/api/v1/equipos?q=dell")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 1
    for e in data:
        assert "dell" in (e["nombre"] + e["marca"]).lower()


def test_get_equipo_id(client):
    r = client.get("/api/v1/equipos/1")
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == 1
    assert data["numero_inventario"] == "INV-001"


def test_get_equipo_inexistente_404(client):
    r = client.get("/api/v1/equipos/999")
    assert r.status_code == 404
    body = r.json()
    assert body["error"]["codigo"] == "EQUIPO_NO_ENCONTRADO"


def test_post_equipo_numero_duplicado_409(client):
    payload = {
        "nombre": "Duplicado",
        "tipo": "laptop",
        "marca": "Dell",
        "modelo": "X",
        "numero_inventario": "INV-001",
    }
    r = client.post("/api/v1/equipos", json=payload)
    assert r.status_code == 409
    body = r.json()
    assert "error" in body
    assert body["error"]["codigo"] == "EQUIPO_DUPLICADO"


def test_post_equipo_faltan_campos_422(client):
    r = client.post("/api/v1/equipos", json={"nombre": ""})
    assert r.status_code == 422
    body = r.json()
    assert body["error"]["codigo"] == "VALIDACION_INVALIDA"
    assert len(body["error"]["detalles"]) >= 1


def test_patch_equipo_200(client):
    r = client.patch("/api/v1/equipos/1", json={"modelo": "Latitude E4"})
    assert r.status_code == 200
    data = r.json()
    assert data["modelo"] == "Latitude E4"
    assert data["nombre"] == "Dell Latitude 5540"


def test_delete_equipo_libre_204(client):
    r = client.delete("/api/v1/equipos/2")
    assert r.status_code == 204
    r2 = client.get("/api/v1/equipos/2")
    assert r2.status_code == 404


def test_delete_equipo_prestado_409(client):
    r = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": date.today().isoformat()},
    )
    assert r.status_code == 201
    r = client.delete("/api/v1/equipos/1")
    assert r.status_code == 409
    body = r.json()
    assert body["error"]["codigo"] == "EQUIPO_PRESTADO"
