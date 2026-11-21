#!/usr/bin/env python3
"""Autoriza de una vez las órdenes de verificación de un documento de tareas aprobado.

Lo ejecuta el usuario, en su terminal, al aprobar el documento:

    py -3 tools/autorizar_tareas.py doc/tareas/2026-11-13-gastos.md            # muestra y pide confirmación
    py -3 tools/autorizar_tareas.py doc/tareas/2026-11-13-gastos.md --revocar  # al cerrar el documento

Lee las órdenes entre comillas invertidas de los campos «Verificación» y «Riesgo y autorización» de
cada ficha y las guarda en .agentes/autorizados.json («por_documento»). El arnés las deja pasar sin
preguntar mientras el documento siga autorizado. Las que el arnés prohíbe o marca «siempre preguntar»
se siguen bloqueando o preguntando igual.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
AUTORIZADOS = RAIZ / ".agentes" / "autorizados.json"
PARECE_ORDEN = re.compile(r"^(py|python3?|pytest|mvn|\./mvnw|mvnw|gradle|\./gradlew|pio|ruff|mypy|npm|node|dotnet)\b")


def ordenes(documento: Path) -> list[str]:
    encontradas = []
    for linea in documento.read_text(encoding="utf-8-sig").splitlines():
        if re.match(r"^- \*\*(Verificación|Riesgo y autorización):\*\*", linea):
            for o in re.findall(r"`([^`]+)`", linea):
                o = o.strip()
                if PARECE_ORDEN.match(o) and o not in encontradas:
                    encontradas.append(o)
    return encontradas


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("documento", type=Path)
    ap.add_argument("--revocar", action="store_true")
    ap.add_argument("--si", action="store_true", help="no pedir confirmación (solo para uso del usuario)")
    a = ap.parse_args()
    if not a.documento.is_file():
        ap.error(f"no existe {a.documento}")
    clave = a.documento.resolve().relative_to(RAIZ).as_posix() if a.documento.resolve().is_relative_to(RAIZ) else a.documento.as_posix()
    datos = json.loads(AUTORIZADOS.read_text(encoding="utf-8")) if AUTORIZADOS.is_file() else {"ordenes": []}
    datos.setdefault("por_documento", {})
    if a.revocar:
        quitadas = datos["por_documento"].pop(clave, [])
        AUTORIZADOS.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Revocadas {len(quitadas)} órdenes de {clave}.")
        return 0
    lista = ordenes(a.documento)
    if not lista:
        print("El documento no tiene órdenes reconocibles en «Verificación» ni en «Riesgo y autorización».")
        return 0
    print(f"Órdenes de {clave} que se ejecutarán sin preguntarte:")
    for o in lista:
        print("  · " + o)
    if not a.si:
        if not sys.stdin.isatty():
            print("Sin terminal interactiva: ejecútalo tú en tu consola (o con --si si lo has revisado).", file=sys.stderr)
            return 2
        if input("¿Las autorizas? [s/n] ").strip().lower() not in {"s", "si", "sí"}:
            print("No se ha autorizado nada.")
            return 1
    datos["por_documento"][clave] = lista
    AUTORIZADOS.parent.mkdir(parents=True, exist_ok=True)
    AUTORIZADOS.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Autorizadas {len(lista)} órdenes. Revócalas al cerrar el documento con --revocar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
