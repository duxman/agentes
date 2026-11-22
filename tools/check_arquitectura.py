#!/usr/bin/env python3
"""Valida un documento de arquitectura (doc/arquitectura/*.md).

    python tools/check_arquitectura.py doc/arquitectura/<…>.md

Comprueba: secciones, atributos de calidad priorizados y con origen, al menos dos alternativas con una
sola elegida, decisiones justificadas por atributos existentes y con su reversibilidad, componentes sin
dependencias circulares, trazabilidad de requisitos a componentes y riesgos con mitigación.

Formato y reglas: .github/instructions/arquitectura.instructions.md
Sale con 1 si hay errores. Los avisos no hacen fallar.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

SECCIONES = ["contexto y alcance", "atributos de calidad", "restricciones", "plataformas y versiones", "alternativas", "decisiones",
             "componentes", "interfaces y contratos", "datos", "errores, concurrencia y seguridad", "trazabilidad",
             "impacto en lo existente", "riesgos", "lo que no se decide aquí", "preguntas abiertas", "cambios"]
ESTADOS = {"borrador", "cuestionado", "aprobado", "vigente", "sustituido"}
REVERSIBILIDAD = {"fácil", "costosa", "irreversible"}
VACIO = {"", "—", "-", "–"}


def leer_texto(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        print(f"{ruta} no es texto UTF-8 (byte no válido en la posición {e.start}). Guárdalo en UTF-8.", file=sys.stderr)
        raise SystemExit(2)
    except OSError as e:
        print(f"No se puede leer {ruta}: {e.strerror or e}", file=sys.stderr)
        raise SystemExit(2)


def secciones(texto: str) -> dict[str, list[str]]:
    out, actual = {"_cabecera": []}, "_cabecera"
    for linea in texto.splitlines():
        if linea.startswith("## "):
            actual = linea[3:].strip().lower()
            out[actual] = []
        else:
            out[actual].append(linea)
    return out


def tabla(lineas: list[str]) -> list[dict[str, str]]:
    filas = [l.strip() for l in lineas if l.strip().startswith("|")]
    if len(filas) < 2:
        return []
    celdas = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    cab = celdas(filas[0])
    out = []
    for f in filas[1:]:
        c = celdas(f)
        if all(re.fullmatch(r":?-{2,}:?", x) for x in c if x):
            continue
        out.append(dict(zip(cab, c + [""] * (len(cab) - len(c)))))
    return out


def ids(celda: str) -> list[str]:
    return [x.strip() for x in re.split(r"[,;]", celda or "") if x.strip() and x.strip() not in VACIO]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    ruta = Path(sys.argv[1])
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    sec = secciones(leer_texto(ruta))
    errores, avisos = [], []
    for s in SECCIONES:
        if s not in sec:
            errores.append(f"Falta la sección «## {s[0].upper() + s[1:]}»")
        elif s not in {"preguntas abiertas", "cambios"} and not "".join(sec[s]).strip():
            errores.append(f"«{s}» está vacía (si no aplica, dilo)")
    m = re.search(r"\*\*Estado:\*\*\s*(.+)", "\n".join(sec["_cabecera"]))
    if not m or m.group(1).strip().lower() not in ESTADOS:
        errores.append("La cabecera no indica un «Estado» válido (" + ", ".join(sorted(ESTADOS)) + ")")

    for fila in tabla(sec.get("plataformas y versiones", [])):
        nombre = fila.get("Plataforma", "")
        if nombre.startswith("<"):
            continue
        for campo in ("Versión", "Tipo de soporte", "Fuente y fecha"):
            if fila.get(campo, "").strip() in VACIO:
                errores.append(f"Plataformas y versiones: «{nombre}» no tiene «{campo}»")
    atributos = tabla(sec.get("atributos de calidad", []))
    ac = {a.get("ID", "") for a in atributos}
    prioridades = [a.get("Prioridad", "").strip() for a in atributos]
    if not atributos:
        errores.append("No hay atributos de calidad")
    if len(set(prioridades)) != len(prioridades):
        errores.append("Dos atributos tienen la misma prioridad: hay que ordenarlos")
    for a in atributos:
        if not re.fullmatch(r"\d+", a.get("Prioridad", "").strip()):
            errores.append(f"{a.get('ID')}: prioridad no numérica")
        if a.get("Origen", "").strip() in VACIO:
            errores.append(f"{a.get('ID')}: atributo sin origen (no se inventan requisitos de calidad)")
        if a.get("Qué significa aquí", "").strip() in VACIO:
            errores.append(f"{a.get('ID')}: falta qué significa aquí, de forma comprobable")

    alternativas = tabla(sec.get("alternativas", []))
    if len(alternativas) < 2:
        errores.append("Hacen falta al menos dos alternativas reales")
    elegidas = [a for a in alternativas if a.get("Veredicto", "").strip().lower().startswith("elegida")]
    if len(elegidas) != 1:
        errores.append(f"Debe haber exactamente una alternativa elegida (hay {len(elegidas)})")
    for a in alternativas:
        v = a.get("Veredicto", "").strip().lower()
        if v.startswith("descartada") and len(v.split(":", 1)[-1].strip()) < 5:
            errores.append(f"{a.get('ID')}: descartada sin motivo")
    if alternativas and not any(re.search(r"simple|mínim|mantener lo que hay|sin cambios", a.get("Alternativa", ""), re.I)
                                for a in alternativas):
        avisos.append("Ninguna alternativa se presenta como la más simple o como «mantener lo que hay»")

    for d in tabla(sec.get("decisiones", [])):
        did = d.get("ID", "?")
        just = ids(d.get("Justifican", ""))
        if not just:
            errores.append(f"{did}: ninguna justificación por atributos de calidad")
        for j in just:
            if j not in ac:
                errores.append(f"{did}: justifica con {j}, que no está en los atributos")
        if d.get("Alternativa descartada", "").strip() in VACIO:
            errores.append(f"{did}: sin alternativa descartada")
        if d.get("Reversibilidad", "").strip().lower() not in REVERSIBILIDAD:
            errores.append(f"{did}: reversibilidad no válida ({', '.join(sorted(REVERSIBILIDAD))})")
        if d.get("Reversibilidad", "").strip().lower() == "irreversible":
            avisos.append(f"{did}: es irreversible; el Cuestionador debe exigir más evidencia")

    componentes = {c.get("ID", ""): c for c in tabla(sec.get("componentes", [])) if c.get("ID")}
    if not componentes:
        errores.append("No hay componentes")
    grafo = {}
    for cid, c in componentes.items():
        deps = ids(c.get("Depende de", ""))
        for d in deps:
            if d not in componentes:
                errores.append(f"{cid}: depende de {d}, que no existe")
        grafo[cid] = [d for d in deps if d in componentes]
        if c.get("Responsabilidad", "").strip() in VACIO:
            errores.append(f"{cid}: sin responsabilidad")
    estado: dict[str, int] = {}

    def visita(n: str, camino: list[str]) -> None:
        estado[n] = 1
        for d in grafo.get(n, []):
            if estado.get(d) == 1:
                errores.append("Dependencia circular: " + " → ".join(camino + [d]))
            elif not estado.get(d):
                visita(d, camino + [d])
        estado[n] = 2
    for n in grafo:
        if not estado.get(n):
            visita(n, [n])

    usados = set()
    traza = tabla(sec.get("trazabilidad", []))
    if not traza:
        errores.append("La trazabilidad está vacía")
    for t in traza:
        cs = ids(t.get("Componentes", ""))
        if not cs:
            errores.append(f"{t.get('Requisito', '?')}: no se lleva a ningún componente")
        for c in cs:
            if c not in componentes:
                errores.append(f"{t.get('Requisito', '?')}: cita {c}, que no existe")
            usados.add(c)
    for cid, c in componentes.items():
        if cid not in usados and "habilitador" not in c.get("Responsabilidad", "").lower():
            errores.append(f"{cid}: ningún requisito lo necesita (márcalo «habilitador» si lo es)")

    for r in tabla(sec.get("riesgos", [])):
        if r.get("Mitigación", "").strip() in VACIO:
            errores.append(f"{r.get('ID', '?')}: riesgo sin mitigación")

    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{len(atributos)} atributos · {len(alternativas)} alternativas · {len(componentes)} componentes · "
          f"{len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
