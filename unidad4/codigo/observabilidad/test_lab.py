"""Pruebas del laboratorio de observabilidad.

Uso:
    EXPECTED=503 PYTHONPATH=... pytest -q test_lab.py
    EXPECTED=200 PYTHONPATH=... pytest -q test_lab.py

Cada ejecución arranca Inventario y Préstamos reales (uvicorn) en puertos de
prueba, con SIMULAR_FALLA=1 cuando EXPECTED=503 y SIMULAR_FALLA=0 cuando 200.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx
import pytest

HERE = Path(__file__).resolve().parent
EXPECTED = int(os.environ.get("EXPECTED", "200"))
PUERTO_INVENTARIO = 8061
PUERTO_PRESTAMOS = 8060
BASE_PRESTAMOS = f"http://127.0.0.1:{PUERTO_PRESTAMOS}"
BASE_INVENTARIO = f"http://127.0.0.1:{PUERTO_INVENTARIO}"


def _esperar(url, timeout=15.0):
    limite = time.time() + timeout
    while time.time() < limite:
        try:
            httpx.get(url, timeout=1.0)
            return True
        except Exception:
            time.sleep(0.25)
    return False


@pytest.fixture(scope="module")
def servicios():
    tmp = Path("/tmp/opencode") / f"obs_test_{EXPECTED}_{uuid.uuid4().hex[:8]}"
    tmp.mkdir(parents=True, exist_ok=True)
    log_loans = tmp / "loans.log"
    log_inv = tmp / "inventory.log"
    env_base = os.environ.copy()
    env_base["PYTHONPATH"] = str(HERE.parents[2] / ".pylibs")

    env_inv = env_base | {
        "LOG_FILE": str(log_inv),
        "SIMULAR_FALLA": "1" if EXPECTED == 503 else "0",
    }
    env_loans = env_base | {
        "LOG_FILE": str(log_loans),
        "INVENTORY_URL": BASE_INVENTARIO,
    }
    procs = []
    out_inv = open(tmp / "uvicorn_inventory.out", "w", encoding="utf-8")
    out_loans = open(tmp / "uvicorn_loans.out", "w", encoding="utf-8")
    try:
        procs.append(subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "inventory:app", "--host", "127.0.0.1",
             "--port", str(PUERTO_INVENTARIO), "--log-level", "warning"],
            cwd=str(HERE), env=env_inv, stdout=out_inv, stderr=subprocess.STDOUT))
        procs.append(subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "loans:app", "--host", "127.0.0.1",
             "--port", str(PUERTO_PRESTAMOS), "--log-level", "warning"],
            cwd=str(HERE), env=env_loans, stdout=out_loans, stderr=subprocess.STDOUT))

        if not _esperar(BASE_INVENTARIO + "/inventario/1"):
            raise RuntimeError("Inventario no arrancó")
        if not _esperar(BASE_PRESTAMOS + "/openapi.json"):
            raise RuntimeError("Préstamos no arrancó")
        yield {"log_loans": log_loans, "log_inv": log_inv}
    finally:
        for p in procs:
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=5)
        out_inv.close()
        out_loans.close()
        shutil.rmtree(tmp, ignore_errors=True)


def test_loans_responde_estado_esperado(servicios):
    cid = str(uuid.uuid4())
    r = httpx.get(
        BASE_PRESTAMOS + "/prestamos/101",
        headers={"X-Correlation-ID": cid},
        timeout=5.0,
    )
    assert r.status_code == EXPECTED
    assert r.headers["X-Correlation-ID"] == cid


def test_correlation_id_en_logs(servicios):
    cid = str(uuid.uuid4())
    r = httpx.get(
        BASE_PRESTAMOS + "/prestamos/101",
        headers={"X-Correlation-ID": cid},
        timeout=5.0,
    )
    assert r.status_code == EXPECTED
    assert r.headers["X-Correlation-ID"] == cid

    eventos_loans = [
        json.loads(linea) for linea in servicios["log_loans"].read_text(encoding="utf-8").splitlines()
        if cid in linea
    ]
    eventos_inv = [
        json.loads(linea) for linea in servicios["log_inv"].read_text(encoding="utf-8").splitlines()
        if cid in linea
    ]
    assert eventos_loans, "El correlation_id no aparece en loans.log"
    assert eventos_inv, "El correlation_id no aparece en inventory.log"
    nombres_loans = [e["event"] for e in eventos_loans]
    nombres_inv = [e["event"] for e in eventos_inv]
    assert "inventory_call_start" in nombres_loans
    assert "inventory_call_end" in nombres_loans
    if EXPECTED == 503:
        assert "storage_unavailable" in nombres_inv
        assert r.json()["detail"] == "Servicio temporalmente no disponible"
    else:
        assert r.json()["estado"] == "activo"
