#!/usr/bin/env python3
"""Gestor del documento de tareas: la vía estructurada para tocar los campos de control.

Un agente no reescribe líneas del Markdown de doc/tareas/: usa estas órdenes, que cambian solo el
campo pedido, comprueban rol y transición, escriben de forma atómica y se niegan a dejar un
documento peor de lo que estaba (check_tareas.py sobre el resultado).

    py -3 tools/gestor_tareas.py estado    DOC --tarea T-03 --estado "en curso" --rol programador-java
    py -3 tools/gestor_tareas.py estado    DOC --tarea T-03 --estado "bloqueada" --motivo "falta PA-1" --rol programador-java
    py -3 tools/gestor_tareas.py criterio  DOC --tarea T-03 --n 2 --rol programador-java
    py -3 tools/gestor_tareas.py ejecucion DOC --tarea T-03 --texto "2026-11-14 · 3 archivos · pruebas OK" --rol programador-java
    py -3 tools/gestor_tareas.py fase      DOC --fase F1 --estado cerrada --rol orquestador

El arnés exige que --rol sea el rol que llama. Solo biblioteca estándar.
Códigos de salida: 0 hecho · 1 rechazado (motivo por stderr) · 2 uso o documento ilegible.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

ESTADOS = ["pendiente", "en curso", "por verificar", "hecha", "bloqueada", "descartada"]
CON_MOTIVO = {"bloqueada", "descartada"}
ESTADOS_FASE = ["pendiente", "en curso", "cerrada"]
PROGRAMADORES = {"programador-java", "programador-python", "programador-arduino", "programador-oracle", "programador-frontend", "programador-power-automate"}
# transiciones que puede hacer el programador de la tarea
TRANSICIONES = {
    "pendiente": {"en curso", "bloqueada"},
    "en curso": {"por verificar", "bloqueada"},
    "por verificar": {"hecha", "en curso", "bloqueada"},
    "bloqueada": {"en curso", "pendiente"},
    "hecha": set(),
    "descartada": set(),
}


class Rechazo(Exception):
    pass


def celdas(linea: str) -> list[str]:
    return [c.strip() for c in linea.strip().strip("|").split("|")]


def seccion(lineas: list[str], titulo: str) -> tuple[int, int]:
    ini = next((i for i, l in enumerate(lineas) if l.strip().lower() == f"## {titulo}".lower()), None)
    if ini is None:
        raise Rechazo(f"el documento no tiene la sección «## {titulo}»")
    fin = next((i for i in range(ini + 1, len(lineas)) if lineas[i].startswith("## ")), len(lineas))
    return ini, fin


def fila_tablero(lineas: list[str], tarea: str) -> tuple[int, list[str], int, int]:
    """(índice de línea, celdas, columna Estado, columna Rol) de la tarea en el tablero."""
    ini, fin = seccion(lineas, "Tablero")
    cab = None
    for i in range(ini + 1, fin):
        if lineas[i].lstrip().startswith("|"):
            c = celdas(lineas[i])
            if cab is None:
                cab = [x.lower() for x in c]
                continue
            if c and c[0].strip("` ") == tarea:
                if "estado" not in cab or "rol" not in cab:
                    raise Rechazo("el tablero no tiene columnas «Rol» y «Estado»")
                return i, c, cab.index("estado"), cab.index("rol")
    raise Rechazo(f"la tarea {tarea} no está en el tablero")


def ficha(lineas: list[str], tarea: str) -> tuple[int, int]:
    ini = next((i for i, l in enumerate(lineas) if re.match(rf"###\s+{re.escape(tarea)}\b", l)), None)
    if ini is None:
        raise Rechazo(f"la tarea {tarea} no tiene ficha")
    fin = next((i for i in range(ini + 1, len(lineas)) if lineas[i].startswith("#")), len(lineas))
    return ini, fin


def poner_celda(linea: str, col: int, valor: str) -> str:
    c = celdas(linea)
    c[col] = valor
    return "| " + " | ".join(c) + " |"


def comprobar_programador(rol: str, c: list[str], col_rol: int, tarea: str) -> None:
    if rol not in PROGRAMADORES:
        raise Rechazo(f"el rol «{rol}» no puede cambiar tareas; solo el programador de la tarea")
    if c[col_rol].strip("` ") != rol:
        raise Rechazo(f"{tarea} es de «{c[col_rol]}», no de «{rol}»: cada programador toca solo su tarea")


def comprobar_cabeceras() -> None:
    """Dar una tarea por hecha exige cabeceras correctas en los archivos modificados (si hay Git y la herramienta)."""
    check = Path(__file__).with_name("check_cabecera.py")
    if not check.is_file():
        return
    try:
        r = subprocess.run([sys.executable, str(check), "--git"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.SubprocessError):
        return
    errores = [l[7:] for l in r.stdout.splitlines() if l.startswith("ERROR")]
    if r.returncode == 1 and errores:
        raise Rechazo("cabeceras de archivo incorrectas (py -3 tools/check_cabecera.py --git --estampar las estampa): " + " | ".join(errores[:3]))


ALIAS_ESTADO = {"en_curso": "en curso", "en-curso": "en curso", "encurso": "en curso", "por_verificar": "por verificar",
                "por-verificar": "por verificar", "porverificar": "por verificar", "hecho": "hecha", "terminada": "hecha",
                "bloqueado": "bloqueada", "descartado": "descartada"}
PISTAS = {("en curso", "hecha"): "pasa primero a «por verificar», ejecuta la verificación y entonces a «hecha»",
          ("pendiente", "por verificar"): "primero «en curso»", ("pendiente", "hecha"): "primero «en curso» y «por verificar»",
          ("por verificar", "pendiente"): "vuelve a «en curso» o ponla «bloqueada»"}


def cmd_estado(lineas: list[str], a) -> None:
    i, c, col, col_rol = fila_tablero(lineas, a.tarea)
    actual = c[col].partition(":")[0].strip("` ").lower()
    nuevo = a.estado.strip().lower()
    nuevo = ALIAS_ESTADO.get(nuevo, nuevo)
    if nuevo not in ESTADOS:
        raise Rechazo(f"estado «{a.estado}» no válido ({', '.join(ESTADOS)})")
    if nuevo in CON_MOTIVO and not (a.motivo or "").strip():
        raise Rechazo(f"«{nuevo}» necesita --motivo")
    if a.rol == "orquestador" or a.rol == "faseador":
        pass  # reorganizan el tablero: sin restricción de transición, solo de coherencia
    else:
        comprobar_programador(a.rol, c, col_rol, a.tarea)
        if nuevo == "descartada":
            raise Rechazo("descartar una tarea es del Faseador o del Orquestador")
        if nuevo != actual and nuevo not in TRANSICIONES.get(actual, set()):
            raise Rechazo(f"transición no permitida: {actual} → {nuevo} (permitidas: {', '.join(sorted(TRANSICIONES.get(actual, set()))) or 'ninguna'}). "
                          + PISTAS.get((actual, nuevo), "El orden es: pendiente → en curso → por verificar → hecha"))
        if nuevo == "en curso":
            otras = []
            ini, fin = seccion(lineas, "Tablero")
            for j in range(ini + 1, fin):
                if j != i and lineas[j].lstrip().startswith("|"):
                    cj = celdas(lineas[j])
                    if len(cj) > col and cj[col].partition(":")[0].strip("` ").lower() == "en curso" and cj[0].startswith("T-"):
                        otras.append(cj[0])
            if otras:
                raise Rechazo(f"ya hay una tarea en curso ({', '.join(otras)}): una cada vez")
        if nuevo == "hecha":
            ini, fin = ficha(lineas, a.tarea)
            sin_marcar = [l for l in lineas[ini:fin] if re.match(r"\s*-\s*\[ \]", l)]
            if sin_marcar:
                raise Rechazo(f"{len(sin_marcar)} criterio(s) «Hecho cuando» sin marcar: márcalos con la orden «criterio»")
            comprobar_cabeceras()
            ejec = next((l for l in lineas[ini:fin] if l.lstrip().startswith("- **Ejecución:**")), "")
            if re.sub(r"[\s—–-]", "", ejec.split(":**", 1)[-1]) == "":
                raise Rechazo("el campo «Ejecución» está vacío: rellénalo antes de dar la tarea por hecha")
    lineas[i] = poner_celda(lineas[i], col, nuevo + (f": {a.motivo.strip()}" if nuevo in CON_MOTIVO else ""))


def cmd_criterio(lineas: list[str], a) -> None:
    _, c, _, col_rol = fila_tablero(lineas, a.tarea)
    comprobar_programador(a.rol, c, col_rol, a.tarea)
    ini, fin = ficha(lineas, a.tarea)
    criterios = [j for j in range(ini, fin) if re.match(r"\s*-\s*\[[ xX]\]", lineas[j])]
    if not 1 <= a.n <= len(criterios):
        raise Rechazo(f"{a.tarea} tiene {len(criterios)} criterio(s); --n debe estar entre 1 y {len(criterios)}")
    j = criterios[a.n - 1]
    lineas[j] = re.sub(r"\[[ xX]\]", "[x]", lineas[j], count=1)


def cmd_ejecucion(lineas: list[str], a) -> None:
    _, c, _, col_rol = fila_tablero(lineas, a.tarea)
    comprobar_programador(a.rol, c, col_rol, a.tarea)
    texto = " ".join((a.texto or "").split())
    if not texto:
        raise Rechazo("--texto vacío")
    ini, fin = ficha(lineas, a.tarea)
    k = next((j for j in range(ini, fin) if lineas[j].lstrip().startswith("- **Ejecución:**")), None)
    if k is None:
        raise Rechazo(f"la ficha de {a.tarea} no tiene el campo «- **Ejecución:**»")
    cola = next((j for j in range(k + 1, fin) if lineas[j].strip() == "" or lineas[j].startswith("#")), fin)
    lineas[k:cola] = [f"- **Ejecución:** {texto}"]


def cmd_fase(lineas: list[str], a) -> None:
    if a.rol != "orquestador":
        raise Rechazo("el estado de una fase lo cambia el Orquestador")
    nuevo = a.estado.strip().lower()
    if nuevo not in ESTADOS_FASE:
        raise Rechazo(f"estado de fase «{a.estado}» no válido ({', '.join(ESTADOS_FASE)})")
    if nuevo == "cerrada":
        auto = a.doc.resolve().parent.parent / "decisiones-auto.jsonl"
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import decision_auto
            pend = decision_auto.pendientes_de_fase(auto, a.fase)
        except ImportError:
            pend = []
        if pend:
            raise Rechazo(f"{len(pend)} decisión(es) automática(s) de {a.fase} sin presentar o sin ratificar ("
                          + ", ".join(d["id"] for d in pend) + "): ejecuta «decision_auto.py resumen --fase " + a.fase + "» y recoge la respuesta del usuario")
    ini, fin = seccion(lineas, "Fases")
    cab = None
    for i in range(ini + 1, fin):
        if lineas[i].lstrip().startswith("|"):
            c = celdas(lineas[i])
            if cab is None:
                cab = [x.lower() for x in c]
                continue
            if c and c[0].strip("` ") == a.fase:
                lineas[i] = poner_celda(lineas[i], cab.index("estado"), nuevo)
                return
    raise Rechazo(f"la fase {a.fase} no está en la tabla de fases")


def errores_de(texto: str) -> tuple[int, list[str]]:
    check = Path(__file__).with_name("check_tareas.py")
    if not check.is_file():
        return 0, []
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(texto)
        ruta = f.name
    try:
        r = subprocess.run([sys.executable, str(check), ruta], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        return r.returncode, [l for l in r.stdout.splitlines() if l.startswith("ERROR")]
    finally:
        os.unlink(ruta)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    for nombre in ("estado", "criterio", "ejecucion", "fase"):
        s = sub.add_parser(nombre)
        s.add_argument("doc", type=Path)
        s.add_argument("--rol", required=True)
        if nombre != "fase":
            s.add_argument("--tarea", required=True)
        if nombre == "estado":
            s.add_argument("--estado", required=True)
            s.add_argument("--motivo", default="")
        if nombre == "criterio":
            s.add_argument("--n", type=int, required=True)
        if nombre == "ejecucion":
            s.add_argument("--texto", required=True)
        if nombre == "fase":
            s.add_argument("--fase", required=True)
            s.add_argument("--estado", required=True)
    a = ap.parse_args()
    if not a.doc.is_file():
        print(f"No existe {a.doc}", file=sys.stderr)
        return 2
    try:
        original = a.doc.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"{a.doc} no es UTF-8", file=sys.stderr)
        return 2
    lineas = original.split("\n")
    try:
        {"estado": cmd_estado, "criterio": cmd_criterio, "ejecucion": cmd_ejecucion, "fase": cmd_fase}[a.orden](lineas, a)
        nuevo = "\n".join(lineas)
        if nuevo == original:
            print("sin cambios")
            return 0
        antes, _ = errores_de(original)
        despues, motivos = errores_de(nuevo)
        if antes == 0 and despues != 0:
            raise Rechazo("el cambio dejaría el documento inválido y no se escribe: " + " | ".join(m.replace("ERROR  ", "") for m in motivos[:3]))
    except Rechazo as e:
        print(f"RECHAZADO: {e}", file=sys.stderr)
        return 1
    tmp = a.doc.with_suffix(a.doc.suffix + ".tmp")
    tmp.write_text(nuevo, encoding="utf-8")
    os.replace(tmp, a.doc)
    print(f"hecho · {a.orden}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
