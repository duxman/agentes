#!/usr/bin/env python3
"""Valida doc/MEMORIA.md (formato en .claude/formatos/memoria.md). Solo lectura.

    python tools/check_memoria.py doc/MEMORIA.md

Comprueba las secciones, que cada entrada del registro tenga fecha, modo, «Hecho» y «Siguiente», que vayan de la
más nueva a la más vieja, que no lleven rutas del ordenador de quien las escribió y que no crezcan sin medida.
Sale con 1 si hay errores.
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

SECCIONES = ("Dónde estamos", "Pendiente de confirmar", "Cómo retomar", "Registro")
CABECERA = re.compile(r"^### (\d{4}-\d{2}-\d{2} \d{2}:\d{2} [+-]\d{2}:\d{2}) · (orquestador|express|poc|directo) · (.+)$")
LOCAL = re.compile(r"[A-Za-z]:[\\/]|\\Users\\|/Users/|/home/[\w.-]+|/mnt/", re.I)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    ruta = Path(sys.argv[1])
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    texto = ruta.read_text(encoding="utf-8-sig")
    errores, avisos = [], []
    titulos = re.findall(r"^##\s+(.+?)\s*$", texto, re.M)
    for s in SECCIONES:
        if s not in titulos:
            errores.append(f"Falta la sección «## {s}»")
    if [t for t in titulos if t in SECCIONES] != [s for s in SECCIONES if s in titulos]:
        errores.append("Las secciones no están en el orden: " + ", ".join(SECCIONES))
    registro = re.search(r"^##\s+Registro\s*$(.*)", texto, re.M | re.S)
    entradas = re.split(r"^(?=### )", registro.group(1), flags=re.M) if registro else []
    fechas = []
    for bloque in (b for b in entradas if b.strip()):
        primera = bloque.strip().splitlines()[0]
        m = CABECERA.match(primera)
        if not m:
            errores.append(f"Entrada sin el formato «### AAAA-MM-DD HH:MM ±HH:MM · modo · agentes»: {primera[:60]}")
            continue
        fechas.append(m.group(1))
        for campo in ("Hecho", "Siguiente"):
            if not re.search(rf"^- \*\*{campo}:\*\*\s*\S", bloque, re.M):
                errores.append(f"{m.group(1)}: falta «{campo}»")
        if len(bloque) > 1200:
            avisos.append(f"{m.group(1)}: entrada muy larga; el detalle va en doc/")
    if not fechas:
        errores.append("El registro no tiene ninguna entrada")
    if fechas != sorted(fechas, reverse=True):
        errores.append("El registro debe ir de la entrada más nueva a la más vieja")
    for n, linea in enumerate(texto.splitlines(), 1):
        if LOCAL.search(linea):
            errores.append(f"Línea {n}: lleva una ruta de un ordenador concreto; usa rutas relativas al proyecto")
    if len(entradas) > 60 or len(texto.splitlines()) > 400:
        avisos.append("La memoria es larga: resume las entradas viejas en «Dónde estamos» y deja las últimas")
    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{len(fechas)} entradas · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
