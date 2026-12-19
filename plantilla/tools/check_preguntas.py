#!/usr/bin/env python3
"""Valida un documento de preguntas del modo express (doc/preguntas/<nombre>.md). Solo lectura.

    python tools/check_preguntas.py doc/preguntas/pedidos.md
    python tools/check_preguntas.py doc/preguntas/pedidos.md --resumen   # solo cuántas hay en cada estado

Comprueba el formato de `.claude/formatos/preguntas.md`: columnas, IDs PE-n sin repetir, una respuesta
propuesta en cada pregunta que se use, «Afecta a» escrito, estados válidos y la respuesta del usuario donde
toca. Sale con 1 si hay errores. Una propuesta sin confirmar no es un error: es un aviso.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

COLUMNAS = ["ID", "Pregunta", "De", "Respuesta propuesta", "Si es otra, cambia", "Afecta a", "Estado", "Respuesta del usuario"]
ESTADOS = {"propuesta", "pendiente", "confirmada", "cambiada"}
VACIO = {"", "—", "-", "–", "…"}


def filas(texto: str) -> tuple[list[str], list[dict[str, str]]]:
    """Cabecera y filas de la primera tabla de «## Preguntas»."""
    m = re.search(r"^##\s+Preguntas\s*$(.*?)(?=^##\s|\Z)", texto, re.M | re.S)
    if not m:
        return [], []
    lineas = [l.strip() for l in m.group(1).splitlines() if l.strip().startswith("|")]
    if len(lineas) < 2:
        return [], []
    celdas = lambda l: [c.strip() for c in l.strip("|").split("|")]  # noqa: E731
    cab = celdas(lineas[0])
    return cab, [dict(zip(cab, celdas(l))) for l in lineas[2:]]


def leer(ruta: Path) -> list[dict[str, str]]:
    """Las filas de un documento de preguntas (para otras herramientas). Vacío si no se puede leer."""
    try:
        return filas(ruta.read_text(encoding="utf-8-sig"))[1]
    except OSError:
        return []


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    ruta = Path(args[0])
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    texto = ruta.read_text(encoding="utf-8-sig")
    cab, rows = filas(texto)
    errores, avisos = [], []
    if not re.search(r"\*\*Modo:\*\*\s*express", texto, re.I):
        errores.append("La cabecera no dice «Modo: express»")
    if not re.search(r"\*\*Análisis:\*\*\s*\S+", texto):
        errores.append("La cabecera no dice a qué análisis pertenece («Análisis: doc/analisis/….md»)")
    if cab != COLUMNAS:
        errores.append("Las columnas de «## Preguntas» deben ser: " + " | ".join(COLUMNAS))
    vistos, cuenta = set(), {e: 0 for e in ESTADOS}
    for f in rows:
        pid = f.get("ID", "?")
        if not re.fullmatch(r"PE-\d+", pid):
            errores.append(f"ID no válido «{pid}» (se espera PE-n)")
        elif pid in vistos:
            errores.append(f"{pid}: ID repetido")
        vistos.add(pid)
        estado = f.get("Estado", "").strip().lower()
        if estado not in ESTADOS:
            errores.append(f"{pid}: estado «{estado or '—'}» no válido ({', '.join(sorted(ESTADOS))})")
            continue
        cuenta[estado] += 1
        if f.get("Pregunta", "") in VACIO:
            errores.append(f"{pid}: sin pregunta")
        if f.get("Afecta a", "") in VACIO:
            errores.append(f"{pid}: «Afecta a» vacío: sin eso no se sabe qué rehacer si la respuesta cambia")
        if estado != "pendiente" and f.get("Respuesta propuesta", "") in VACIO:
            errores.append(f"{pid}: sin respuesta propuesta (una duda sin propuesta es un bloqueo: estado «pendiente»)")
        if estado in {"confirmada", "cambiada"} and f.get("Respuesta del usuario", "") in VACIO:
            errores.append(f"{pid}: está «{estado}» pero «Respuesta del usuario» está vacía")
        if estado in {"propuesta", "pendiente"} and f.get("Respuesta del usuario", "") not in VACIO:
            errores.append(f"{pid}: tiene respuesta del usuario pero sigue «{estado}»: pásala a confirmada o cambiada")
    if not rows:
        errores.append("No hay ninguna pregunta en «## Preguntas»")
    if cuenta["propuesta"]:
        avisos.append(f"{cuenta['propuesta']} propuesta(s) en uso sin confirmar por el usuario")
    if cuenta["pendiente"]:
        avisos.append(f"{cuenta['pendiente']} pregunta(s) pendiente(s): lo que depende de ellas está bloqueado")
    if "--resumen" in sys.argv:
        print(" · ".join(f"{e}: {n}" for e, n in sorted(cuenta.items())))
        return 0
    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{len(rows)} preguntas · " + " · ".join(f"{e} {n}" for e, n in sorted(cuenta.items())) + f" · {len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
