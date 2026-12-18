# Codigo Unidad 3

Proyectos provistos por el alumno (copiados tal cual salvo los ajustes de puerto indicados) y el proyecto Campus Pedidos de la actividad 3.3.

| Carpeta | Actividad | Puerto real usado | Ajuste respecto al original |
|---------|-----------|-------------------|-----------------------------|
| `unidad3_tiempo_real/` | 3.1 | 8042 | ninguno (`--port 8042` al lanzar uvicorn) |
| `campus-chat/` | 3.2 y 3.5 | 8041 | `ORIGIN = 'http://127.0.0.1:8041'` (original `8000`, ocupado por Portainer) |
| `campus-pedidos/` | 3.3 | 8043 | escrito segun la guia (`main.py`, `medir.py`, `carga.py`) |
| `resiliencia/` | 3.4 | 8040 | `BASE = "http://127.0.0.1:8040"` en `cliente.py` (original `8010`) |

Los entregables y capturas muestran los puertos de la guia (`8000` para Campus Chat); los datos crudos de `../datos/` registran el puerto real de cada ejecucion (ver `../datos/puertos.txt`).
