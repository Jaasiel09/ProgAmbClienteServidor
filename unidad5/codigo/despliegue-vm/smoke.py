#!/usr/bin/env python3
"""Prueba de humo de la solución Préstamos + Inventario (solo biblioteca estándar).

Modos:
  --mode normal    (por defecto) 5 comprobaciones (H01–H05):
      H01 GET /health                    -> 200 status ok
      H02 GET /info                      -> 200 con app_env
      H03 GET /prestamos/1/validar       -> 200 puede_prestarse=true
      H04 GET /prestamos/2/validar       -> 200 puede_prestarse=false
      H05 GET /prestamos/99/validar      -> 404
  --mode degraded  3 comprobaciones (D01–D03) con Inventario detenido:
      D01 GET /health                    -> 200 (Préstamos sigue vivo)
      D02 GET /info                      -> 200 con app_env
      D03 GET /prestamos/1/validar       -> 503 (dependencia caída)

Uso:
    python3 smoke.py --base-url http://127.0.0.1:8002 [--mode normal|degraded]
Código de salida: 0 si pasan todas; 1 si alguna falla.
"""
import argparse
import json
import sys
import urllib.error
import urllib.request


def peticion(url, timeout=5.0):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            cuerpo = resp.read().decode("utf-8", errors="replace")
            return resp.status, cuerpo
    except urllib.error.HTTPError as exc:
        cuerpo = exc.read().decode("utf-8", errors="replace")
        return exc.code, cuerpo
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return None, str(exc)


def como_json(texto):
    try:
        return json.loads(texto)
    except Exception:
        return None


def comprobar_normal(base):
    checks = []
    http, cuerpo = peticion(base + "/health")
    datos = como_json(cuerpo) or {}
    checks.append(("H01", "GET /health -> 200 status ok",
                   http == 200 and datos.get("status") == "ok", http, cuerpo))

    http, cuerpo = peticion(base + "/info")
    datos = como_json(cuerpo) or {}
    checks.append(("H02", "GET /info -> 200 con app_env",
                   http == 200 and "app_env" in datos, http, cuerpo))

    http, cuerpo = peticion(base + "/prestamos/1/validar")
    datos = como_json(cuerpo) or {}
    checks.append(("H03", "GET /prestamos/1/validar -> 200 puede_prestarse=true",
                   http == 200 and datos.get("puede_prestarse") is True, http, cuerpo))

    http, cuerpo = peticion(base + "/prestamos/2/validar")
    datos = como_json(cuerpo) or {}
    checks.append(("H04", "GET /prestamos/2/validar -> 200 puede_prestarse=false",
                   http == 200 and datos.get("puede_prestarse") is False, http, cuerpo))

    http, cuerpo = peticion(base + "/prestamos/99/validar")
    checks.append(("H05", "GET /prestamos/99/validar -> 404",
                   http == 404, http, cuerpo))
    return checks


def comprobar_degraded(base):
    checks = []
    http, cuerpo = peticion(base + "/health")
    datos = como_json(cuerpo) or {}
    checks.append(("D01", "GET /health -> 200 status ok (Préstamos vivo)",
                   http == 200 and datos.get("status") == "ok", http, cuerpo))

    http, cuerpo = peticion(base + "/info")
    datos = como_json(cuerpo) or {}
    checks.append(("D02", "GET /info -> 200 con app_env",
                   http == 200 and "app_env" in datos, http, cuerpo))

    http, cuerpo = peticion(base + "/prestamos/1/validar")
    checks.append(("D03", "GET /prestamos/1/validar -> 503 (Inventario detenido)",
                   http == 503, http, cuerpo))
    return checks


def main():
    parser = argparse.ArgumentParser(description="Prueba de humo Préstamos + Inventario")
    parser.add_argument("--base-url", default="http://127.0.0.1:8002")
    parser.add_argument("--mode", choices=["normal", "degraded"], default="normal")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    checks = comprobar_normal(base) if args.mode == "normal" else comprobar_degraded(base)

    aprobadas = 0
    for codigo, descripcion, ok, http, cuerpo in checks:
        estado = "PASS" if ok else "FAIL"
        print(f"[{estado}] {codigo} {descripcion} (http={http})")
        if not ok:
            print(f"       respuesta: {cuerpo[:200]}")
        aprobadas += 1 if ok else 0

    total = len(checks)
    print(f"MODO: {args.mode} | RESULTADO: {aprobadas}/{total} comprobaciones aprobadas")
    return 0 if aprobadas == total else 1


if __name__ == "__main__":
    sys.exit(main())
