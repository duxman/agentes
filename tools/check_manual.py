#!/usr/bin/env python3
"""Valida un manual de usuario (doc/usuario/*.md) contra los resultados de las pruebas funcionales.

Comprueba la estructura y que cada caso de prueba citado en «Trazabilidad» pasa en el informe
más reciente: lo documentado debe estar respaldado por algo probado.

    python tools/check_manual.py doc/usuario/riego.md --resultados doc/pruebas/x/resultados-….json
    python tools/check_manual.py doc/usuario/riego.md --resultados a.json b.json --plan doc/pruebas/x/plan.md

Formato y reglas: .github/instructions/documentacion-usuario.instructions.md
Sale con 1 si hay errores. Los avisos no hacen fallar.
"""
from __future__ import annotations

import argparse
import json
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


SECCIONES = ["introducción", "antes de empezar", "primeros pasos", "uso", "referencia", "mensajes y errores",
             "solución de problemas", "limitaciones conocidas", "trazabilidad", "cambios"]
CAMPOS = ["Versión documentada", "Cubre", "Basado en", "Estado", "Última actualización"]
ESTADOS = {"borrador", "verificado", "publicado"}
VACIO = {"", "—", "-", "–"}


def tabla(lineas):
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


def ids(celda):
    return [x.strip() for x in re.split(r"[,;]", celda or "") if x.strip() and x.strip() not in VACIO]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("manual", type=Path)
    ap.add_argument("--resultados", type=Path, nargs="+", required=True, help="resultados-….json de las pruebas")
    ap.add_argument("--plan", type=Path, help="plan de pruebas, para avisar de requisitos probados sin documentar")
    a = ap.parse_args()
    if not a.manual.is_file():
        print(f"No existe {a.manual}", file=sys.stderr)
        return 2
    errores, avisos = [], []

    texto = leer_texto(a.manual)
    secciones, actual, titulos = {"_cabecera": []}, "_cabecera", set()
    for linea in texto.splitlines():
        if linea.startswith("## "):
            actual = linea[3:].strip().lower()
            secciones[actual] = []
            titulos.add(linea[3:].strip())
        elif linea.startswith("### "):
            titulos.add(linea[4:].strip())
            secciones[actual].append(linea)
        else:
            secciones[actual].append(linea)
    for s in SECCIONES:
        if s not in secciones:
            errores.append(f"Falta la sección «## {s[0].upper() + s[1:]}»")
        elif s not in {"trazabilidad", "cambios"} and not "".join(secciones[s]).strip():
            errores.append(f"«{s}» está vacía (si no aplica, escribe «No aplica.»)")
    cab = "\n".join(secciones["_cabecera"])
    meta = {}
    for c in CAMPOS:
        m = re.search(rf"\*\*{c}:\*\*\s*(.*)", cab)
        meta[c] = m.group(1).strip() if m else ""
        if meta[c] in VACIO:
            errores.append(f"La cabecera no indica «{c}»")
    if meta["Estado"] and meta["Estado"].lower() not in ESTADOS:
        errores.append(f"Estado no válido: «{meta['Estado']}»")

    # resultados: el más reciente manda para cada caso
    estado_pf, fecha_pf, veredictos, versiones = {}, {}, [], set()
    for ruta in a.resultados:
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"No puedo leer {ruta}: {e}", file=sys.stderr)
            return 2
        m = datos.get("meta", {})
        veredictos.append((m.get("fecha", ""), ruta.name, m.get("veredicto", "?")))
        if m.get("version"):
            versiones.add(m["version"])
        for r in datos.get("resultados", []):
            if r["estado"] in {"no ejecutado", "fuera de ámbito", "aplazado"}:
                continue  # no es un resultado: no tapa uno anterior
            if r["id"] not in fecha_pf or m.get("fecha", "") >= fecha_pf[r["id"]]:
                estado_pf[r["id"]], fecha_pf[r["id"]] = r["estado"], m.get("fecha", "")
    _, nombre, v = max(veredictos)  # solo cuenta el informe más reciente
    if v != "apto":
        avisos.append(f"El informe más reciente ({nombre}) no es «apto» ({v}): lo no probado debe ir a «Limitaciones conocidas»")
    if versiones and meta["Versión documentada"] not in VACIO and meta["Versión documentada"] not in versiones:
        avisos.append(f"Versión documentada «{meta['Versión documentada']}» distinta de la probada ({', '.join(sorted(versiones))})")

    traz = tabla(secciones.get("trazabilidad", []))
    if not traz:
        errores.append("«Trazabilidad» no tiene filas")
    documentados = set()
    for f in traz:
        sec = f.get("Sección", "")
        if sec not in titulos:
            errores.append(f"Trazabilidad: «{sec}» no es el título de ninguna sección del manual")
        casos = ids(f.get("Casos de prueba", ""))
        if not casos:
            avisos.append(f"«{sec}» no cita ningún caso de prueba que la respalde")
        for c in casos:
            e = estado_pf.get(c)
            if e is None:
                errores.append(f"«{sec}» cita {c}, que no está en los resultados")
            elif e != "pasa":
                errores.append(f"«{sec}» documenta comportamiento no probado: {c} está «{e}»")
        documentados.update(ids(f.get("Requisitos", "")))

    if a.plan and a.plan.is_file():
        lineas, dentro = [], False
        for linea in leer_texto(a.plan).splitlines():
            if linea.startswith("## "):
                dentro = linea[3:].strip().lower() == "casos"
            elif dentro:
                lineas.append(linea)
        por_req = {}
        for f in tabla(lineas):
            for q in ids(f.get("Requisitos", "")):
                por_req.setdefault(q, []).append(estado_pf.get(f.get("ID", ""), "sin resultado"))
        for q, es in sorted(por_req.items()):
            if all(e == "pasa" for e in es) and q not in documentados:
                avisos.append(f"{q} está probado y no aparece en «Trazabilidad»")

    for e in errores:
        print("ERROR  " + e)
    for x in avisos:
        print("AVISO  " + x)
    print(f"{len(traz)} secciones trazadas · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
