#!/usr/bin/env python3
"""Decide si hay que convocar al comité de decisión para un análisis (criterios medibles, sin juicio).

    py -3 tools/check_umbral_comite.py doc/analisis/<analisis>.md
    py -3 tools/check_umbral_comite.py doc/analisis/<analisis>.md --forzar     # el usuario lo pide: siempre convoca

Convoca si se cumple al menos un criterio: integraciones o contratos con sistemas externos; datos personales; más de N
requisitos funcionales (8 por defecto; «comite.umbral_requisitos» en .agentes/politica.json); nivel de seguridad L2 o
L3; o una decisión de arquitectura abierta en «Preguntas abiertas». Si no se cumple ninguno, dice «no convoco» y por qué:
el Orquestador se lo comunica al usuario, que puede forzarlo. Imprime «Convocar: sí|no» y los motivos; sale con 0.
Reglas: .github/instructions/comite-decision.instructions.md. Solo biblioteca estándar.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
INTEGRACION = re.compile(r"(?i)integraci[oó]n con|sistema externo|servicio externo|api externa|webhook|web service|conector|contrato (de datos|de interfaz)")
PERSONALES = re.compile(r"(?i)datos personales|rgpd|\bdni\b|\bnif\b|nombre y apellidos|correo electr[oó]nico|\bemail\b|tel[eé]fono|direcci[oó]n postal|fecha de nacimiento")
ARQUITECTURA = re.compile(r"(?i)arquitectur|tecnolog[ií]a|framework|motor de|elegir entre|alternativa|monol[ií]t|microserv")


def seccion(texto: str, nombre: str) -> str:
    m = re.search(rf"(?ims)^##\s+{nombre}\s*$(.*?)(?=^##\s|\Z)", texto)
    return m.group(1) if m else ""


def umbral_requisitos() -> int:
    try:
        pol = json.loads((RAIZ / ".agentes" / "politica.json").read_text(encoding="utf-8"))
        return int(pol.get("comite", {}).get("umbral_requisitos", 8))
    except (OSError, ValueError):
        return 8


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--forzar"]
    forzar = "--forzar" in sys.argv
    if len(args) != 1:
        print(__doc__)
        return 2
    ruta = Path(args[0])
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    texto = ruta.read_text(encoding="utf-8-sig")
    motivos: list[str] = []
    if forzar:
        motivos.append("lo pide el usuario")
    seg = seccion(texto, "Seguridad")
    fila_int = next((l for l in seg.splitlines() if re.search(r"(?i)\|\s*integraciones\s*\|", l)), "")
    if (fila_int and not re.search(r"(?i)no aplica", fila_int)) or INTEGRACION.search(texto.replace(seg, "")):
        motivos.append("hay integraciones o contratos con sistemas externos")
    cuerpo = texto.replace(seg, "")
    if PERSONALES.search(seccion(texto, "Entradas y datos") + seccion(texto, "Requisitos funcionales") + seccion(texto, "Reglas de negocio")):
        motivos.append("maneja datos personales")
    n = len(set(re.findall(r"(?m)^\|\s*(RF-\d+)\s*\|", texto)))
    limite = umbral_requisitos()
    if n > limite:
        motivos.append(f"tiene {n} requisitos funcionales (más de {limite})")
    m = re.search(r"(?im)^\s*[-*]?\s*\**nivel de seguridad\**\s*:\s*\**\s*(L[123])", texto)
    if m and m.group(1).upper() in ("L2", "L3"):
        motivos.append(f"nivel de seguridad {m.group(1).upper()}")
    pa = seccion(texto, "Preguntas abiertas")
    if ARQUITECTURA.search(pa) and re.search(r"(?m)^\s*(?:[-*]|\d+[.)]|\|)\s*\S", pa):
        motivos.append("hay una decisión de arquitectura abierta en «Preguntas abiertas»")
    if motivos:
        print("Convocar: sí")
        for x in motivos:
            print(f"  - {x}")
    else:
        print("Convocar: no")
        print(f"  - no hay integraciones externas, datos personales, más de {limite} requisitos funcionales "
              f"({n} aquí), nivel L2 o L3 ni decisión de arquitectura abierta; el usuario puede forzarlo con --forzar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
