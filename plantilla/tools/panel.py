#!/usr/bin/env python3
"""Genera el panel de evolución del proyecto en doc/panel/ (index.html, datos.js y datos.json).

    python tools/panel.py              # genera el panel
    python tools/panel.py --abrir      # lo genera y lo abre en el navegador
    python tools/panel.py --abrir --vigilar      # y lo regenera cada 30 s hasta Ctrl+C
    python tools/panel.py --vigilar 10           # cada 10 s; la página abierta se refresca sola
    python tools/panel.py --sin-tokens # no lee los registros de Claude Code

Todo sale de lo que ya está escrito; no llama a ningún modelo ni gasta tokens:
    doc/analisis/                        RF, RNF y UAT
    doc/tareas/                          fases y tareas
    doc/pruebas/**/resultados-*.json     última pasada de las pruebas funcionales
    informes JUnit (*.xml)               pruebas unitarias
    .agentes/registro/                   horas por agente y rechazos del hook
    registros de Claude Code             tokens (si los hay)
    doc/seguridad/vulnerabilidades.md    tabla «ID | Gravedad | Descripción | Estado» (opcional)
    .agentes/panel-precios.json          precios por millón de tokens (opcional); sin él no hay coste
Solo biblioteca estándar.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import time
import webbrowser
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import check_tareas as ct  # noqa: E402
import medir_tokens as mt  # noqa: E402

for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

MAX_ENCARGO_S = 4 * 3600  # un encargo más largo es una sesión interrumpida, no trabajo
NO_CUENTAN = {"fuera de ámbito", "aplazado"}


def leer(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8-sig", errors="replace")


def documentos(carpeta: Path, patron: str = "*.md") -> list[Path]:
    if not carpeta.is_dir():
        return []
    return sorted(p for p in carpeta.rglob(patron) if "original" not in p.relative_to(carpeta).parts)


def jsonl(ruta: Path) -> list[dict]:
    filas = []
    if ruta.is_file():
        for linea in leer(ruta).splitlines():
            try:
                o = json.loads(linea)
            except ValueError:
                continue
            if isinstance(o, dict):
                filas.append(o)
    return filas


def requisitos(doc: Path) -> dict:
    out = {"rf": [], "rnf": [], "uat": []}
    secciones = {"rf": "requisitos funcionales", "rnf": "requisitos no funcionales", "uat": "uat"}
    for ruta in documentos(doc / "analisis"):
        sec = ct.secciones(leer(ruta))
        for clave, nombre in secciones.items():
            for f in ct.tabla(sec.get(nombre, [])):
                ident = f.get("ID", "").strip()
                if not re.fullmatch(clave.upper() + r"-\d+", ident):
                    continue
                texto = f.get("Requisito") or f.get("Requisito medible") or f.get("Entonces") or ""
                out[clave].append({"id": ident, "texto": texto, "rf": f.get("RF", ""), "documento": ruta.name})
    return out


def tareas(doc: Path) -> tuple[list[dict], list[dict]]:
    fases, lista = [], []
    for ruta in documentos(doc / "tareas"):
        try:
            texto = leer(ruta)
            inf = ct.Informe()
            sec = ct.secciones(texto)
            todas, orden_fase = ct.validar(texto, inf)
            fichas = ct.fichas(sec.get("fichas", []), ct.Informe())
        except Exception as e:  # un documento mal escrito no deja el panel sin generar
            print(f"AVISO  no se pudo leer {ruta.name}: {e}", file=sys.stderr)
            continue
        for tid in sorted(todas, key=lambda i: (orden_fase.get(todas[i]["fase"], 99), int(i[2:]))):
            t = todas[tid]
            lista.append({"id": tid, "titulo": t["titulo"], "fase": t["fase"], "rol": t["rol"], "estado": t["estado"],
                          "requisitos": fichas.get(tid, {}).get("campos", {}).get("Requisitos", ""), "documento": ruta.name})
        for f in ct.tabla(sec.get("fases", [])):
            if not f.get("Fase"):
                continue
            de_fase = [t for t in todas.values() if t["fase"] == f["Fase"] and t["estado"] != "descartada"]
            fases.append({"fase": f["Fase"], "objetivo": f.get("Objetivo", ""), "estado": f.get("Estado", "").strip().lower(),
                          "hechas": sum(t["estado"] == "hecha" for t in de_fase), "total": len(de_fase), "documento": ruta.name})
    return fases, lista


def funcionales(doc: Path) -> tuple[dict | None, list[dict]]:
    """Última pasada de cada suite: recuento y casos."""
    ultimas: dict[str, tuple[str, list]] = {}
    for ruta in documentos(doc / "pruebas", "resultados-*.json"):
        try:
            d = json.loads(leer(ruta))
            meta, res = d["meta"], d["resultados"]
        except (ValueError, KeyError, TypeError):
            continue
        suite, fecha = str(meta.get("suite", ruta.parent.name)), str(meta.get("fecha", ""))
        if suite not in ultimas or fecha > ultimas[suite][0]:
            ultimas[suite] = (fecha, res)
    if not ultimas:
        return None, []
    casos = [c for _, res in ultimas.values() for c in res]
    cuentan = [c for c in casos if c.get("estado") not in NO_CUENTAN]
    pasan = sum(c.get("estado") == "pasa" for c in cuentan)
    fallan = sum(c.get("estado") == "falla" for c in cuentan)
    return ({"creados": len(casos), "pasan": pasan, "fallan": fallan, "sin_resultado": len(cuentan) - pasan - fallan,
             "fecha": max(f for f, _ in ultimas.values()), "suites": len(ultimas)}, casos)


def estado_por_casos(ident: str, casos: list[dict]) -> str:
    patron = re.compile(rf"\b{re.escape(ident)}\b")
    suyos = [c.get("estado") for c in casos
             if patron.search(" ".join([str(c.get("id", "")), str(c.get("caso", "")), *map(str, c.get("requisitos", []))]))
             and c.get("estado") not in NO_CUENTAN]
    if not suyos:
        return "pendiente"
    if "falla" in suyos:
        return "falla"
    return "pasa" if all(e == "pasa" for e in suyos) else "pendiente"


def unitarias(raiz: Path, extra: list[Path]) -> dict | None:
    """Suma los informes JUnit (Maven, Gradle, pytest --junitxml=doc/pruebas/unitarias.xml…)."""
    archivos: set[Path] = set()
    for patron in ("**/target/surefire-reports/TEST-*.xml", "**/build/test-results/**/TEST-*.xml", "doc/pruebas/**/*.xml"):
        archivos.update(p for p in raiz.glob(patron) if "node_modules" not in p.parts and "original" not in p.parts)
    for p in extra:
        archivos.update(p.rglob("*.xml") if p.is_dir() else [p])
    total = fallan = saltadas = 0
    for p in archivos:
        try:
            nodo = ET.parse(p).getroot()
        except (ET.ParseError, OSError):
            continue
        suites = [nodo] if nodo.tag == "testsuite" else nodo.findall("testsuite") if nodo.tag == "testsuites" else []
        for s in suites:
            total += int(s.get("tests") or 0)
            fallan += int(s.get("failures") or 0) + int(s.get("errors") or 0)
            saltadas += int(s.get("skipped") or 0)
    if not total:
        return None
    return {"creados": total, "pasan": total - fallan - saltadas, "fallan": fallan, "sin_resultado": saltadas}


def fecha_de(texto: str) -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
    except ValueError:
        return None


def horas(registro: Path) -> dict | None:
    """Tiempo de cada encargo: del encargo a la última entrega del mismo agente antes de su siguiente encargo."""
    abiertos: dict[str, list] = {}
    tramos = []
    for f in jsonl(registro / "conversaciones.jsonl"):
        cuando, tipo = fecha_de(f.get("fecha", "")), f.get("tipo")
        if cuando is None:
            continue
        if tipo == "encargo":
            agente = str(f.get("a", "subagente"))
            if agente in abiertos:
                tramos.append((agente, *abiertos.pop(agente)))
            abiertos[agente] = [cuando, None]
        elif tipo == "entrega" and str(f.get("de")) in abiertos:
            abiertos[str(f.get("de"))][1] = cuando
    tramos += [(a, *v) for a, v in abiertos.items()]
    por_agente: dict[str, float] = defaultdict(float)
    por_dia: dict[str, float] = defaultdict(float)
    descartados = 0
    for agente, ini, fin in tramos:
        s = (fin - ini).total_seconds() if fin else -1
        if not 0 <= s <= MAX_ENCARGO_S:
            descartados += 1
            continue
        por_agente[agente] += s / 3600
        por_dia[ini.date().isoformat()] += s / 3600
    if not por_agente:
        return None
    return {"total": sum(por_agente.values()), "por_agente": por_agente, "por_dia": por_dia, "sin_medir": descartados}


def tokens(raiz: Path, carpeta: Path | None, precios: dict) -> dict | None:
    base = carpeta or mt.carpeta_registros(raiz)
    if not base.is_dir():
        return None
    vistos: set[str] = set()
    por_agente: dict[str, int] = defaultdict(int)
    por_dia: dict[str, int] = defaultdict(int)
    coste, sin_precio = 0.0, set()
    modelos = precios.get("modelos", {})
    nombres = ("entrada", "cache_escritura", "cache_lectura", "salida")
    for p in base.rglob("*.jsonl"):
        sub = p.parent != base or p.name.startswith("agent-")
        agente = mt.rol_de(p, "") if sub else "orquestador"
        for o in jsonl(p):
            msg = o.get("message")
            uso = msg.get("usage") if isinstance(msg, dict) else None
            if o.get("type") != "assistant" or not isinstance(uso, dict):
                continue
            clave = msg.get("id") or o.get("uuid") or ""
            if clave and clave in vistos:
                continue
            vistos.add(clave)
            cantidades = [int(uso.get(c) or 0) for c in mt.CAMPOS]
            n = sum(cantidades)
            if not n:
                continue
            por_agente[agente] += n
            cuando = fecha_de(o.get("timestamp", ""))
            if cuando:
                por_dia[(cuando.astimezone() if cuando.tzinfo else cuando).date().isoformat()] += n
            if modelos:
                modelo = str(msg.get("model", "?"))
                prefijo = max((m for m in modelos if modelo.startswith(m)), key=len, default=None)
                if prefijo is None:
                    sin_precio.add(modelo)
                else:
                    coste += sum(c * float(modelos[prefijo].get(k, 0)) for c, k in zip(cantidades, nombres)) / 1e6
    if not por_agente:
        return None
    return {"total": sum(por_agente.values()), "por_agente": por_agente, "por_dia": por_dia,
            "coste": coste if modelos else None, "moneda": precios.get("moneda", "€"), "sin_precio": sorted(sin_precio)}


def vulnerabilidades(doc: Path) -> list[dict] | None:
    ruta = doc / "seguridad" / "vulnerabilidades.md"
    if not ruta.is_file():
        return None
    filas = [l.strip().strip("|").split("|") for l in leer(ruta).splitlines() if l.strip().startswith("|")]
    out = []
    for c in filas:
        c = [x.strip() for x in c]
        if len(c) >= 4 and c[0] != "ID" and not re.fullmatch(r":?-{2,}:?", c[0]):
            out.append({"id": c[0], "gravedad": c[1], "descripcion": c[2], "estado": c[3].lower()})
    return out


def analisis_estatico(raiz: Path) -> dict | None:
    herramienta = AQUI / "check_seguridad_codigo.py"
    if not herramienta.is_file():
        return None
    try:
        r = subprocess.run([sys.executable, str(herramienta), str(raiz)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"(\d+) archivos revisados · (\d+) errores · (\d+) avisos", r.stdout)
    if not m or not int(m[1]):
        return None
    return {"archivos": int(m[1]), "errores": int(m[2]), "avisos": int(m[3])}


def recopilar(raiz: Path, registros: Path | None = None, sin_tokens: bool = False, junit: list[Path] | None = None) -> dict:
    doc = raiz / "doc"
    reg = raiz / ".agentes" / "registro"
    try:
        precios = json.loads(leer(raiz / ".agentes" / "panel-precios.json"))
    except (OSError, ValueError):
        precios = {}
    req = requisitos(doc)
    fases, lista = tareas(doc)
    func, casos = funcionales(doc)
    for clave in req:
        for r in req[clave]:
            r["estado"] = estado_por_casos(r["id"], casos)
    return {"proyecto": raiz.name, "generado": dt.datetime.now().isoformat(timespec="minutes"),
            "requisitos": req, "fases": fases, "tareas": lista, "funcionales": func, "unitarias": unitarias(raiz, junit or []),
            "horas": horas(reg), "tokens": None if sin_tokens else tokens(raiz, registros, precios),
            "vulnerabilidades": vulnerabilidades(doc), "estatico": analisis_estatico(raiz),
            "rechazos": len(jsonl(reg / "guardia.jsonl"))}


def generar(raiz: Path, datos: dict) -> Path:
    salida = raiz / "doc" / "panel"
    salida.mkdir(parents=True, exist_ok=True)
    historial = salida / "historial.jsonl"
    hoy = datos["generado"][:10]
    vivas = [t for t in datos["tareas"] if t["estado"] != "descartada"]
    dias = {f.get("dia"): f for f in jsonl(historial)}
    dias[hoy] = {"dia": hoy, "hechas": sum(t["estado"] == "hecha" for t in vivas), "total": len(vivas)}
    historial.write_text("".join(json.dumps(dias[d]) + "\n" for d in sorted(dias, key=str)), encoding="utf-8")
    datos["historial"] = [dias[d] for d in sorted(dias, key=str)]
    texto = json.dumps(datos, ensure_ascii=False, indent=1)
    (salida / "datos.json").write_text(texto, encoding="utf-8")
    temporal = salida / "datos.js.tmp"  # se escribe aparte para que la página nunca lea medio archivo
    temporal.write_text("window.PANEL = " + texto + ";\n", encoding="utf-8")
    temporal.replace(salida / "datos.js")
    shutil.copyfile(AQUI / "panel.html", salida / "index.html")
    return salida / "index.html"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--proyecto", type=Path, default=Path("."), help="raíz del proyecto (por defecto, la actual)")
    ap.add_argument("--registros", type=Path, help="carpeta de registros de Claude Code, si no es la deducida")
    ap.add_argument("--junit", type=Path, action="append", default=[], help="informe o carpeta JUnit adicional")
    ap.add_argument("--sin-tokens", action="store_true")
    ap.add_argument("--abrir", action="store_true")
    ap.add_argument("--vigilar", type=int, nargs="?", const=30, metavar="SEGUNDOS",
                    help="regenera cada tantos segundos (30 si no se dice) hasta Ctrl+C")
    a = ap.parse_args()
    raiz = a.proyecto.resolve()
    if not (raiz / "doc").is_dir():
        print(f"No existe la carpeta {raiz / 'doc'}", file=sys.stderr)
        return 2
    pagina = generar(raiz, recopilar(raiz, a.registros, a.sin_tokens, a.junit))
    print(f"escrito  {pagina}")
    if a.abrir:
        webbrowser.open(pagina.as_uri())
    if a.vigilar is not None:
        vigilar(raiz, a, max(a.vigilar, 5))
    return 0


def vigilar(raiz: Path, a: argparse.Namespace, segundos: int) -> None:
    print(f"regenerando cada {segundos} s; Ctrl+C para parar")
    try:
        while True:
            time.sleep(segundos)
            try:
                generar(raiz, recopilar(raiz, a.registros, a.sin_tokens, a.junit))
            except Exception as e:  # un archivo a medio escribir o bloqueado: se reintenta en la siguiente vuelta
                print(f"AVISO  no se pudo regenerar: {e}", file=sys.stderr)
    except KeyboardInterrupt:
        print("parado")


if __name__ == "__main__":
    sys.exit(main())
