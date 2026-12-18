#!/usr/bin/env python3
"""Reproduce el escenario completo de observabilidad (Práctica 04).

1. Inventario SIMULAR_FALLA=1 + Préstamos -> 3 peticiones con HTTP 503.
2. Se reinicia Inventario SIMULAR_FALLA=0 (Préstamos sigue vivo) -> 2 peticiones HTTP 200.
3. Se consulta /metrics y se generan CSV y resumen.
4. Se detiene Inventario por completo -> inventory_connection_error + HTTP 503.
"""
import csv
import json
import os
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
DATOS = HERE.parent.parent / "datos"
DATOS.mkdir(parents=True, exist_ok=True)
PYLIBS = str(HERE.parents[2] / ".pylibs")

PUERTO_INV = 8051
PUERTO_LOANS = 8050
HOY = "2026-12-17"


def env_base():
    env = os.environ.copy()
    env["PYTHONPATH"] = PYLIBS
    return env


def iniciar_inventario(falla: bool, log_file: Path):
    env = env_base() | {
        "SIMULAR_FALLA": "1" if falla else "0",
        "LOG_FILE": str(log_file),
    }
    log = log_file.with_suffix(".uvicorn.log")
    f = open(log, "a", encoding="utf-8")
    p = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "inventory:app", "--host", "127.0.0.1",
         "--port", str(PUERTO_INV), "--log-level", "warning"],
        cwd=str(HERE), env=env, stdout=f, stderr=subprocess.STDOUT)
    return p, f


def iniciar_loans(log_file: Path, inventory_url: str):
    env = env_base() | {"LOG_FILE": str(log_file), "INVENTORY_URL": inventory_url}
    log = log_file.with_suffix(".uvicorn.log")
    f = open(log, "a", encoding="utf-8")
    p = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "loans:app", "--host", "127.0.0.1",
         "--port", str(PUERTO_LOANS), "--log-level", "warning"],
        cwd=str(HERE), env=env, stdout=f, stderr=subprocess.STDOUT)
    return p, f


def esperar(url: str, timeout: float = 15.0):
    limite = time.time() + timeout
    while time.time() < limite:
        try:
            httpx.get(url, timeout=1.0)
            return True
        except Exception:
            time.sleep(0.25)
    return False


def esperar_tcp(puerto: int, timeout: float = 15.0):
    """Espera el puerto TCP sin generar peticiones HTTP que contaminen métricas."""
    limite = time.time() + timeout
    while time.time() < limite:
        try:
            with socket.create_connection(("127.0.0.1", puerto), timeout=1.0):
                time.sleep(0.2)
                return True
        except OSError:
            time.sleep(0.25)
    return False


def detener(p, f):
    p.terminate()
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(timeout=5)
    f.close()


def pedir_curl(ruta: str, cid: str) -> str:
    cmd = ["curl", "-s", "-i", "-H", f"X-Correlation-ID: {cid}", ruta]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
    return out.replace("\r\n", "\n")


def main():
    for nombre in ("p04_loans.log", "p04_inventory_fail.log", "p04_inventory_ok.log",
                   "p04_integradora_loans.log"):
        Path(DATOS / nombre).unlink(missing_ok=True)
        Path(DATOS / nombre).with_suffix(".uvicorn.log").unlink(missing_ok=True)

    inv_p = inv_f = loans_p = loans_f = None
    cids = []
    registros = []
    try:
        inv_p, inv_f = iniciar_inventario(True, DATOS / "p04_inventory_fail.log")
        loans_p, loans_f = iniciar_loans(DATOS / "p04_loans.log", f"http://127.0.0.1:{PUERTO_INV}")
        if not esperar_tcp(PUERTO_INV):
            raise RuntimeError("inventario (falla) no arrancó")
        if not esperar_tcp(PUERTO_LOANS):
            raise RuntimeError("loans no arrancó")

        # 3 peticiones con Inventario en falla -> 503
        falla_raw = None
        for i in range(1, 4):
            cid = str(uuid.uuid4())
            raw = pedir_curl(f"http://127.0.0.1:{PUERTO_LOANS}/prestamos/101", cid)
            status = int(raw.splitlines()[0].split()[1])
            cids.append({"fase": "falla", "n": i, "cid": cid, "status": status})
            registros.append({"fase": "falla", "n": i, "cid": cid, "status": status})
            if i == 1:
                falla_raw = raw
            print(f"falla {i}: HTTP {status} cid={cid}")
        (DATOS / "p04_falla_503_headers.txt").write_text(falla_raw, encoding="utf-8")

        # Reiniciar solo Inventario en modo normal; Préstamos sigue vivo
        detener(inv_p, inv_f)
        inv_p = inv_f = None
        inv_p, inv_f = iniciar_inventario(False, DATOS / "p04_inventory_ok.log")
        if not esperar_tcp(PUERTO_INV):
            raise RuntimeError("inventario (normal) no arrancó")

        ok_raw = None
        for i in range(1, 3):
            cid = str(uuid.uuid4())
            raw = pedir_curl(f"http://127.0.0.1:{PUERTO_LOANS}/prestamos/101", cid)
            status = int(raw.splitlines()[0].split()[1])
            cids.append({"fase": "normal", "n": i, "cid": cid, "status": status})
            registros.append({"fase": "normal", "n": i, "cid": cid, "status": status})
            if i == 1:
                ok_raw = raw
            print(f"normal {i}: HTTP {status} cid={cid}")
        (DATOS / "p04_normal_200_headers.txt").write_text(ok_raw, encoding="utf-8")

        # Métricas de Préstamos (excluyendo /metrics)
        metrics_raw = subprocess.run(
            ["curl", "-s", f"http://127.0.0.1:{PUERTO_LOANS}/metrics"],
            capture_output=True, text=True, timeout=10).stdout
        metrics = json.loads(metrics_raw)
        (DATOS / "p04_metrics.json").write_text(
            json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
        print("metrics:", json.dumps(metrics, ensure_ascii=False))

    finally:
        for p, f in ((inv_p, inv_f), (loans_p, loans_f)):
            if p is not None:
                detener(p, f)

    (DATOS / "p04_cids.json").write_text(
        json.dumps(cids, ensure_ascii=False, indent=2), encoding="utf-8")

    # CSV por petición desde el log JSON de Préstamos (eventos request_end de /prestamos)
    filas = []
    for linea in (DATOS / "p04_loans.log").read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(linea)
        except Exception:
            continue
        if ev.get("event") == "request_end" and ev.get("path") == "/prestamos/101":
            filas.append({
                "timestamp": ev["timestamp"],
                "correlation_id": ev["correlation_id"],
                "status": ev["status"],
                "duration_ms": ev["duration_ms"],
            })
    with open(DATOS / "p04_metricas.csv", "w", newline="", encoding="utf-8") as fcsv:
        w = csv.DictWriter(fcsv, fieldnames=["timestamp", "correlation_id", "status", "duration_ms"])
        w.writeheader()
        w.writerows(filas)

    resumen = []
    for estado in ("503", "200"):
        ds = [r["duration_ms"] for r in filas if str(r["status"]) == estado]
        if ds:
            resumen.append({
                "status": estado,
                "count": len(ds),
                "total_ms": round(sum(ds), 2),
                "avg_ms": round(sum(ds) / len(ds), 2),
                "min_ms": min(ds),
                "max_ms": max(ds),
            })
    total = len(filas)
    fallas = sum(1 for r in filas if str(r["status"]).startswith("5"))
    resumen_txt = [
        "Práctica 04 · Resumen de métricas (datos reales de p04_loans.log)",
        f"Total de peticiones a /prestamos/101: {total}",
        f"Fallas 503: {fallas} · Tasa acumulada de fallas: {round(fallas/total*100, 2) if total else 0}%",
        "",
        "status | count | total_ms | avg_ms | min_ms | max_ms",
    ]
    for r in resumen:
        resumen_txt.append(
            f"{r['status']:>6} | {r['count']:>5} | {r['total_ms']:>8} | {r['avg_ms']:>6} | {r['min_ms']:>6} | {r['max_ms']:>6}"
        )
    (DATOS / "p04_metricas_resumen.txt").write_text("\n".join(resumen_txt), encoding="utf-8")
    print("\n".join(resumen_txt))

    # ------------------------------------------------------------------
    # Actividad integradora: Inventario detenido por completo -> connection error
    # ------------------------------------------------------------------
    loans_p, loans_f = iniciar_loans(DATOS / "p04_integradora_loans.log",
                                     f"http://127.0.0.1:{PUERTO_INV}")
    try:
        if not esperar_tcp(PUERTO_LOANS):
            raise RuntimeError("loans integradora no arrancó")
        cid = str(uuid.uuid4())
        raw = pedir_curl(f"http://127.0.0.1:{PUERTO_LOANS}/prestamos/101", cid)
        status = int(raw.splitlines()[0].split()[1])
        (DATOS / "p04_integradora_503.txt").write_text(raw, encoding="utf-8")
        (DATOS / "p04_integradora_cid.txt").write_text(cid + "\n", encoding="utf-8")
        # solo lineas del log de esta peticion
        lineas = [
            l for l in (DATOS / "p04_integradora_loans.log").read_text(encoding="utf-8").splitlines()
            if cid in l
        ]
        (DATOS / "p04_integradora_log.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"integradora (inventario detenido): HTTP {status} cid={cid}")
    finally:
        if loans_p is not None:
            detener(loans_p, loans_f)


if __name__ == "__main__":
    main()
