from datetime import date


def _hoy():
    return date.today().isoformat()


def test_cp03_crear_prestamo_201(client):
    r = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": _hoy()},
    )
    assert r.status_code == 201
    data = r.json()
    assert data["usuario_id"] == 1
    assert data["equipo_id"] == 1
    assert data["estado"] == "activo"
    assert data["fecha_devolucion"] is None
    r2 = client.get("/api/v1/equipos/1")
    assert r2.json()["estado"] == "prestado"


def test_cp04_devolucion_200(client):
    r = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": _hoy()},
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    r = client.patch(f"/api/v1/prestamos/{pid}", json={"estado": "devuelto"})
    assert r.status_code == 200
    data = r.json()
    assert data["estado"] == "devuelto"
    assert data["fecha_devolucion"] is not None
    r2 = client.get("/api/v1/equipos/1")
    assert r2.json()["estado"] == "disponible"


def test_cn01_usuario_inexistente_404(client):
    r = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 999, "equipo_id": 1, "fecha_prestamo": _hoy()},
    )
    assert r.status_code == 404
    body = r.json()
    assert body["error"]["codigo"] == "USUARIO_NO_ENCONTRADO"


def test_cn03_equipo_ocupado_409(client):
    r1 = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": _hoy()},
    )
    assert r1.status_code == 201
    r2 = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 2, "equipo_id": 1, "fecha_prestamo": _hoy()},
    )
    assert r2.status_code == 409
    body = r2.json()
    assert body["error"]["codigo"] == "EQUIPO_NO_DISPONIBLE"


def test_cn04_usuario_inactivo_409(client):
    r = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 3, "equipo_id": 2, "fecha_prestamo": _hoy()},
    )
    assert r.status_code == 409
    body = r.json()
    assert body["error"]["codigo"] == "USUARIO_INACTIVO"


def test_cn05_limite_prestamos_409(client):
    r1 = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": _hoy()},
    )
    assert r1.status_code == 201
    r2 = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 2, "fecha_prestamo": _hoy()},
    )
    assert r2.status_code == 201
    r3 = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 3, "fecha_prestamo": _hoy()},
    )
    assert r3.status_code == 409
    body = r3.json()
    assert body["error"]["codigo"] == "LIMITE_PRESTAMOS"


def test_cn06_devolucion_duplicada_409(client):
    r = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": _hoy()},
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    r1 = client.patch(f"/api/v1/prestamos/{pid}", json={"estado": "devuelto"})
    assert r1.status_code == 200
    r2 = client.patch(f"/api/v1/prestamos/{pid}", json={"estado": "devuelto"})
    assert r2.status_code == 409
    body = r2.json()
    assert body["error"]["codigo"] == "DEVOLUCION_DUPLICADA"


def test_fecha_pasada_422(client):
    r = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": "2020-01-01"},
    )
    assert r.status_code == 422
    body = r.json()
    assert body["error"]["codigo"] == "VALIDACION_INVALIDA"


def test_get_prestamo_id_200_y_404(client):
    r = client.post(
        "/api/v1/prestamos",
        json={"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": _hoy()},
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    r = client.get(f"/api/v1/prestamos/{pid}")
    assert r.status_code == 200
    assert r.json()["id"] == pid
    r = client.get("/api/v1/prestamos/999")
    assert r.status_code == 404
    body = r.json()
    assert body["error"]["codigo"] == "PRESTAMO_NO_ENCONTRADO"
