#!/usr/bin/env python3
"""Historial de las conversaciones entre agentes, en formato de chat, para revisar cómo ha ido el flujo de trabajo.

El hook .claude/hooks/registro.py anota cada encargo y cada entrega entre agentes en .agentes/registro/conversaciones.jsonl
(con los secretos ocultos). Este script los une con los avisos del propio arnés (bloqueos, entregas rechazadas,
circuitos cortados) y escribe un documento legible. Funciona igual con Claude Code y con VS Code / Copilot, porque
ambos usan el mismo hook. Solo biblioteca estándar.

    python tools/historial.py                         # todo el registro -> doc/revision/historial-<fecha>.md y .html
    python tools/historial.py --desde 2026-11-18      # desde un día (o AAAA-MM-DDTHH:MM)
    python tools/historial.py --rol faseador          # solo lo que dijo o recibió ese agente
    python tools/historial.py --stdout                # sin escribir archivos
    python tools/historial.py --sin-html

El historial no es una fuente de decisiones: las decisiones están en la memoria de decisiones y en los documentos.
Sirve para inspeccionar quién pidió qué a quién, qué contestó y dónde se atascó el flujo.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

RAIZ = Path(__file__).resolve().parent.parent
NOMBRES = {
    "orquestador": "Orquestador", "analista": "Analista", "arquitecto": "Arquitecto", "cuestionador": "Cuestionador",
    "comite-voz": "Voz del comité", "comite-presidente": "Presidente del comité", "programador-python": "Programador Python", "probador": "Probador",
    "probador-rendimiento": "Probador de rendimiento", "revisor": "Revisor", "documentador": "Documentador",
    "ingeniero-inverso": "Ingeniero inverso", "experto-bd": "Experto en bases de datos", "disenador-interfaz": "Diseñador de interfaz",
    "disenador-grafico": "Diseñador gráfico", "programador-java": "Programador Java", "programador-oracle": "Programador Oracle",
    "programador-frontend": "Programador frontend", "programador-arduino": "Programador de firmware",
    "programador-power-automate": "Programador Power Automate", "programador-salesforce": "Programador Salesforce",
    "programador-c": "Programador de C heredado", "programador-perl": "Programador Perl", "programador-php": "Programador PHP y MySQL",
}
EVENTOS_ARNES = {"bloquear": "bloqueó", "entrega rechazada": "rechazó una entrega", "circuito cortado": "cortó el circuito",
                 "aviso contrato": "avisó del contrato", "circuito reabierto": "reabrió el circuito"}
FENCE = re.compile(r"```json\s*(.*?)```", re.S)


def nombre(slug: str) -> str:
    return NOMBRES.get(slug, slug or "?")


def leer(ruta: Path) -> list[dict]:
    if not ruta.is_file():
        return []
    filas = []
    for linea in ruta.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        try:
            o = json.loads(linea)
        except ValueError:
            continue
        if isinstance(o, dict) and o.get("fecha"):
            filas.append(o)
    return filas


def fecha_de(texto: str) -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(texto)
    except ValueError:
        return dt.datetime.min


def sin_duplicados(mensajes: list[dict]) -> list[dict]:
    """El guardián global y el del agente pueden anotar lo mismo dos veces: se deja una."""
    vistos: dict[str, dt.datetime] = {}
    salida = []
    for m in mensajes:
        clave = hashlib.sha1(f"{m.get('tipo')}|{m.get('de')}|{m.get('a')}|{m.get('texto', m.get('motivo', ''))}".encode()).hexdigest()
        f = fecha_de(m["fecha"])
        if clave in vistos and (f - vistos[clave]).total_seconds() < 10:
            continue
        vistos[clave] = f
        salida.append(m)
    return salida


def partir(texto: str) -> tuple[str, dict | None]:
    """Separa lo que el agente escribió a mano del bloque json del contrato."""
    objs = FENCE.findall(texto)
    obj = None
    if objs:
        try:
            obj = json.loads(objs[-1])
        except ValueError:
            obj = None
    libre = FENCE.sub("", texto).strip()
    libre = re.sub(r"^\s*(ENCARGO|ENTREGA)\s*$", "", libre, flags=re.M).strip()
    return libre, obj if isinstance(obj, dict) else None


def lista(valor) -> list[str]:
    if isinstance(valor, list):
        return [x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in valor]
    return [str(valor)] if valor not in (None, "", []) else []


def campos(m: dict) -> list[tuple[str, str]]:
    """Lo importante del mensaje, como pares (etiqueta, texto), sacado del contrato; si no hay contrato, el texto tal cual."""
    libre, obj = partir(m.get("texto", ""))
    filas: list[tuple[str, str]] = []
    if libre:
        filas.append(("", libre))
    if obj is None:
        return filas
    orden = [("objetivo", "Objetivo"), ("modo", "Modo"), ("nivel", "Nivel"), ("tarea", "Tarea"), ("canal", "Canal"),
             ("referencia", "Referencia"), ("entradas", "Entradas"), ("autorizado", "Autorizado"), ("entrega_esperada", "Entrega esperada"),
             ("estado", "Estado"), ("resultado", "Resultado"), ("archivos", "Archivos"), ("objeciones", "Objeciones"),
             ("conversaciones_directas", "Conversaciones directas"), ("necesito_del_usuario", "Necesito del usuario"),
             ("siguiente", "Siguiente"), ("acta", "Acta")]
    for clave, etiqueta in orden:
        v = obj.get(clave)
        if v in (None, "", [], {}):
            continue
        if clave == "objeciones":
            for i, o in enumerate(v if isinstance(v, list) else [v], 1):
                filas.append((f"Objeción {i}", json.dumps(o, ensure_ascii=False) if not isinstance(o, str) else o))
        else:
            filas.append((etiqueta, "\n".join(lista(v)) if isinstance(v, list) else str(v)))
    return filas


def titulo(m: dict) -> str:
    if m["tipo"] == "encargo":
        extra = m.get("modo") or ""
        canal = f" · canal {m['canal']} {m.get('referencia', '')} ronda {m.get('ronda', '?')}" if m.get("canal") else ""
        return "encargo" + (f" ({extra})" if extra else "") + canal
    if m["tipo"] == "entrega rechazada":
        return "entrega rechazada por el contrato"
    return "entrega" + (f" ({m['estado']})" if m.get("estado") else "")


def mensajes_de(base: Path, desde: dt.datetime | None, hasta: dt.datetime | None, rol: str | None) -> list[dict]:
    conv = leer(base / "conversaciones.jsonl")
    for m in conv:
        m["origen"] = "chat"
    arnes = []
    for e in leer(base / "guardia.jsonl"):
        d = str(e.get("decision", ""))
        if d in EVENTOS_ARNES and (d != "bloquear" or e.get("motivo")):
            arnes.append({"fecha": e["fecha"], "tipo": "arnés", "de": "arnes", "a": e.get("rol", ""), "origen": "arnes",
                          "texto": f"{EVENTOS_ARNES[d]}: {e.get('motivo') or e.get('objetivo') or ''}".strip(" :"), "rol_afectado": e.get("rol", "")})
    todo = sin_duplicados(sorted(conv + arnes, key=lambda m: fecha_de(m["fecha"])))
    out = []
    for m in todo:
        f = fecha_de(m["fecha"])
        if (desde and f < desde) or (hasta and f > hasta):
            continue
        if rol and rol not in {m.get("de"), m.get("a"), m.get("rol_afectado")}:
            continue
        out.append(m)
    return out


def resumen(msgs: list[dict]) -> list[str]:
    chat = [m for m in msgs if m["origen"] == "chat"]
    pares = Counter((m["de"], m["a"]) for m in chat if m["tipo"] == "encargo")
    rechazos = [m for m in msgs if m["tipo"] in {"entrega rechazada"} or (m["origen"] == "arnes" and "rechaz" in m["texto"])]
    bloqueos = [m for m in msgs if m["origen"] == "arnes" and m["texto"].startswith("bloqueó")]
    directos = [m for m in chat if m["tipo"] == "encargo" and m.get("canal")]
    lineas = [f"- **{len(chat)}** mensajes entre agentes (encargos: {sum(1 for m in chat if m['tipo'] == 'encargo')}; "
              f"entregas: {sum(1 for m in chat if m['tipo'].startswith('entrega'))})."]
    if pares:
        lineas.append("- Quién encargó a quién: " + "; ".join(f"{nombre(a)} → {nombre(b)} ×{n}" for (a, b), n in pares.most_common()) + ".")
    if directos:
        canales = Counter((m["canal"], m.get("referencia", "")) for m in directos)
        lineas.append("- Conversaciones directas por canal: " + "; ".join(f"{c} {r} ×{n}" for (c, r), n in canales.items()) + ".")
    lineas.append(f"- Del arnés: acciones bloqueadas **{len(bloqueos)}**; entregas rechazadas **{len(rechazos)}**.")
    return lineas


def a_markdown(msgs: list[dict], origen: str) -> str:
    f0 = msgs[0]["fecha"][:16].replace("T", " ") if msgs else "—"
    f1 = msgs[-1]["fecha"][:16].replace("T", " ") if msgs else "—"
    sal = ["# Historial de conversaciones entre agentes", "",
           f"- **Generado:** {dt.datetime.now().isoformat(timespec='minutes').replace('T', ' ')}",
           f"- **Periodo:** {f0} → {f1}", f"- **Fuente:** `{origen}`", "",
           "Es un registro para inspeccionar el flujo (quién pidió qué, qué contestó, dónde se atascó), no una fuente de decisiones. "
           "Los secretos están ocultos y los textos largos recortados.", "", "## Resumen", ""]
    sal += resumen(msgs) + ["", "## Conversación", ""]
    dia = ""
    for m in msgs:
        f = fecha_de(m["fecha"])
        if f.date().isoformat() != dia:
            dia = f.date().isoformat()
            sal += [f"### {dia}", ""]
        hora = f.strftime("%H:%M:%S")
        if m["origen"] == "arnes":
            sal += [f"> ⚙ **Arnés** · {hora} · {m['texto']}", ""]
            continue
        sal += [f"**{nombre(m['de'])} → {nombre(m['a'])}** · {hora} · _{titulo(m)}_", ""]
        for etiqueta, texto in campos(m):
            cuerpo = texto.replace("\n", "\n> ")
            sal.append(f"> **{etiqueta}:** {cuerpo}" if etiqueta else f"> {cuerpo}")
            sal.append(">")
        if sal[-1] == ">":
            sal.pop()
        sal.append("")
    if not msgs:
        sal += ["_No hay conversaciones en el periodo. Se anotan cuando un agente encarga algo a otro (.claude/hooks/registro.py)._", ""]
    return "\n".join(sal)


def a_html(msgs: list[dict], origen: str) -> str:
    def esc(s: str) -> str:
        return html.escape(s).replace("\n", "<br>")
    colores = {}
    paleta = ["#2563eb", "#7c3aed", "#059669", "#d97706", "#db2777", "#0891b2", "#4f46e5", "#65a30d", "#dc2626", "#0d9488", "#9333ea", "#475569"]
    cuerpo = []
    dia = ""
    for m in msgs:
        f = fecha_de(m["fecha"])
        if f.date().isoformat() != dia:
            dia = f.date().isoformat()
            cuerpo.append(f'<div class="dia">{dia}</div>')
        if m["origen"] == "arnes":
            cuerpo.append(f'<div class="arnes">⚙ <b>Arnés</b> · {f.strftime("%H:%M:%S")} · {esc(m["texto"])}</div>')
            continue
        de = m["de"]
        colores.setdefault(de, paleta[len(colores) % len(paleta)])
        lado = "der" if de == "orquestador" else "izq"
        filas = "".join((f"<p><b>{esc(e)}:</b> {esc(t)}</p>" if e else f"<p>{esc(t)}</p>") for e, t in campos(m))
        rech = " rechazada" if m["tipo"] == "entrega rechazada" else ""
        cuerpo.append(f'<div class="msg {lado}{rech}" style="--c:{colores[de]}"><div class="cab"><b>{esc(nombre(de))}</b> → {esc(nombre(m["a"]))} '
                      f'<span>{f.strftime("%H:%M:%S")} · {esc(titulo(m))}</span></div>{filas}</div>')
    negrita = re.compile(r"[*]{2}(.*?)[*]{2}")
    res = "".join("<li>" + negrita.sub(r"<b>\1</b>", esc(linea[2:])) + "</li>" for linea in resumen(msgs))
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Historial de conversaciones entre agentes</title>
<style>
:root{{--bg:#f6f7f9;--fg:#1f2937;--card:#fff;--mut:#6b7280;--bor:#e5e7eb}}
@media (prefers-color-scheme:dark){{:root{{--bg:#111827;--fg:#e5e7eb;--card:#1f2937;--mut:#9ca3af;--bor:#374151}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,Segoe UI,sans-serif}}
main{{max-width:860px;margin:0 auto;padding:24px 16px 64px}}
h1{{font-size:1.4rem}} .meta{{color:var(--mut);font-size:.85rem}}
.dia{{text-align:center;color:var(--mut);margin:24px 0 8px;font-size:.8rem}}
.msg{{background:var(--card);border:1px solid var(--bor);border-left:4px solid var(--c);border-radius:10px;padding:10px 14px;margin:10px 0;max-width:88%}}
.msg.der{{margin-left:auto;border-left:1px solid var(--bor);border-right:4px solid var(--c)}}
.msg.rechazada{{outline:2px solid #dc2626}}
.msg p{{margin:.3rem 0;overflow-wrap:anywhere}} .cab{{font-size:.9rem}} .cab span{{color:var(--mut);font-size:.78rem;margin-left:6px}}
.arnes{{color:var(--mut);font-size:.8rem;text-align:center;margin:8px 0;overflow-wrap:anywhere}}
</style></head><body><main>
<h1>Historial de conversaciones entre agentes</h1>
<p class="meta">Fuente: {esc(origen)}. Registro para inspeccionar el flujo; no es una fuente de decisiones. Secretos ocultos, textos largos recortados.</p>
<ul>{res}</ul>
{''.join(cuerpo) or '<p>No hay conversaciones en el periodo.</p>'}
</main></body></html>"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--registro", help="carpeta del registro (por defecto .agentes/registro)")
    ap.add_argument("--desde", help="AAAA-MM-DD o AAAA-MM-DDTHH:MM")
    ap.add_argument("--hasta")
    ap.add_argument("--rol", help="solo mensajes de o para este agente (por ejemplo faseador)")
    ap.add_argument("--salida", help="ruta del .md (por defecto doc/revision/historial-<fecha>.md)")
    ap.add_argument("--sin-html", action="store_true")
    ap.add_argument("--stdout", action="store_true", help="imprime el Markdown y no escribe archivos")
    a = ap.parse_args()
    base = Path(a.registro) if a.registro else RAIZ / ".agentes" / "registro"
    try:
        desde = dt.datetime.fromisoformat(a.desde) if a.desde else None
        hasta = dt.datetime.fromisoformat(a.hasta) if a.hasta else None
    except ValueError:
        print("Fechas con el formato AAAA-MM-DD o AAAA-MM-DDTHH:MM", file=sys.stderr)
        return 2
    msgs = mensajes_de(base, desde, hasta, a.rol)
    md = a_markdown(msgs, str(base / "conversaciones.jsonl"))
    if a.stdout:
        print(md)
        return 0
    salida = Path(a.salida) if a.salida else RAIZ / "doc" / "revision" / f"historial-{dt.datetime.now():%Y-%m-%d-%H%M}.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(md, encoding="utf-8")
    print(f"Escrito {salida} ({len(msgs)} mensajes)")
    if not a.sin_html:
        h = salida.with_suffix(".html")
        h.write_text(a_html(msgs, str(base / "conversaciones.jsonl")), encoding="utf-8")
        print(f"Escrito {h}")
    if not (base / "conversaciones.jsonl").is_file():
        print("Aviso: no existe conversaciones.jsonl; el arnés lo crea con la primera delegación entre agentes.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
