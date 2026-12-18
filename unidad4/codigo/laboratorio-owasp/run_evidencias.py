#!/usr/bin/env python3
"""Genera la evidencia real Antes/Después de las 5 APIs OWASP (curl contra uvicorn)."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
DATOS = HERE.parent.parent / "datos"
DATOS.mkdir(parents=True, exist_ok=True)
env = os.environ.copy()
env["PYTHONPATH"] = str(HERE.parents[2] / ".pylibs")

CASOS = [
    ("API1", "GET /prestamos/102 con demo-ana", "/prestamos/102", {"X-Usuario": "demo-ana"}),
    ("API3", "GET /prestamos/101 con demo-ana", "/prestamos/101", {"X-Usuario": "demo-ana"}),
    ("API4", "GET /catalogo?limite=21", "/catalogo?limite=21", {}),
    ("API5", "GET /admin/prestamos con demo-ana", "/admin/prestamos", {"X-Usuario": "demo-ana"}),
    ("API8", "GET /estado", "/estado", {}),
]


def arrancar(corregida: bool, puerto: int, log_file: Path):
    codigo = (
        "import uvicorn; from laboratorio import crear_api; "
        f"uvicorn.run(crear_api({corregida}), host='127.0.0.1', port={puerto}, log_level='warning')"
    )
    logf = open(log_file, "w", encoding="utf-8")
    proc = subprocess.Popen([sys.executable, "-c", codigo], cwd=str(HERE), env=env,
                            stdout=logf, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{puerto}"
    for _ in range(40):
        try:
            if httpx.get(base + "/estado", timeout=1.0).status_code in (200,):
                return proc, base, logf
        except Exception:
            pass
        time.sleep(0.5)
    proc.terminate()
    raise RuntimeError(f"servidor {puerto} no arranco")


def curl(base: str, path: str, headers: dict):
    cmd = ["curl", "-s", "-i", base + path]
    for k, v in headers.items():
        cmd += ["-H", f"{k}: {v}"]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
    raw = out.replace("\r\n", "\n")
    head, _, body = raw.partition("\n\n")
    try:
        status = int(head.splitlines()[0].split()[1])
    except Exception:
        status = 0
    return status, head, body


def main():
    proc_a, base_a, loga = arrancar(False, 8051, DATOS / "p03a_uvicorn_antes.log")
    proc_d, base_d, logd = arrancar(True, 8052, DATOS / "p03a_uvicorn_despues.log")
    try:
        resultados = []
        txt = ["Práctica 03(A) · Evidencias Antes (vulnerable) / Después (corregido)", ""]
        for api, desc, path, headers in CASOS:
            sa, ha, ba = curl(base_a, path, headers)
            sd, hd, bd = curl(base_d, path, headers)
            try:
                ja = json.loads(ba)
            except Exception:
                ja = ba
            try:
                jd = json.loads(bd)
            except Exception:
                jd = bd
            resultados.append({
                "api": api, "descripcion": desc,
                "antes": {"status": sa, "body": ja},
                "despues": {"status": sd, "body": jd},
            })
            txt.append(f"== {api} · {desc} ==")
            txt.append(f"ANTES   (puerto 8051): HTTP {sa}")
            txt.append(json.dumps(ja, ensure_ascii=False, indent=2))
            txt.append(f"DESPUÉS (puerto 8052): HTTP {sd}")
            txt.append(json.dumps(jd, ensure_ascii=False, indent=2))
            txt.append("")
            print(f"{api}: antes={sa} despues={sd}")

        # Fronteras API4 en la versión corregida
        fronteras = []
        txt.append("== API4 · Fronteras (corregido, puerto 8052) ==")
        for lim in (20, 0):
            sf, hf, bf = curl(base_d, f"/catalogo?limite={lim}", {})
            try:
                jf = json.loads(bf)
            except Exception:
                jf = bf
            fronteras.append({"limite": lim, "status": sf, "body": jf})
            txt.append(f"limite={lim}: HTTP {sf} · {json.dumps(jf, ensure_ascii=False)}")
            print(f"frontera limite={lim}: {sf}")
        txt.append("")
        (DATOS / "p03a_fronteras.json").write_text(
            json.dumps(fronteras, ensure_ascii=False, indent=2), encoding="utf-8")
        (DATOS / "p03a_antes_despues.json").write_text(
            json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
        (DATOS / "p03a_antes_despues.txt").write_text("\n".join(txt), encoding="utf-8")
    finally:
        for p, f in ((proc_a, loga), (proc_d, logd)):
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=5)
            f.close()


if __name__ == "__main__":
    main()
