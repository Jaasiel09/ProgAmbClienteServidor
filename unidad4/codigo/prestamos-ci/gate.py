#!/usr/bin/env python3
"""Quality Gate de casos críticos (umbral obligatorio 9/9 = 100%).

Valida el inventario exacto de casos críticos en reports/critical.xml:
  - Rechaza casos con <failure>, <error> o <skipped>.
  - Rechaza casos críticos esperados que falten.
  - Rechaza casos críticos no acordados (inventario exacto).
  - Rechaza duplicados.

Uso:
    python gate.py                    # lee reports/critical.xml
    python gate.py ruta/al/critical.xml
Salida: exit 0 si GATE: PASS (0); exit 1 si GATE: FAIL (n).
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

EXPECTED_CRITICAL = [
    "test_login_invalid",
    "test_missing_token",
    "test_allowed",
    "test_object_denied",
    "test_role_denied",
    "test_admin",
    "test_expired",
    "test_invalid_signature",
    "test_luis_cannot_read_ana_101",
]


def main(argv: list[str]) -> int:
    ruta = Path(argv[1]) if len(argv) > 1 else Path("reports/critical.xml")
    if not ruta.exists():
        print(f"CRITICAL: 0/{len(EXPECTED_CRITICAL)} (0.0%)")
        print(f"ERROR: no existe {ruta}")
        print("GATE: FAIL (1)")
        return 1

    try:
        root = ET.parse(ruta).getroot()
    except ET.ParseError as exc:
        print(f"CRITICAL: 0/{len(EXPECTED_CRITICAL)} (0.0%)")
        print(f"ERROR: XML inválido: {exc}")
        print("GATE: FAIL (1)")
        return 1

    casos = root.findall(".//testcase")
    nombres = [c.attrib.get("name", "") for c in casos]
    issues: list[str] = []

    # Duplicados
    vistos: dict[str, int] = {}
    for n in nombres:
        vistos[n] = vistos.get(n, 0) + 1
    for n, veces in vistos.items():
        if veces > 1:
            issues.append(f"DUPLICADO: {n} aparece {veces} veces")

    # Resultado de cada testcase (considerando el primer caso de cada nombre)
    aprobados = 0
    por_nombre: dict[str, ET.Element] = {}
    for caso in casos:
        nombre = caso.attrib.get("name", "")
        por_nombre.setdefault(nombre, caso)

    for nombre in EXPECTED_CRITICAL:
        caso = por_nombre.get(nombre)
        if caso is None:
            issues.append(f"FALTA: {nombre}")
            continue
        if caso.find("failure") is not None:
            issues.append(f"FALLO: {nombre} (failure)")
            continue
        if caso.find("error") is not None:
            issues.append(f"ERROR: {nombre} (error)")
            continue
        if caso.find("skipped") is not None:
            issues.append(f"OMITIDO: {nombre} (skipped no cuenta como aprobado)")
            continue
        aprobados += 1

    for nombre in sorted(set(nombres)):
        if nombre not in EXPECTED_CRITICAL:
            issues.append(f"NO ACORDADO: {nombre}")

    total_esperado = len(EXPECTED_CRITICAL)
    pct = round((aprobados / total_esperado) * 100, 1) if total_esperado else 0.0
    print(f"CRITICAL: {aprobados}/{total_esperado} ({pct}%)")
    for issue in issues:
        print(f"  - {issue}")

    if issues:
        print(f"GATE: FAIL ({len(issues)})")
        return 1
    print("GATE: PASS (0)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
