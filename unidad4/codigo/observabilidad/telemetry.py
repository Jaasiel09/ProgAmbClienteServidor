"""Telemetría mínima: correlación, logs JSON, métricas y middleware FastAPI.

Señales:
  - Logs JSON estructurados (evento, timestamp UTC, correlation_id, ...)
  - Métricas agregadas por código de estado en GET /metrics
  - Recorrido correlacionado mediante la cabecera X-Correlation-ID
"""
import json
import time
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, Request

CORRELATION_HEADER = "X-Correlation-ID"

_CONFIG = {"service": "servicio", "log_file": "service.log"}
_METRICS = {"total": 0, "by_status": {}}


def configure(service: str, log_file: str) -> None:
    _CONFIG["service"] = service
    _CONFIG["log_file"] = log_file
    _METRICS["total"] = 0
    _METRICS["by_status"] = {}


def correlation(value: str | None = None) -> str:
    """Devuelve un UUID válido: normaliza el recibido o genera uno nuevo."""
    if value:
        try:
            return str(uuid.UUID(str(value).strip()))
        except (ValueError, AttributeError, TypeError):
            pass
    return str(uuid.uuid4())


def log(event: str, **fields) -> dict:
    """Escribe una línea JSON en el log configurado, con timestamp UTC y flush."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": _CONFIG["service"],
        "event": event,
        **fields,
    }
    line = json.dumps(record, ensure_ascii=False)
    with open(_CONFIG["log_file"], "a", encoding="utf-8") as f:
        f.write(line + "\n")
        f.flush()
    return record


def _record(status_code: int, duration_ms: float) -> None:
    _METRICS["total"] += 1
    key = str(status_code)
    bucket = _METRICS["by_status"].setdefault(key, {"count": 0, "total_ms": 0.0, "avg_ms": 0.0})
    bucket["count"] += 1
    bucket["total_ms"] = round(bucket["total_ms"] + duration_ms, 2)
    bucket["avg_ms"] = round(bucket["total_ms"] / bucket["count"], 2)


def metrics_snapshot() -> dict:
    total = _METRICS["total"]
    fallas = sum(v["count"] for k, v in _METRICS["by_status"].items() if k.startswith("5"))
    return {
        "service": _CONFIG["service"],
        "total": total,
        "by_status": _METRICS["by_status"],
        "failure_rate_pct": round((fallas / total) * 100, 2) if total else 0.0,
    }


def instrument(app: FastAPI, service: str, log_file: str) -> FastAPI:
    """Middleware de correlación/duración + endpoint GET /metrics."""
    configure(service, log_file)

    @app.middleware("http")
    async def _middleware(request: Request, call_next):
        cid = correlation(request.headers.get(CORRELATION_HEADER))
        request.state.correlation_id = cid
        inicio = time.perf_counter()
        log("request_start", correlation_id=cid, method=request.method, path=request.url.path)
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - inicio) * 1000, 2)
        response.headers[CORRELATION_HEADER] = cid
        if request.url.path != "/metrics":
            _record(response.status_code, duration_ms)
        log(
            "request_end",
            correlation_id=cid,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=duration_ms,
        )
        return response

    @app.get("/metrics")
    def metrics():
        return metrics_snapshot()

    return app
