#!/usr/bin/env python3
"""Valida un documento de tareas (doc/tareas/*.md) y dice qué tarea toca.

Formato y reglas: .claude/formatos/tareas.md

    python tools/check_tareas.py doc/tareas/2026-11-12-boton.md
    python tools/check_tareas.py doc/tareas/2026-11-12-boton.md --siguiente

Sale con 1 si hay errores. Los avisos no hacen fallar.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en el resto de herramientas.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass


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


ESTADOS = {"pendiente", "en curso", "por verificar", "hecha", "bloqueada", "descartada"}
CON_MOTIVO = {"bloqueada", "descartada"}
NIVELES = {"trivial", "normal", "relevante"}
ESTADOS_DOC = {"borrador", "cuestionado", "aprobado", "en ejecución", "cerrado"}
ESTADOS_FASE = {"pendiente", "en curso", "cerrada"}
CAMPOS = ["Requisitos", "Objetivo", "Archivos", "Hecho cuando", "Pruebas", "Verificación",
          "Riesgo y autorización", "Notas", "Ejecución"]
DOCUMENTO: Path | None = None  # para localizar los registros de TDD (tools/tdd.py)
VACIO = {"", "—", "-", "–"}
ID_T = re.compile(r"^T-\d{2,}$")


class Informe:
    def __init__(self) -> None:
        self.errores: list[str] = []
        self.avisos: list[str] = []

    def error(self, msg: str) -> None:
        self.errores.append(msg)

    def aviso(self, msg: str) -> None:
        self.avisos.append(msg)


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
    datos = []
    for f in filas[1:]:
        c = celdas(f)
        if all(re.fullmatch(r":?-{2,}:?", x) for x in c if x):
            continue
        datos.append(dict(zip(cab, c + [""] * (len(cab) - len(c)))))
    return datos


def lista_ids(celda: str) -> list[str]:
    celda = celda.strip()
    if celda in VACIO:
        return []
    return [x.strip() for x in re.split(r"[,;]", celda) if x.strip()]


def estado_base(celda: str) -> tuple[str, str]:
    base, _, motivo = celda.partition(":")
    return base.strip().strip("`").lower(), motivo.strip()


def fichas(lineas: list[str], inf: Informe) -> dict[str, dict]:
    out: dict[str, dict] = {}
    actual = None
    campo = None
    for linea in lineas:
        m = re.match(r"^###\s+(T-\d+)\s*[·\-—:]\s*(.+?)\s*$", linea)
        if m:
            tid = m.group(1)
            if tid in out:
                inf.error(f"{tid}: ficha duplicada")
            actual = out[tid] = {"titulo": m.group(2), "campos": {}, "criterios": []}
            campo = None
            continue
        if linea.startswith("### "):
            inf.error(f"Encabezado de ficha no reconocido: «{linea.strip()}» (se espera «### T-01 · Título»)")
            actual = None
            continue
        if actual is None:
            continue
        m = re.match(r"^- \*\*(.+?):\*\*\s*(.*)$", linea)
        if m:
            campo = m.group(1).strip()
            actual["campos"][campo] = m.group(2).strip()
            continue
        if campo and linea.strip():
            c = re.match(r"^\s+- \[( |x|X)\]\s*(.*)$", linea)
            if campo == "Hecho cuando" and c:
                actual["criterios"].append((c.group(1).lower() == "x", c.group(2)))
            else:
                actual["campos"][campo] = (actual["campos"][campo] + " " + linea.strip()).strip()
    return out


def validar(texto: str, inf: Informe):
    sec = secciones(texto)
    for nombre in ["requisitos", "decisiones técnicas", "preguntas abiertas", "fases", "tablero", "fichas"]:
        if nombre not in sec:
            inf.error(f"Falta la sección «## {nombre.capitalize()}»")

    cab = "\n".join(sec["_cabecera"])
    m = re.search(r"\*\*Estado del documento:\*\*\s*(.+)", cab)
    if not m:
        inf.aviso("La cabecera no indica «Estado del documento»")
    elif m.group(1).strip().lower() not in ESTADOS_DOC:
        inf.error(f"Estado del documento no válido: «{m.group(1).strip()}»")

    requisitos = {r.get("ID", "") for r in tabla(sec.get("requisitos", [])) if r.get("ID")}
    filas_fase = [r for r in tabla(sec.get("fases", [])) if r.get("Fase")]
    fases = [r.get("Fase", "") for r in filas_fase]
    estado_fase = {r["Fase"]: r.get("Estado", "").strip().lower() for r in filas_fase}
    entregable = {r["Fase"]: r.get("Entregable", "").strip().lower() for r in filas_fase}
    if filas_fase and "Entregable" not in filas_fase[0]:
        inf.aviso("La tabla de fases no tiene la columna «Entregable»")
    else:
        for f, e in entregable.items():
            if e not in {"sí", "si", "no"}:
                inf.error(f"Fase {f}: «Entregable» debe ser «sí» o «no», no «{e}»")
        if filas_fase and entregable.get(filas_fase[-1]["Fase"]) not in {"sí", "si"}:
            inf.aviso(f"La última fase ({filas_fase[-1]['Fase']}) no está marcada como entregable")
    for f, e in estado_fase.items():
        if e not in ESTADOS_FASE:
            inf.error(f"Fase {f}: estado no válido «{e}» (pendiente, en curso o cerrada)")
    if "bitácora" not in sec:
        inf.aviso("Falta la sección «## Bitácora»: no quedará registro de dónde se quedó el trabajo")
    hitos, cuerpos, actual_h = [], {}, None
    for l in sec.get("bitácora", []):
        if l.startswith("### "):
            actual_h = re.sub(r"^###\s+", "", l).strip()
            hitos.append(actual_h)
            cuerpos[actual_h] = []
        elif actual_h:
            cuerpos[actual_h].append(l)
    for h in hitos:
        if not re.match(r"\d{4}-\d{2}-\d{2}\s*·\s*\S", h):
            inf.error(f"Bitácora: entrada «{h}» sin el formato «AAAA-MM-DD · Hito»")
    orden_fase = {f: i for i, f in enumerate(fases)}
    tablero = tabla(sec.get("tablero", []))
    fic = fichas(sec.get("fichas", []), inf)

    tareas: dict[str, dict] = {}
    en_curso = []
    for fila in tablero:
        tid = fila.get("ID", "")
        if not ID_T.match(tid):
            inf.error(f"ID de tarea no válido en el tablero: «{tid}»")
            continue
        if tid in tareas:
            inf.error(f"{tid}: aparece dos veces en el tablero")
            continue
        estado, motivo = estado_base(fila.get("Estado", ""))
        t = {"fase": fila.get("Fase", ""), "titulo": fila.get("Tarea", ""), "rol": fila.get("Rol", ""),
             "nivel": fila.get("Nivel", "").lower(), "deps": lista_ids(fila.get("Depende de", "")),
             "estado": estado, "motivo": motivo}
        tareas[tid] = t
        if t["fase"] not in orden_fase:
            inf.error(f"{tid}: la fase «{t['fase']}» no está en la tabla de fases")
        if not re.fullmatch(r"programador-[a-z0-9-]+", t["rol"]):
            inf.error(f"{tid}: rol no válido «{t['rol']}» (se espera programador-…)")
        if t["nivel"] not in NIVELES:
            inf.error(f"{tid}: nivel no válido «{t['nivel']}»")
        if estado not in ESTADOS:
            inf.error(f"{tid}: estado no válido «{fila.get('Estado', '')}»")
        elif estado in CON_MOTIVO and not motivo:
            inf.error(f"{tid}: «{estado}» necesita motivo («{estado}: …»)")
        if estado == "en curso":
            en_curso.append(tid)
        if not t["titulo"].strip():
            inf.error(f"{tid}: la tarea no tiene título")
        if re.search(r"\sy\s", t["titulo"]):
            inf.aviso(f"{tid}: el título lleva «y»; ¿son dos objetivos?")

    if len(en_curso) > 1:
        inf.aviso(f"Varias tareas en curso a la vez: {', '.join(en_curso)}")

    for f, e in estado_fase.items():
        if e != "cerrada":
            continue
        abiertas = [t for t, d in tareas.items() if d["fase"] == f and d["estado"] not in {"hecha", "descartada"}]
        if abiertas:
            inf.error(f"Fase {f} «cerrada» con tareas abiertas: {', '.join(abiertas)}")
        cierre = [h for h in hitos if re.search(rf"Cierre de {re.escape(f)}\b", h)]
        if not cierre:
            inf.error(f"Fase {f} «cerrada» sin su entrada «Cierre de {f}» en la bitácora")
        elif entregable.get(f) in {"sí", "si"}:
            acept = [l for l in cuerpos[cierre[-1]] if l.startswith("- **Aceptación:**")]
            if not acept:
                inf.aviso(f"Fase {f} es entregable y su cierre aún no registra la «Aceptación» del usuario")
            elif "rechazado" in acept[0].lower():
                inf.error(f"Fase {f} figura «cerrada» con la entrega rechazada")
    for t, d in tareas.items():
        if d["estado"] in {"en curso", "por verificar", "hecha"} and estado_fase.get(d["fase"]) == "pendiente":
            inf.aviso(f"{t} avanza pero su fase {d['fase']} sigue «pendiente»")

    for tid in tareas.keys() - fic.keys():
        inf.error(f"{tid}: está en el tablero pero no tiene ficha")
    for tid in fic.keys() - tareas.keys():
        inf.error(f"{tid}: tiene ficha pero no está en el tablero")

    cubiertos: set[str] = set()
    for tid, t in tareas.items():
        f = fic.get(tid)
        for d in t["deps"]:
            if d not in tareas:
                inf.error(f"{tid}: depende de {d}, que no existe")
                continue
            if tareas[d]["estado"] == "descartada" and t["estado"] != "descartada":
                inf.error(f"{tid}: depende de {d}, que está descartada")
            if orden_fase.get(tareas[d]["fase"], -1) > orden_fase.get(t["fase"], -1):
                inf.error(f"{tid}: depende de {d}, que está en una fase posterior")
        if not f:
            continue
        if f["titulo"] != t["titulo"]:
            inf.aviso(f"{tid}: el título de la ficha no coincide con el del tablero")
        for c in CAMPOS:
            if c not in f["campos"]:
                inf.error(f"{tid}: a la ficha le falta «{c}»")
        for c in ["Objetivo", "Archivos", "Verificación", "Riesgo y autorización"]:
            if c in f["campos"] and f["campos"][c] in VACIO:
                inf.error(f"{tid}: «{c}» está vacío")
        reqs = lista_ids(f["campos"].get("Requisitos", ""))
        if not reqs:
            inf.error(f"{tid}: no cita ningún requisito (o «habilitadora»)")
        for r in reqs:
            if r.lower() == "habilitadora":
                continue
            if r not in requisitos:
                inf.error(f"{tid}: cita {r}, que no está en «Requisitos»")
            elif t["estado"] != "descartada":
                cubiertos.add(r)
        n = len(f["criterios"])
        if n == 0:
            inf.error(f"{tid}: «Hecho cuando» no tiene criterios (- [ ] …)")
        elif n > 5:
            inf.aviso(f"{tid}: {n} criterios en «Hecho cuando»; ¿hay que dividirla?")
        pruebas = f["campos"].get("Pruebas", "").strip().lower()
        if "Pruebas" in f["campos"] and not (pruebas == "tdd" or re.match(r"(no aplica|manual):\s*\S", pruebas)):
            inf.error(f"{tid}: «Pruebas» debe ser «tdd», «manual: <casos>» o «no aplica: <motivo>»")
        if t["estado"] == "hecha" and pruebas == "tdd" and DOCUMENTO is not None:
            reg = DOCUMENTO.resolve().parent.parent / "pruebas" / "unitarias" / DOCUMENTO.stem / f"{tid}.json"
            try:
                datos = json.loads(reg.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                datos = {}
            if "rojo" not in datos or "verde" not in datos:
                inf.error(f"{tid}: está «hecha» con TDD y no consta el rojo y el verde de tools/tdd.py ({reg.name})")
        if t["estado"] == "hecha":
            if not all(ok for ok, _ in f["criterios"]):
                inf.error(f"{tid}: está «hecha» con criterios sin marcar")
            if f["campos"].get("Ejecución", "") in VACIO:
                inf.error(f"{tid}: está «hecha» sin rellenar «Ejecución»")

    for r in sorted(requisitos - cubiertos):
        inf.error(f"{r}: no tiene ninguna tarea")

    # ciclos
    color: dict[str, int] = {}
    def visita(n: str, camino: list[str]) -> None:
        color[n] = 1
        for d in tareas[n]["deps"]:
            if d not in tareas:
                continue
            if color.get(d) == 1:
                inf.error("Ciclo de dependencias: " + " → ".join(camino + [d]))
            elif not color.get(d):
                visita(d, camino + [d])
        color[n] = 2
    for n in tareas:
        if not color.get(n):
            visita(n, [n])

    for p in tabla(sec.get("preguntas abiertas", [])):
        for b in lista_ids(p.get("Bloquea", "")):
            if b not in tareas:
                inf.aviso(f"{p.get('ID', '?')}: bloquea {b}, que no existe")
            elif tareas[b]["estado"] not in {"bloqueada", "descartada", "hecha"}:
                inf.aviso(f"{p.get('ID', '?')} sigue abierta y {b} no está bloqueada")

    return tareas, orden_fase


def ejecutables(tareas: dict[str, dict], orden_fase: dict[str, int]):
    """Devuelve (en marcha, listas para empezar, bloqueadas), en orden de fase y número."""
    clave = lambda tid: (orden_fase.get(tareas[tid]["fase"], 99), int(tid[2:]))
    orden = sorted(tareas, key=clave)
    marcha = [t for t in orden if tareas[t]["estado"] in {"en curso", "por verificar"}]
    listas = [t for t in orden if tareas[t]["estado"] == "pendiente"
              and all(tareas.get(d, {}).get("estado") == "hecha" for d in tareas[t]["deps"])]
    bloqueadas = [t for t in orden if tareas[t]["estado"] == "bloqueada"]
    return marcha, listas, bloqueadas


def siguiente(tareas: dict[str, dict], orden_fase: dict[str, int]) -> None:
    marcha, listas, bloqueadas = ejecutables(tareas, orden_fase)
    for t in marcha:
        print(f"EN MARCHA   {t} · {tareas[t]['titulo']} · {tareas[t]['estado']}")
    if listas:
        t = listas[0]
        print(f"SIGUIENTE   {t} · {tareas[t]['titulo']} · {tareas[t]['rol']} · {tareas[t]['nivel']}")
        if len(listas) > 1:
            print("También listas: " + ", ".join(listas[1:]))
    elif not marcha:
        pendientes = [t for t in tareas if tareas[t]["estado"] == "pendiente"]
        print("Nada ejecutable ahora." + (" Pendientes con dependencias sin terminar: " + ", ".join(pendientes) if pendientes else " No quedan tareas pendientes."))
    for t in bloqueadas:
        print(f"BLOQUEADA   {t} · {tareas[t]['motivo']}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("documento", type=Path)
    ap.add_argument("--siguiente", action="store_true", help="dice qué tarea toca ejecutar")
    args = ap.parse_args()
    if not args.documento.is_file():
        print(f"No existe {args.documento}", file=sys.stderr)
        return 2
    inf = Informe()
    global DOCUMENTO
    DOCUMENTO = args.documento
    tareas, orden = validar(leer_texto(args.documento), inf)
    for e in inf.errores:
        print("ERROR  " + e)
    for a in inf.avisos:
        print("AVISO  " + a)
    print(f"{len(tareas)} tareas · {len(inf.errores)} errores · {len(inf.avisos)} avisos")
    if args.siguiente:
        print()
        siguiente(tareas, orden)
    return 1 if inf.errores else 0


if __name__ == "__main__":
    sys.exit(main())
