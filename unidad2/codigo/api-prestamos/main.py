from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from database import Base, engine
from errors import AppError
from routers.equipos import router as equipos_router
from routers.prestamos import router as prestamos_router

app = FastAPI(title="API de Préstamo de Equipos", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _crear_tablas():
    Base.metadata.create_all(bind=engine)


def _campo_error(error):
    loc = error.get("loc", ())
    if len(loc) >= 2:
        return str(loc[-1])
    return "body"


@app.exception_handler(AppError)
async def manejar_app_error(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "codigo": exc.codigo,
                "mensaje": exc.mensaje,
                "detalles": exc.detalles,
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def manejar_request_validation_error(request, exc):
    detalles = [
        {"campo": _campo_error(error), "mensaje": error.get("msg", "")}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "codigo": "VALIDACION_INVALIDA",
                "mensaje": "Los datos enviados no son válidos",
                "detalles": detalles,
            }
        },
    )


app.include_router(equipos_router, prefix="/api/v1")
app.include_router(prestamos_router, prefix="/api/v1")
