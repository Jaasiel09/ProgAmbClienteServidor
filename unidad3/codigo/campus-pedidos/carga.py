"""Actividad 3.3 - Prueba de carga: 15 solicitudes rapidas (P5).

Observa cuantas responden 202 (aceptadas) y cuantas 503 (cola llena).
Uso: python3 carga.py [--base http://127.0.0.1:8043]
"""
import argparse
import csv
import json
import time

import httpx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8043")
    ap.add_argument("--total", type=int, default=15)
    ap.add_argument("--csv", default="resultados_carga.csv")
    ap.add_argument("--json", default="resultados_carga.json")
    args = ap.parse_args()

    filas = []
    t0 = time.perf_counter()
    with httpx.Client(timeout=5) as cliente:
        for i in range(1, args.total + 1):
            inicio = time.perf_counter()
            r = cliente.post(f"{args.base}/pedidos", json={"producto": f"carga-{i}"})
            fila = {
                "n": i,
                "status": r.status_code,
                "latencia_ms": round((time.perf_counter() - inicio) * 1000, 2),
                "cuerpo": r.text.strip().replace("\n", " "),
            }
            filas.append(fila)
            print(json.dumps(fila, ensure_ascii=False))
    duracion_ms = round((time.perf_counter() - t0) * 1000, 1)

    with open(args.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["n", "status", "latencia_ms", "cuerpo"])
        w.writeheader()
        w.writerows(filas)
    conteo = {}
    for f in filas:
        conteo[str(f["status"])] = conteo.get(str(f["status"]), 0) + 1
    resumen = {
        "total": args.total,
        "conteo_status": conteo,
        "aceptados_202": conteo.get("202", 0),
        "rechazados_503": conteo.get("503", 0),
        "duracion_total_ms": duracion_ms,
    }
    print(json.dumps(resumen, ensure_ascii=False))
    with open(args.json, "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
