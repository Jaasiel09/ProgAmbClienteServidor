"""Laboratorio OWASP API Security Top 10 (2023) — antes vs. después.

Fábrica `crear_api(corregida: bool)` que devuelve una app FastAPI con 5
vulnerabilidades (False) o con sus controles (True):

  API1  BOLA            GET /prestamos/{id}     (propietario/admin)
  API3  Exposición      GET /prestamos/{id}     (esquema Vista sin nota_interna)
  API4  Consumo         GET /catalogo?limite=   (1 <= limite <= 20)
  API5  BFLA            GET /admin/prestamos    (solo admin)
  API8  Configuración   GET /estado             (sin debug/ruta_interna)

El actor se identifica con el encabezado HTTP `X-Usuario`
(ej.: `X-Usuario: demo-ana`, `X-Usuario: demo-admin`).
"""
from fastapi import FastAPI, Header, HTTPException, Query, status
from pydantic import BaseModel


class Vista(BaseModel):
    """Esquema público de un préstamo: omite `nota_interna` (API3)."""

    id: int
    titular: str
    equipo: str
    estado: str


PRESTAMOS = {
    101: {
        "id": 101,
        "titular": "ana",
        "usuario": "demo-ana",
        "equipo": "Laptop",
        "estado": "activo",
        "nota_interna": "Canalizar solicitud con la coordinación",
    },
    102: {
        "id": 102,
        "titular": "luis",
        "usuario": "demo-luis",
        "equipo": "Proyector",
        "estado": "activo",
        "nota_interna": "Equipo con lámpara de repuesto",
    },
}

# 25 equipos para que limite=21 sea un valor observable
CATALOGO = [{"id": i, "equipo": f"Equipo de laboratorio {i}"} for i in range(1, 26)]


def crear_api(corregida: bool) -> FastAPI:
    app = FastAPI(
        title="Laboratorio OWASP API Top 10 (2023)",
        description=f"Modo {'CORREGIDO (después)' if corregida else 'VULNERABLE (antes)'}",
        version="1.0.0",
    )

    def usuario_actual(x_usuario: str | None = Header(default=None, alias="X-Usuario")):
        return x_usuario

    # ------------------------------------------------------------------
    # API1 (BOLA) + API3 (exposición de datos)
    # ------------------------------------------------------------------
    if corregida:
        @app.get("/prestamos/{loan_id}", response_model=Vista)
        def obtener_prestamo(loan_id: int, usuario: str | None = Header(default=None, alias="X-Usuario")):
            if usuario is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario requerido")
            prestamo = PRESTAMOS.get(loan_id)
            if prestamo is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Préstamo no encontrado")
            if usuario != "demo-admin" and usuario != prestamo["usuario"]:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Objeto no autorizado")
            return prestamo  # response_model=Vista elimina nota_interna
    else:
        @app.get("/prestamos/{loan_id}")
        def obtener_prestamo_vuln(loan_id: int):
            prestamo = PRESTAMOS.get(loan_id)
            if prestamo is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Préstamo no encontrado")
            return prestamo  # devuelve el objeto completo, incluido nota_interna y sin comprobar dueño

    # ------------------------------------------------------------------
    # API4 (consumo excesivo de recursos)
    # ------------------------------------------------------------------
    if corregida:
        @app.get("/catalogo")
        def catalogo(limite: int = Query(default=10, ge=1, le=20)):
            return {"limite": limite, "total": len(CATALOGO), "items": CATALOGO[:limite]}
    else:
        @app.get("/catalogo")
        def catalogo_vuln(limite: int = 10):
            return {"limite": limite, "total": len(CATALOGO), "items": CATALOGO[:limite]}

    # ------------------------------------------------------------------
    # API5 (BFLA: función administrativa sin autorización)
    # ------------------------------------------------------------------
    if corregida:
        @app.get("/admin/prestamos")
        def admin_prestamos(usuario: str | None = Header(default=None, alias="X-Usuario")):
            if usuario is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario requerido")
            if usuario != "demo-admin":
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Se requiere rol admin")
            return {"total": len(PRESTAMOS), "prestamos": list(PRESTAMOS.values())}
    else:
        @app.get("/admin/prestamos")
        def admin_prestamos_vuln():
            return {"total": len(PRESTAMOS), "prestamos": list(PRESTAMOS.values())}

    # ------------------------------------------------------------------
    # API8 (Security Misconfiguration: fuga de información de depuración)
    # ------------------------------------------------------------------
    if corregida:
        @app.get("/estado")
        def estado():
            return {"estado": "ok"}
    else:
        @app.get("/estado")
        def estado_vuln():
            return {
                "estado": "ok",
                "debug": {"modo": "depuracion", "traza": True},
                "ruta_interna": "/srv/neex/prestamos/data/prestamos.db",
            }

    return app


# App por defecto para inspección manual: modo vulnerable
app = crear_api(corregida=False)
