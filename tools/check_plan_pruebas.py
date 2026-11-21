#!/usr/bin/env python3
"""Valida que un plan de pruebas funcionales sea adversario, no complaciente.

    python tools/check_plan_pruebas.py doc/pruebas/<…>/plan.md

Comprueba que cada entrada del «Inventario de entradas» tenga casos inválidos, de límite (si tiene
límites) y hostiles (si su tipo lo admite); que haya pruebas de robustez; que cada requisito tenga un
caso positivo; y que cada caso diga su clase y de dónde sale su resultado esperado.

Formato y reglas: .github/instructions/pruebas-funcionales.instructions.md
Sale con 1 si hay errores. Los avisos no hacen fallar.
"""
from __future__ import annotations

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


CLASES = {"positiva", "límite", "inválida", "hostil", "robustez"}
TIPOS = {"texto", "número", "fecha", "booleano", "enumerado", "archivo", "ruta", "url", "json", "mensaje",
         "evento", "hardware", "config"}
CON_HOSTIL = {"texto", "número", "fecha", "archivo", "ruta", "url", "json", "mensaje", "config"}
VACIO = {"", "—", "-", "–"}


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
    for s in ["inventario de entradas", "casos", "requisitos"]:
        if s not in sec:
            errores.append(f"Falta la sección «## {s[0].upper() + s[1:]}»")
    entradas = {f.get("ID", ""): f for f in tabla(sec.get("inventario de entradas", [])) if f.get("ID")}
    casos = tabla(sec.get("casos", []))
    requisitos = {f.get("ID", "") for f in tabla(sec.get("requisitos", [])) if f.get("ID")}

    for eid, e in entradas.items():
        if not re.fullmatch(r"E-\d+", eid):
            errores.append(f"Inventario: ID no válido «{eid}» (se espera E-n)")
        tipo = e.get("Tipo", "").strip().lower()
        if tipo not in TIPOS:
            errores.append(f"{eid}: tipo «{tipo}» no válido ({', '.join(sorted(TIPOS))})")
        if e.get("Válido según especificación", "").strip() in VACIO:
            errores.append(f"{eid}: falta qué es válido según la especificación (si no lo dice, es una pregunta abierta)")
        if e.get("Límites", "").strip().lower() not in {"sí", "si", "no"}:
            errores.append(f"{eid}: la columna «Límites» debe ser «sí» o «no»")

    por_entrada: dict[str, set[str]] = {e: set() for e in entradas}
    positivas_req: set[str] = set()
    cuenta = {c: 0 for c in CLASES}
    for c in casos:
        cid = c.get("ID", "?")
        clase = c.get("Clase", "").strip().lower()
        if clase not in CLASES:
            errores.append(f"{cid}: clase «{clase}» no válida ({', '.join(sorted(CLASES))})")
            continue
        cuenta[clase] += 1
        if c.get("Origen del esperado", "").strip() in VACIO:
            errores.append(f"{cid}: falta el origen del resultado esperado")
        es = ids(c.get("Entradas", ""))
        if clase != "robustez" and not es:
            errores.append(f"{cid}: no dice qué entradas ataca o usa (columna «Entradas»)")
        for e in es:
            if e not in entradas:
                errores.append(f"{cid}: la entrada {e} no está en el inventario")
            else:
                por_entrada[e].add(clase)
        if clase == "positiva":
            positivas_req.update(ids(c.get("Requisitos", "")))

    for eid, e in entradas.items():
        tiene = por_entrada[eid]
        tipo = e.get("Tipo", "").strip().lower()
        if "inválida" not in tiene:
            errores.append(f"{eid} ({e.get('Entrada', '')}): ningún caso con datos inválidos")
        if e.get("Límites", "").strip().lower() in {"sí", "si"} and "límite" not in tiene:
            errores.append(f"{eid} ({e.get('Entrada', '')}): tiene límites y ningún caso los prueba")
        if tipo in CON_HOSTIL and "hostil" not in tiene:
            errores.append(f"{eid} ({e.get('Entrada', '')}): ningún caso hostil (catálogo de valores hostiles)")
    if cuenta["robustez"] == 0:
        errores.append("Ningún caso de robustez (repetición, interrupción, recursos, concurrencia, recuperación tras error)")
    for q in sorted(requisitos - positivas_req):
        avisos.append(f"{q}: sin caso positivo; ¿se prueba que funciona cuando todo es correcto?")
    total = sum(cuenta.values())
    if total and cuenta["positiva"] / total > 0.5:
        avisos.append(f"{cuenta['positiva']} de {total} casos son positivos: el plan se queda en el camino feliz")

    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{len(entradas)} entradas · {total} casos (" + ", ".join(f"{k} {v}" for k, v in cuenta.items() if v) +
          f") · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
