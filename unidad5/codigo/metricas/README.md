# P05 · Métricas, incidente, retrospectiva y defensa en vivo

Herramienta `medir.py` (solo biblioteca estándar) para recolectar **20
solicitudes secuenciales por fase** (`antes`, `durante`, `despues`) contra
`GET /prestamos/1/validar`, generando:

- `medir_<fase>.csv` con columnas `utc,n,http,ms,ok`
- `medir_<fase>.json` con `exito_pct`, `fallo_pct`, `promedio_ms`, `p95_ms`,
  `solicitudes_s`, `codigos_http`, `exitos`, `fallos`

Criterio de éxito funcional: HTTP 200 y `puede_prestarse: true`. El percentil
95 usa rango más cercano (`ceil(0.95*n)`).

## Uso

```bash
python3 medir.py --base-url http://127.0.0.1:8000 --fase antes --n 20 --salida resultados
```

## Documentos

- `bitacora_incidente.md` — ciclo Detectar → Diagnosticar → Recuperar → Cerrar.
- `retrospectiva.md` — Mantener / Mejorar / Accionar / Verificar.
- `guion_defensa.md` — guion de 25 minutos (7 diapositivas).

Los resultados reales obtenidos están en `unidad5/datos/p05_*`.
