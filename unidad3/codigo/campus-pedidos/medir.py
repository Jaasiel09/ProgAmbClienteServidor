"""Actividad 3.3 - Benchmark /sincrono vs /pedidos (3 rondas).

Mide la latencia HTTP que percibe el cliente y el tiempo total hasta que el
pedido asincrono queda completado (sondeo cada 0.2 s).
Uso: python3 medir.py [--base http://127.0.0.1:8043] [--rondas 3]
"""
import argparse
import csv
import json
import statistics
import time

import httpx


def medir_ronda(base, ronda, cliente):
    # 1) Referencia sincrona
    t0 = time.perf_counter()
    r = cliente.post(f"{base}/sincrono", json={"producto": f"sincrono-{ronda}"})
    sinc_http_ms = round((time.perf_counter() - t0) * 1000, 1)
    r.raise_for_status()

    # 2) Pedido asincrono
    t0 = time.perf_counter()
    r = cliente.post(f"{base}/pedidos", json={"producto": f"asincrono-{ronda}"})
    asin_http_ms = round((time.perf_counter() - t0) * 1000, 1)
    r.raise_for_status()
    pedido_id = r.json()["id"]
    estado = r.json()["estado"]

    # 3) Sondear hasta completado/fallido
    inicio_sondeo = time.perf_counter()
    consultas = 0
    total_ms = None
    while time.perf_counter() - inicio_sondeo < 15:
        time.sleep(0.2)
        consultas += 1
        q = cliente.get(f"{base}/pedidos/{pedido_id}")
        q.raise_for_status()
        datos = q.json()
        estado = datos["estado"]
        if estado in ("completado", "fallido"):
            total_ms = round((time.perf_counter() - t0) * 1000, 1)
            break
    return {
        "ronda": ronda,
        "sincrono_http_ms": sinc_http_ms,
        "asincrono_http_ms": asin_http_ms,
        "pedido_id": pedido_id,
        "estado_final": estado,
        "sondeos": consultas,
        "tiempo_total_ms": total_ms,
        "total_ms_servidor": datos.get("total_ms") if estado in ("completado", "fallido") else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8043")
    ap.add_argument("--rondas", type=int, default=3)
    ap.add_argument("--csv", default="resultados_medir.csv")
    args = ap.parse_args()

    with httpx.Client(timeout=10) as cliente:
        filas = [medir_ronda(args.base, i + 1, cliente) for i in range(args.rondas)]

    for f in filas:
        print(json.dumps(f, ensure_ascii=False))

    with open(args.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)

    sinc = [f["sincrono_http_ms"] for f in filas]
    asin = [f["asincrono_http_ms"] for f in filas]
    total = [f["tiempo_total_ms"] for f in filas if f["tiempo_total_ms"]]
    media_s = statistics.mean(sinc)
    media_a = statistics.mean(asin)
    resumen = {
        "rondas": len(filas),
        "sincrono_http_media_ms": round(media_s, 1),
        "asincrono_http_media_ms": round(media_a, 1),
        "reduccion_http_pct": round((1 - media_a / media_s) * 100, 1),
        "tiempo_total_media_ms": round(statistics.mean(total), 1) if total else None,
    }
    print(json.dumps(resumen, ensure_ascii=False))
    with open(args.csv.replace(".csv", "_resumen.json"), "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
