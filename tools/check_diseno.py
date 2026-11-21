#!/usr/bin/env python3
"""Valida un documento de diseño de código existente (doc/diseno/*.md) y resume lo pendiente.

Formato y reglas: .github/instructions/diseno-legacy.instructions.md

    python tools/check_diseno.py doc/diseno/controlador.md
    python tools/check_diseno.py doc/diseno/controlador.md --resumen

Sale con 1 si hay errores. Los avisos no hacen fallar.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def leer_texto(ruta: Path) -> str:
    """Lee un documento en UTF-8 (con o sin BOM). Si no lo es, termina con un mensaje y código 2, sin traza."""
    try:
        return ruta.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        print(f"{ruta} no es texto UTF-8 (byte no válido en la posición {e.start}). "
              "Guárdalo en UTF-8 y vuelve a intentarlo.", file=sys.stderr)
        raise SystemExit(2)
    except OSError as e:
        print(f"No se puede leer {ruta}: {e.strerror or e}", file=sys.stderr)
        raise SystemExit(2)


SECCIONES = ["finalidad", "contexto y límites", "módulos", "funcionalidades", "flujos", "datos y estado",
             "contratos externos", "reglas implícitas", "decisiones deducidas", "zonas frágiles",
             "preguntas abiertas", "pruebas de caracterización", "cómo trabajar con este código",
             "sesiones", "cambios"]
CERTEZAS = {"leído", "observado", "deducido", "supuesto", "confirmado"}
COBERTURAS = {"sin leer", "leído", "entendido", "confirmado"}
ESTADOS_C = {"propuesta", "en tareas", "hecha", "descartada"}
ESTADOS_DOC = {"en curso", "pendiente de respuestas", "validado"}
PREFIJOS = {"módulos": "M", "funcionalidades": "F", "reglas implícitas": "R", "decisiones deducidas": "D",
            "zonas frágiles": "Z", "preguntas abiertas": "P", "pruebas de caracterización": "C"}
VACIO = {"", "—", "-", "–"}


def secciones(texto: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"_cabecera": []}
    actual = "_cabecera"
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


def limpio(v: str) -> str:
    return v.strip().strip("`").strip().lower()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("documento", type=Path)
    ap.add_argument("--resumen", action="store_true", help="cobertura y pendientes para continuar")
    args = ap.parse_args()
    if not args.documento.is_file():
        print(f"No existe {args.documento}", file=sys.stderr)
        return 2
    sec = secciones(leer_texto(args.documento))
    errores: list[str] = []
    avisos: list[str] = []

    for s in SECCIONES:
        if s not in sec:
            errores.append(f"Falta la sección «## {s[0].upper() + s[1:]}»")
    cab = "\n".join(sec["_cabecera"])
    for campo in ["Alcance analizado", "Commit analizado", "Estado", "Última sesión"]:
        m = re.search(rf"\*\*{campo}:\*\*\s*(.*)", cab)
        if not m or m.group(1).strip() in VACIO:
            errores.append(f"La cabecera no indica «{campo}»")
    m = re.search(r"\*\*Estado:\*\*\s*(.+)", cab)
    estado_doc = m.group(1).strip().lower() if m else ""
    if m and estado_doc not in ESTADOS_DOC:
        errores.append(f"Estado del documento no válido: «{m.group(1).strip()}»")

    vistos: set[str] = set()
    tablas = {}
    for nombre, pref in PREFIJOS.items():
        filas = tabla(sec.get(nombre, []))
        tablas[nombre] = filas
        for f in filas:
            i = f.get("ID", "")
            if not re.fullmatch(rf"{pref}-\d+", i):
                errores.append(f"«{nombre}»: ID no válido «{i}» (se espera {pref}-n)")
                continue
            if i in vistos:
                errores.append(f"{i}: ID repetido")
            vistos.add(i)
            if "Certeza" in f:
                c = limpio(f["Certeza"])
                if c not in CERTEZAS:
                    errores.append(f"{i}: certeza no válida «{f['Certeza']}»")
                elif c in {"leído", "observado", "deducido", "supuesto"} and "Evidencia" in f and f["Evidencia"] in VACIO:
                    errores.append(f"{i}: certeza «{c}» sin evidencia")
                if c == "leído":
                    donde = f.get("Dónde", "") + f.get("Ruta", "") + f.get("Evidencia", "")
                    if ":" not in donde and nombre != "módulos":
                        avisos.append(f"{i}: «leído» sin `ruta:línea`")

    for f in tablas["módulos"]:
        if limpio(f.get("Cobertura", "")) not in COBERTURAS:
            errores.append(f"{f.get('ID', '?')}: cobertura no válida «{f.get('Cobertura', '')}»")
    for f in tablas["pruebas de caracterización"]:
        base, _, motivo = f.get("Estado", "").partition(":")
        if limpio(base) not in ESTADOS_C:
            errores.append(f"{f.get('ID', '?')}: estado no válido «{f.get('Estado', '')}»")
        elif limpio(base) == "descartada" and not motivo.strip():
            errores.append(f"{f.get('ID', '?')}: «descartada» necesita motivo")
        z = f.get("Zona", "").strip()
        if z and z not in VACIO and z not in vistos:
            avisos.append(f"{f.get('ID', '?')}: la zona {z} no existe")
    pendientes = []
    for f in tablas["preguntas abiertas"]:
        r = f.get("Respuesta", "").strip()
        if r in VACIO:
            pendientes.append(f)
        elif not re.match(r"\d{4}-\d{2}-\d{2}", r):
            errores.append(f"{f.get('ID', '?')}: la respuesta debe empezar por la fecha (AAAA-MM-DD: …)")
        for b in re.split(r"[,;]", f.get("Bloquea", "")):
            b = b.strip()
            if b and b not in VACIO and b not in vistos:
                avisos.append(f"{f.get('ID', '?')}: bloquea {b}, que no existe")
    if not tabla(sec.get("sesiones", [])):
        avisos.append("«Sesiones» está vacía: la siguiente sesión no sabrá por dónde seguir")

    modulos = tablas["módulos"]
    hechos = [f for f in modulos if limpio(f.get("Cobertura", "")) in {"entendido", "confirmado"}]
    if estado_doc == "validado":
        if pendientes:
            errores.append(f"Documento «validado» con {len(pendientes)} pregunta(s) sin responder")
        if len(hechos) < len(modulos):
            errores.append("Documento «validado» con módulos sin entender")
        sup = [f.get("ID") for n in PREFIJOS for f in tablas[n] if limpio(f.get("Certeza", "")) == "supuesto"]
        if sup:
            avisos.append("Documento «validado» con supuestos: " + ", ".join(sup))

    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{len(errores)} errores · {len(avisos)} avisos")

    if args.resumen:
        print(f"\nEstado: {estado_doc or '?'}")
        print(f"Cobertura: {len(hechos)} de {len(modulos)} módulos entendidos o confirmados")
        for f in modulos:
            if f not in hechos:
                print(f"  por analizar  {f.get('ID')} · {f.get('Módulo')} · {f.get('Cobertura')}")
        if pendientes:
            print("Preguntas sin responder:")
            for f in pendientes:
                print(f"  {f.get('ID')} · {f.get('Pregunta')}" + (f" · bloquea {f['Bloquea']}" if f.get("Bloquea", "").strip() not in VACIO else ""))
        prop = [f for f in tablas["pruebas de caracterización"] if limpio(f.get("Estado", "").partition(":")[0]) == "propuesta"]
        if prop:
            print("Caracterizaciones propuestas, sin pasar a tareas: " + ", ".join(f.get("ID", "?") for f in prop))
        ses = tabla(sec.get("sesiones", []))
        if ses:
            print(f"Última sesión ({ses[-1].get('Fecha', '?')}) dejó pendiente: {ses[-1].get('Queda pendiente', '')}")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
