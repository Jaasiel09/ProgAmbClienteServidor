"""Corte vertical mínimo: Sistema de Reservación de Laboratorios.

Responsabilidades:
  1. Base de datos SQLite (tabla `reservaciones`).
  2. Modelo Pydantic `ReservacionEntrada` con validador de horario.
  3. Inicialización de la API + CORS para el cliente del puerto 5500.
  4. POST /api/reservaciones  -> 201 / 409 (regla de no traslape) / 422.
  5. GET  /api/reservaciones  -> 200.
"""
from contextlib import closing
from datetime import date, time
import sqlite3

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

# ---------------------------------------------------------------------------
# 1. Base de datos SQLite
# ---------------------------------------------------------------------------
RUTA_BD = "reservaciones.db"


def conectar() -> sqlite3.Connection:
    """Abre una conexión a SQLite con filas accesibles por nombre."""
    conexion = sqlite3.connect(RUTA_BD)
    conexion.row_factory = sqlite3.Row
    return conexion


def inicializar_bd() -> None:
    """Crea la tabla `reservaciones` si no existe."""
    with closing(conectar()) as conexion:
        conexion.execute(
            """
            CREATE TABLE IF NOT EXISTS reservaciones (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                laboratorio TEXT    NOT NULL,
                fecha       TEXT    NOT NULL,
                hora_inicio TEXT    NOT NULL,
                hora_fin    TEXT    NOT NULL,
                motivo      TEXT    NOT NULL,
                estado      TEXT    NOT NULL DEFAULT 'CONFIRMADA'
            )
            """
        )
        conexion.commit()


# ---------------------------------------------------------------------------
# 2. Modelo Pydantic de entrada (validación de forma y de horario)
# ---------------------------------------------------------------------------
class ReservacionEntrada(BaseModel):
    laboratorio: str
    fecha: date
    hora_inicio: time
    hora_fin: time
    motivo: str

    @field_validator("hora_fin")
    @classmethod
    def hora_fin_posterior(cls, hora_fin: time, info) -> time:
        hora_inicio = info.data.get("hora_inicio")
        if hora_inicio is not None and hora_fin <= hora_inicio:
            raise ValueError("hora_fin debe ser posterior a hora_inicio")
        return hora_fin

    @field_validator("laboratorio", "motivo")
    @classmethod
    def texto_no_vacio(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("el campo no puede estar vacío")
        return valor.strip()


# ---------------------------------------------------------------------------
# 3. Inicialización de la API + CORS para http://127.0.0.1:5500
# ---------------------------------------------------------------------------
app = FastAPI(title="API de Reservación de Laboratorios", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.on_event("startup")
def al_iniciar() -> None:
    inicializar_bd()


# ---------------------------------------------------------------------------
# 4. POST /api/reservaciones (regla de negocio: no traslape)
# ---------------------------------------------------------------------------
@app.post("/api/reservaciones", status_code=status.HTTP_201_CREATED)
def crear_reservacion(entrada: ReservacionEntrada):
    inicio = entrada.hora_inicio.strftime("%H:%M")
    fin = entrada.hora_fin.strftime("%H:%M")
    fecha = entrada.fecha.isoformat()

    with closing(conectar()) as conexion:
        # Dos intervalos se traslapan si: inicio_existente < fin_nuevo
        #                                Y fin_existente   > inicio_inicio_nuevo
        traslape = conexion.execute(
            """
            SELECT id, hora_inicio, hora_fin
              FROM reservaciones
             WHERE laboratorio = ?
               AND fecha = ?
               AND estado = 'CONFIRMADA'
               AND hora_inicio < ?
               AND hora_fin    > ?
             LIMIT 1
            """,
            (entrada.laboratorio, fecha, fin, inicio),
        ).fetchone()

        if traslape is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"El laboratorio {entrada.laboratorio} ya está reservado "
                    f"el {fecha} de {traslape['hora_inicio']} a "
                    f"{traslape['hora_fin']} (id={traslape['id']})"
                ),
            )

        cursor = conexion.execute(
            """
            INSERT INTO reservaciones
                (laboratorio, fecha, hora_inicio, hora_fin, motivo, estado)
            VALUES (?, ?, ?, ?, ?, 'CONFIRMADA')
            """,
            (entrada.laboratorio, fecha, inicio, fin, entrada.motivo),
        )
        conexion.commit()
        nuevo_id = cursor.lastrowid

    return {
        "id": nuevo_id,
        "laboratorio": entrada.laboratorio,
        "fecha": fecha,
        "hora_inicio": inicio,
        "hora_fin": fin,
        "motivo": entrada.motivo,
        "estado": "CONFIRMADA",
    }


# ---------------------------------------------------------------------------
# 5. GET /api/reservaciones
# ---------------------------------------------------------------------------
@app.get("/api/reservaciones")
def listar_reservaciones():
    with closing(conectar()) as conexion:
        filas = conexion.execute(
            "SELECT * FROM reservaciones ORDER BY fecha, hora_inicio"
        ).fetchall()
    return [dict(fila) for fila in filas]
