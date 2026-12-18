#!/usr/bin/env python3
"""Medición de 20 solicitudes secuenciales por fase (solo biblioteca estándar).

Fases: antes | durante | despues (etiqueta libre).
Genera:
  <salida>/medir_<fase>.csv   con cabecera  utc,n,http,ms,ok
  <salida>/medir_<fase>.json  con exito_pct, fallo_pct, promedio_ms, p95_ms,
                              solicitudes_s, codigos_http, exitos, fallos

Criterio de éxito funcional (`ok`): HTTP 200 y cuerpo JSON con
`puede_prestarse: true` para GET /prestamos/1/validar. Un 503 cuenta como fallo.

Uso:
  python3 medir.py --base-url http://127.0.0.1:8000 --fase antes \
      --n 20 --salida ./resultados
"""
import argparse
import csv
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

ENDPOINT = "/prestamos/1/validar"


def medir_una(url, timeout=5.0):
    inicio = time.perf_counter()
    http = 0
    ok = False
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            http = resp.status
            cuerpo = resp.read().decode("utf-8", errors="replace")
        datos = json.loads(cuerpo)
        ok = (http == 200 and datos.get("puede_prestarse") is True)
    except urllib.error.HTTPError as exc:
        http = exc.code
        ok = False
    except Exception:
        http = 0
        ok = False
    ms = round((time.perf_counter() - inicio) * 1000, 2)
    return http, ms, ok


def percentil(valores, p):
    """Percentil por rango más cercano (nearest-rank)."""
    if not valores:
        return 0.0
    orden = sorted(valores)
    k = max(1, math.ceil((p / 100.0) * len(orden)))
    return round(orden[k - 1], 2)


def main():
    parser = argparse.ArgumentParser(description="Medir 20 solicitudes secuenciales")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--fase", default="antes")
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--salida", default="resultados")
    args = parser.parse_args()

    os.makedirs(args.salida, exist_ok=True)
    url = args.base_url.rstrip("/") + ENDPOINT
    filas = []
    inicio_total = time.perf_counter()
    inicio_utc = datetime.now(timezone.utc).isoformat()

    for n in range(1, args.n + 1):
        http, ms, ok = medir_una(url)
        utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        filas.append({"utc": utc, "n": n, "http": http, "ms": ms, "ok": "true" if ok else "false"})
    duracion = time.perf_counter() - inicio_total
    fin_utc = datetime.now(timezone.utc).isoformat()

    csv_path = os.path.join(args.salida, f"medir_{args.fase}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["utc", "n", "http", "ms", "ok"])
        w.writeheader()
        w.writerows(filas)

    exitos = sum(1 for x in filas if x["ok"] == "true")
    fallos = len(filas) - exitos
    values = [x["ms"] for x in filas]
    codigos = {}
    for x in filas:
        codigos[str(x["http"])] = codigos.get(str(x["http"]), 0) + 1
    resumen = {
        "fase": args.fase,
        "base_url": args.base_url,
        "endpoint": ENDPOINT,
        "n": len(filas),
        "exitos": exitos,
        "fallos": fallos,
        "exito_pct": round(exitos * 100.0 / len(filas), 2) if filas else 0.0,
        "fallo_pct": round(fallos * 100.0 / len(filas), 2) if filas else 0.0,
        "promedio_ms": round(sum(values) / len(values), 2) if values else 0.0,
        "p95_ms": percentil(values, 95),
        "solicitudes_s": round(len(filas) / duracion, 2) if duracion > 0 else 0.0,
        "codigos_http": codigos,
        "duracion_s": round(duracion, 3),
        "inicio_utc": inicio_utc,
        "fin_utc": fin_utc,
    }
    json_path = os.path.join(args.salida, f"medir_{args.fase}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=2, ensure_ascii=False)

    print(f"FASE {args.fase}: {exitos}/{len(filas)} ok "
          f"({resumen['exito_pct']}% exito, {resumen['fallo_pct']}% fallo) | "
          f"promedio={resumen['promedio_ms']} ms p95={resumen['p95_ms']} ms | "
          f"{resumen['solicitudes_s']} sol/s | http={codigos}")
    print(f"CSV: {csv_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
