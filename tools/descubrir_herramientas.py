#!/usr/bin/env python3
"""Lista las herramientas que el arnés no reconoce y propone cómo clasificarlas.

Lee .agentes/registro/guardia.jsonl. Úsalo tras unas sesiones en modo «aprendizaje» (o tras bloqueos
en modo «estricto») con un harness nuevo, por ejemplo el Local de VS Code.

    python tools/descubrir_herramientas.py

No modifica nada: imprime el bloque «herramientas_extra» sugerido para que el usuario lo revise y lo
copie en .agentes/politica.json. Una propuesta es una suposición por el nombre: revísala siempre.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
REGISTRO = RAIZ / ".agentes" / "registro" / "guardia.jsonl"
PISTAS = [
    ("ejecucion", r"terminal|shell|bash|powershell|command|run|exec|task"),
    ("escritura", r"edit|write|create|replace|insert|patch|delete|rename|move|notebook"),
    ("web", r"fetch|web|browser|http|url"),
    ("agente", r"agent|subagent|delegate"),
    ("lectura", r"read|find|search|list|get|grep|glob|view|usages|symbols|errors|changes|output"),
    ("neutra", r"todo|think|plan"),
]


def proponer(nombre: str) -> str:
    n = nombre.lower()
    if "handback" in n or "handoff" in n:
        return "neutra"  # devolver el resultado de un subagente no lee, escribe ni ejecuta
    base = re.sub(r"^(copilot_|vscode_|mcp__[^_]+__)", "", n)
    if re.match(r"(get|read|list|find|search|view|show)", base):  # el verbo inicial manda: getTerminalOutput lee
        return "lectura"
    if re.match(r"(install|uninstall|enable|disable|set|update|configure)", base):
        return "?"  # cambia el entorno: decide tú
    for clase, patron in PISTAS:
        if re.search(patron, n):
            return clase
    return "?"


CLASES_EXTRA = {"lectura", "escritura", "ejecucion", "web", "agente", "neutra", "campos_agente"}


def avisar_claves() -> None:
    """Una herramienta puesta como clave suelta de «herramientas_extra» no hace nada: debe ir en la lista de su clase."""
    try:
        extra = json.loads((RAIZ / ".agentes" / "politica.json").read_text(encoding="utf-8")).get("herramientas_extra", {})
    except (OSError, ValueError):
        return
    sobran = [k for k in extra if k not in CLASES_EXTRA and not k.startswith("_")]
    if sobran:
        print("ATENCIÓN: en «herramientas_extra» de .agentes/politica.json hay claves que no son una clase y no tienen "
              "efecto: " + ", ".join(sobran) + ".\n  Pon cada herramienta dentro de la lista de su clase, por ejemplo "
              "\"neutra\": [\"" + sobran[0] + "\"].\n")


def main() -> int:
    if not REGISTRO.is_file():
        print(f"No hay registro en {REGISTRO.relative_to(RAIZ)}: aún no se ha ejecutado ningún hook.")
        return 0
    vistos: Counter = Counter()
    campos: dict[str, str] = {}
    for linea in REGISTRO.read_text(encoding="utf-8").splitlines():
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        motivo = d.get("motivo", "")
        if "no reconocida" in motivo or "no clasificada" in motivo:
            nombre = d.get("herramienta") or d.get("objetivo") or "?"
            vistos[nombre] += 1
            m = re.search(r"campos: ([^)]*)\)", motivo)
            if m:
                campos[nombre] = m.group(1)
    avisar_claves()
    if not vistos:
        print("Ninguna herramienta desconocida en el registro.")
        return 0
    propuesta: dict[str, list[str]] = {}
    print("Herramientas no reconocidas (veces · nombre · clase propuesta · campos vistos):\n")
    for nombre, n in vistos.most_common():
        clase = proponer(nombre)
        propuesta.setdefault(clase, []).append(nombre)
        print(f"  {n:4} · {nombre} · {clase} · {campos.get(nombre, '—')}")
    print("\nBloque sugerido para «herramientas_extra» (revísalo antes de copiarlo; «?» no se puede adivinar):\n")
    print(json.dumps({k: v for k, v in propuesta.items() if k != "?"}, ensure_ascii=False, indent=2))
    if "?" in propuesta:
        print("\nSin propuesta, decide tú su clase o déjalas bloqueadas: " + ", ".join(propuesta["?"]))
    print("\nAntes de clasificar una herramienta de escritura, comprueba que sus campos de ruta estén entre los que "
          "lee el arnés (file_path, filePath, path, paths, files…); si no, se bloqueará igualmente.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
