#!/usr/bin/env python3
"""Valida las actas de cuestionamiento de un documento (memoria de decisiones, documento de tareas, acta suelta).

    py -3 tools/check_acta.py doc/decisiones-arquitectura.md

Cada bloque «### Acta de cuestionamiento · …» debe cumplir lo que pide el agente Cuestionador técnico:
  - cada objeción lleva una **solución propuesta**: un problema sin solución no es válido;
  - cada objeción ya resuelta (estado distinto de «abierta») dice qué se decidió sobre la solución;
  - «Intentos de refutación» escritos (al menos tres si no hay objeciones): un «se sostiene» hay que ganárselo;
  - «Descartadas por falta de solución», «Veredicto» y «Decide» presentes;
  - sin elogios de relleno.
Formato: .github/agents/cuestionador-tecnico.agent.md. Sale con 1 si hay errores. Solo biblioteca estándar.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

VACIO = {"", "—", "-", "–", "…", "ninguna", "ninguno", "n/a", "na", "sin solución", "no hay", "?"}
ELOGIO = re.compile(r"(?i)\b(buena decisión|decisión acertada|acertad[oa]s?|excelente|muy bien|perfecto|estupend[oa]|genial|brillante|impecable)\b")
CABECERA = re.compile(r"^#{2,4}\s*Acta de cuestionamiento", re.I)


def bloques(texto: str) -> list[tuple[int, list[str]]]:
    out, actual, inicio = [], None, 0
    for n, linea in enumerate(texto.splitlines(), 1):
        if CABECERA.match(linea):
            if actual is not None:
                out.append((inicio, actual))
            actual, inicio = [linea], n
        elif actual is not None and re.match(r"^#{1,3}\s+\S", linea) and not CABECERA.match(linea):
            out.append((inicio, actual))
            actual = None
        elif actual is not None:
            actual.append(linea)
    if actual is not None:
        out.append((inicio, actual))
    return out


def celdas(linea: str) -> list[str]:
    return [c.strip() for c in linea.strip().strip("|").split("|")]


def campo(lineas: list[str], nombre: str) -> str:
    """Texto de «Nombre: …» (puede seguir en las líneas siguientes hasta la próxima etiqueta o tabla)."""
    etiquetas = ("Decisión cuestionada", "Problema que resuelve", "Mejor argumento", "Porqués", "Alternativas", "Intentos de refutación",
                 "Descartadas por falta de solución", "Veredicto", "Sin verificar", "Verificación de cierre", "Decide")
    for i, l in enumerate(lineas):
        m = re.match(rf"^\s*\**{re.escape(nombre)}\**\s*:\s*(.*)$", l, re.I)
        if m:
            partes = [m.group(1)]
            for s in lineas[i + 1:]:
                if s.strip().startswith("|") or any(re.match(rf"^\s*\**{e}", s, re.I) for e in etiquetas) or not s.strip():
                    break
                partes.append(s.strip())
            return " ".join(p for p in partes if p).strip()
    return ""


def revisar(inicio: int, lineas: list[str]) -> tuple[list[str], list[str]]:
    errores, avisos = [], []
    donde = f"acta de la línea {inicio}"
    texto = "\n".join(lineas)
    filas = [l for l in lineas if l.strip().startswith("|")]
    objeciones = []
    col = {}
    if len(filas) >= 2:
        cab = celdas(filas[0])
        col = {c.lower(): i for i, c in enumerate(cab)}
        for f in filas[1:]:
            c = celdas(f)
            if all(re.fullmatch(r":?-{2,}:?", x) for x in c if x):
                continue
            if c and re.fullmatch(r"\d+", c[0]):
                objeciones.append(c)

    def val(c: list[str], nombre: str) -> str:
        i = next((v for k, v in col.items() if k.startswith(nombre)), None)
        return c[i] if i is not None and i < len(c) else ""

    if objeciones and not any(k.startswith("solución") for k in col):
        errores.append(f"{donde}: la tabla de objeciones no tiene la columna «Solución propuesta»")
    for c in objeciones:
        n = c[0]
        if not any(k.startswith("solución") for k in col):
            break
        if val(c, "solución").strip().lower() in VACIO:
            errores.append(f"{donde}, objeción {n}: sin solución propuesta. Un problema sin solución no es válido: "
                           "se arregla o pasa a «Descartadas por falta de solución»")
        estado = val(c, "estado").strip().lower()
        if estado and not estado.startswith("abierta") and val(c, "decisión").strip().lower() in VACIO:
            errores.append(f"{donde}, objeción {n}: está «{estado}» pero no dice qué se decidió sobre la solución (adoptada, rechazada o aplazada)")

    intentos = campo(lineas, "Intentos de refutación")
    n_int = len([s for s in re.split(r"[;\n]|·|\s\d\)\s", intentos) if len(s.strip()) > 8])
    if intentos.strip().lower() in VACIO:
        errores.append(f"{donde}: sin «Intentos de refutación»: un «se sostiene» hay que ganárselo")
    elif not objeciones and n_int < 3:
        errores.append(f"{donde}: sin objeciones hacen falta al menos tres intentos de refutación escritos (hay {n_int})")
    for etiqueta in ("Descartadas por falta de solución", "Veredicto", "Decide"):
        if not re.search(rf"^\s*\**{etiqueta}\**\s*:", texto, re.I | re.M):
            errores.append(f"{donde}: falta «{etiqueta}»")
    for m in ELOGIO.finditer(texto):
        errores.append(f"{donde}: elogio de relleno («{m.group(0)}»): el Cuestionador critica, no aplaude")
        break
    return errores, avisos


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    ruta = Path(sys.argv[1])
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    bs = bloques(ruta.read_text(encoding="utf-8-sig"))
    errores: list[str] = []
    for inicio, lineas in bs:
        e, _ = revisar(inicio, lineas)
        errores += e
    for e in errores:
        print("ERROR  " + e)
    print(f"{len(bs)} acta(s) · {len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
