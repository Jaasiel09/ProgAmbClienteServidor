#!/usr/bin/env python3
"""Ejecuta los 11 casos P01-P11 de la Práctica 02 contra uvicorn real usando curl.

Guarda las respuestas reales en unidad4/datos/ (token de P02 truncado en la
evidencia, según la guía de ocultar tokens completos).
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import jwt

HERE = Path(__file__).resolve().parent
DATOS = HERE.parent.parent / "datos"
DATOS.mkdir(parents=True, exist_ok=True)

SECRETO = "clave-de-evidencia-con-mas-de-32-caracteres-2026"
PUERTO = 8050
BASE = f"http://127.0.0.1:{PUERTO}"
env = os.environ.copy()
env["JWT_SECRET"] = SECRETO
env["PYTHONPATH"] = str(HERE.parents[2] / ".pylibs")


def curl(method, path, body=None, token=None):
    cmd = ["curl", "-s", "-i", "-X", method, BASE + path]
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    raw = res.stdout.replace("\r\n", "\n")
    head, _, resp_body = raw.partition("\n\n")
    status_line = head.splitlines()[0] if head else ""
    try:
        status = int(status_line.split()[1])
    except Exception:
        status = 0
    return status, head, resp_body


def extraer_token(usuario, password):
    status, _, body = curl("POST", "/login", {"usuario": usuario, "password": password})
    if status != 200:
        raise RuntimeError(f"login {usuario} fallo: {status} {body}")
    return json.loads(body)["access_token"]


def main():
    log_path = DATOS / "p02_uvicorn.log"
    with open(log_path, "w", encoding="utf-8") as logf:
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(PUERTO)],
            cwd=str(HERE),
            env=env,
            stdout=logf,
            stderr=subprocess.STDOUT,
        )
        try:
            # espera activa con techo de 20 s
            listo = False
            for _ in range(40):
                try:
                    if httpx.get(BASE + "/openapi.json", timeout=1.0).status_code == 200:
                        listo = True
                        break
                except Exception:
                    pass
                time.sleep(0.5)
            if not listo:
                raise RuntimeError("uvicorn no arranco en 20 s")

            tok_ana = extraer_token("ana", "u1")
            tok_admin = extraer_token("admin", "u3")

            ahora = datetime.now(timezone.utc)
            tok_expirado = jwt.encode(
                {
                    "sub": "ana",
                    "rol": "alumno",
                    "iss": "prestamos-seguros",
                    "aud": "prestamos-api",
                    "iat": ahora - timedelta(seconds=300),
                    "exp": ahora - timedelta(seconds=60),
                },
                SECRETO,
                algorithm="HS256",
            )
            tok_firma_mala = jwt.encode(
                {
                    "sub": "ana",
                    "rol": "alumno",
                    "iss": "prestamos-seguros",
                    "aud": "prestamos-api",
                    "iat": ahora,
                    "exp": ahora + timedelta(seconds=60),
                },
                "otra-firma-secreta-distinta-con-32-caracteres-xyz",
                algorithm="HS256",
            )

            casos = [
                ("P01", "POST /login con contraseña incorrecta -> 401",
                 "POST", "/login", {"usuario": "ana", "password": "incorrecta"}, None),
                ("P02", "POST /login ana/u1 -> 200 con token JWT", "POST", "/login",
                 {"usuario": "ana", "password": "u1"}, None),
                ("P03", "GET /me sin token -> 401", "GET", "/me", None, None),
                ("P04", "GET /me con token de Ana -> 200", "GET", "/me", None, tok_ana),
                ("P05", "GET /prestamos/101 (propio) con Ana -> 200", "GET", "/prestamos/101", None, tok_ana),
                ("P06", "GET /prestamos/102 (ajeno) con Ana -> 403", "GET", "/prestamos/102", None, tok_ana),
                ("P07", "GET /prestamos/999 (inexistente) con Ana -> 404", "GET", "/prestamos/999", None, tok_ana),
                ("P08", "GET /admin/prestamos con Ana (alumno) -> 403", "GET", "/admin/prestamos", None, tok_ana),
                ("P09", "GET /admin/prestamos con admin -> 200", "GET", "/admin/prestamos", None, tok_admin),
                ("P10", "GET /prestamos/101 con token expirado -> 401", "GET", "/prestamos/101", None, tok_expirado),
                ("P11", "GET /prestamos/101 con firma inválida -> 401", "GET", "/prestamos/101", None, tok_firma_mala),
            ]

            txt = ["Práctica 02 · Casos P01–P11 contra uvicorn real (curl)", ""]
            resumen = []
            for cod, desc, method, path, body, tok in casos:
                status, head, resp_body = curl(method, path, body, tok)
                resp_show = resp_body
                body_json = None
                try:
                    body_json = json.loads(resp_body)
                except Exception:
                    pass
                if cod == "P02" and isinstance(body_json, dict) and "access_token" in body_json:
                    # Guía: ocultar tokens completos en las evidencias
                    body_json["access_token"] = body_json["access_token"][:16] + "...(truncado en evidencia)"
                    resp_show = json.dumps(body_json, ensure_ascii=False)
                txt.append(f"== {cod} · {desc} ==")
                txt.append(head)
                txt.append("")
                txt.append(resp_show)
                txt.append("")
                resumen.append({"caso": cod, "descripcion": desc, "status": status,
                                "body": resp_show})
                print(f"{cod}: HTTP {status}")

            (DATOS / "p02_casos_swagger.txt").write_text("\n".join(txt), encoding="utf-8")
            (DATOS / "p02_casos_swagger.json").write_text(
                json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            # Swagger real por curl
            openapi = httpx.get(BASE + "/openapi.json", timeout=5.0)
            (DATOS / "p02_swagger_openapi.json").write_text(openapi.text, encoding="utf-8")
            docs = subprocess.run(
                ["curl", "-s", "-i", BASE + "/docs"], capture_output=True, text=True, timeout=10
            ).stdout.replace("\r\n", "\n")
            (DATOS / "p02_swagger_docs.txt").write_text(docs, encoding="utf-8")
            print("Swagger /openapi.json HTTP", openapi.status_code, "| /docs bytes", len(docs))
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


if __name__ == "__main__":
    main()
