"""API de préstamos con autenticación JWT, contraseñas Argon2, RBAC y prevención de BOLA.

Unidad 4 · Práctica 02 · Seguridad en servicios (JWT + RBAC + BOLA)
Ejecutar:
    export JWT_SECRET="<cadena de al menos 32 caracteres>"
    PYTHONPATH=/srv/neex/proyectos/TareasAngel/.pylibs python3 -m uvicorn main:app --port 8050
"""
import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Configuración de seguridad
# ---------------------------------------------------------------------------
JWT_SECRET = os.environ.get("JWT_SECRET", "")
if len(JWT_SECRET) < 32:
    raise RuntimeError(
        "JWT_SECRET debe estar definido por variable de entorno y tener al menos 32 caracteres"
    )

JWT_ALGORITHM = "HS256"
JWT_TTL = 120  # segundos
JWT_ISSUER = "prestamos-seguros"
JWT_AUDIENCE = "prestamos-api"

ph = PasswordHasher()
DUMMY_HASH = ph.hash("dummy-password-para-evitar-enumeracion")

# ---------------------------------------------------------------------------
# Datos ficticios (usuarios y préstamos)
# ---------------------------------------------------------------------------
USUARIOS = {
    "ana": {
        "id": "u1",
        "usuario": "ana",
        "password_hash": ph.hash("u1"),
        "rol": "alumno",
    },
    "luis": {
        "id": "u2",
        "usuario": "luis",
        "password_hash": ph.hash("u2"),
        "rol": "alumno",
    },
    "admin": {
        "id": "u3",
        "usuario": "admin",
        "password_hash": ph.hash("u3"),
        "rol": "admin",
    },
    # Reto individual: rol supervisor con lectura global sin acceso a /admin/prestamos
    "sofia": {
        "id": "u4",
        "usuario": "sofia",
        "password_hash": ph.hash("u4"),
        "rol": "supervisor",
    },
}

PRESTAMOS = {
    101: {
        "id": 101,
        "usuario_id": "u1",
        "usuario": "ana",
        "equipo": "Laptop",
        "estado": "activo",
    },
    102: {
        "id": 102,
        "usuario_id": "u2",
        "usuario": "luis",
        "equipo": "Proyector",
        "estado": "activo",
    },
    # Reto individual: préstamo 103 de Ana
    103: {
        "id": 103,
        "usuario_id": "u1",
        "usuario": "ana",
        "equipo": "Tablet",
        "estado": "activo",
    },
}

# ---------------------------------------------------------------------------
# Esquemas y utilidades JWT
# ---------------------------------------------------------------------------
class Credenciales(BaseModel):
    usuario: str
    password: str


class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = JWT_TTL


security = HTTPBearer(auto_error=False)


def crear_token(usuario: dict) -> str:
    ahora = datetime.now(timezone.utc)
    payload = {
        "sub": usuario["usuario"],
        "rol": usuario["rol"],
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": ahora,
        "exp": ahora + timedelta(seconds=JWT_TTL),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verificar_password(usuario: dict | None, password: str) -> bool:
    """Verifica con Argon2; si el usuario no existe verifica contra DUMMY_HASH
    para no revelar por tiempo si la cuenta existe."""
    objetivo = usuario["password_hash"] if usuario else DUMMY_HASH
    try:
        ph.verify(objetivo, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False
    return usuario is not None


def current_user(
    cred: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict:
    if cred is None or not cred.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token requerido",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(
            cred.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    usuario = USUARIOS.get(payload.get("sub", ""))
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return usuario


def require_admin(usuario: dict = Depends(current_user)) -> dict:
    if usuario["rol"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol admin",
        )
    return usuario


# ---------------------------------------------------------------------------
# Aplicación FastAPI
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Préstamos Seguros",
    description="API de préstamos con JWT (HS256, exp=120 s, iss, aud), Argon2, RBAC y anti-BOLA.",
    version="1.0.0",
)


@app.post("/login", response_model=TokenRespuesta, tags=["auth"])
def login(datos: Credenciales):
    usuario = USUARIOS.get(datos.usuario)
    if not verificar_password(usuario, datos.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenRespuesta(access_token=crear_token(usuario))


@app.get("/me", tags=["auth"])
def me(usuario: dict = Depends(current_user)):
    return {
        "id": usuario["id"],
        "usuario": usuario["usuario"],
        "rol": usuario["rol"],
    }


@app.get("/admin/prestamos", tags=["admin"])
def admin_prestamos(_: dict = Depends(require_admin)):
    return {"total": len(PRESTAMOS), "prestamos": list(PRESTAMOS.values())}


@app.get("/prestamos/{loan_id}", tags=["prestamos"])
def obtener_prestamo(loan_id: int, usuario: dict = Depends(current_user)):
    prestamo = PRESTAMOS.get(loan_id)
    if prestamo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Préstamo no encontrado",
        )

    es_propietario = prestamo["usuario_id"] == usuario["id"]
    es_admin = usuario["rol"] == "admin"
    # Supervisor: lectura global (reto individual), sin acceso a /admin/prestamos
    es_supervisor = usuario["rol"] == "supervisor"

    if not (es_propietario or es_admin or es_supervisor):
        # Mensaje exacto usado también en la práctica de CI
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Objeto no autorizado",
        )
    return prestamo
