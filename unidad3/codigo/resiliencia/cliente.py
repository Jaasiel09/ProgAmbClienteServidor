import httpx, time, random, sys, uuid

BASE = "http://127.0.0.1:8040"  # Ajuste local: puerto libre (la guia original usa 8010).

def enviar(evento, modo):
    for intento in range(1, 5):
        datos = dict(evento)
        datos.update(fallo=modo == "fallo" and intento <= 2,
                     demora=3 if modo == "demora" and intento == 1 else 0,
                     perder_ack=modo == "ack" and intento == 1)
        inicio = time.perf_counter()
        try:
            r = httpx.post(BASE + "/eventos", json=datos, timeout=1.5)
            print(intento, r.status_code, r.text,
                  round((time.perf_counter()-inicio)*1000), "ms")
            if r.status_code not in (502, 503, 504):
                r.raise_for_status()
                return r.json()
        except httpx.TransportError as exc:
            print(intento, type(exc).__name__)
        if intento < 4:
            espera = 2**(intento-1) + random.uniform(0, .25)
            print("Espera:", round(espera, 2), "s")
            time.sleep(espera)
    print("Agotado: conservar ID para conciliacion", evento["id"])
    return None

if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv)>1 else "normal"
    evento = {"id": sys.argv[2] if len(sys.argv)>2 else str(uuid.uuid4()),
              "unidades": 5}
    print("Evento:", evento)
    enviar(evento, modo)
