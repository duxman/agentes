#!/usr/bin/env python3
"""Mide el gasto de tokens de Claude Code por modelo y por agente, leyendo los registros de sesión.

Claude Code guarda cada sesión en ~/.claude/projects/<proyecto>/*.jsonl (y las de los subagentes en
subcarpetas). Este script suma el uso (entrada, caché y salida) sin llamar a nadie. Solo biblioteca estándar.

Uso:
    py -3 tools/medir_tokens.py                    # proyecto actual, todas las sesiones
    py -3 tools/medir_tokens.py --dias 7           # solo la última semana
    py -3 tools/medir_tokens.py --ultima           # solo la sesión más reciente
    py -3 tools/medir_tokens.py --ruta C:\\ruta    # carpeta de registros concreta
    py -3 tools/medir_tokens.py --json
El agente de cada subagente se deduce del encargo («para»: rol) o de su archivo; si no se puede, sale «subagente».
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

ROLES = ("analista-funcional", "disenador-interfaz", "experto-bd", "ingeniero-diseno", "ingeniero-inverso", "faseador", "probador-funcional", "documentador",
         "programador-java", "programador-python", "programador-arduino", "programador-oracle", "programador-frontend", "programador-power-automate",
         "comite-voz", "comite-presidente", "cuestionador-tecnico", "orquestador")
CAMPOS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def carpeta_registros(proyecto: Path) -> Path:
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(proyecto.resolve()))
    raiz = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    return raiz / slug


def parecidas(base: Path) -> list[Path]:
    """Carpetas de registros cuyo nombre se parece al del proyecto (por si Claude Code las guardó con otro nombre)."""
    raiz = base.parent
    clave = base.name.split("-")[-1].lower() if base.name else ""
    if not raiz.is_dir() or not clave:
        return []
    return sorted(c for c in raiz.iterdir() if c.is_dir() and clave in c.name.lower())[:5]


def texto(msg: object) -> str:
    c = msg.get("content") if isinstance(msg, dict) else None
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    return ""


def rol_de(ruta: Path, primera: str) -> str:
    m = re.search(r'"para"\s*:\s*"([a-z\-]+)"', primera)
    if m and m.group(1) in ROLES:
        return m.group(1)
    for r in ROLES:
        if r in ruta.name or f"Eres el {r.replace('-', ' ')}".lower() in primera.lower():
            return r
    m = re.search(r"Eres el (?:Programador|Analista|Ingeniero|Probador|Cuestionador|Documentador|Faseador|Orquestador)[^\.\n]{0,40}", primera)
    if m:
        txt = m.group(0).lower()
        for r in ROLES:
            if r.replace("-", " ") in txt or r.split("-")[0] in txt and r.split("-")[-1] in txt:
                return r
    return "subagente"


def leer(ruta: Path) -> tuple[dict[str, dict[str, int]], str]:
    """Devuelve {modelo: sumas} y la primera petición de la sesión, sin repetir mensajes."""
    vistos: set[str] = set()
    por_modelo: dict[str, dict[str, int]] = defaultdict(lambda: dict.fromkeys(CAMPOS, 0) | {"mensajes": 0})
    primera = ""
    for linea in ruta.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        try:
            o = json.loads(linea)
        except ValueError:
            continue
        msg = o.get("message") if isinstance(o, dict) else None
        if not isinstance(msg, dict):
            continue
        if not primera and o.get("type") == "user":
            primera = texto(msg)[:2000]
        uso = msg.get("usage")
        if o.get("type") != "assistant" or not isinstance(uso, dict):
            continue
        clave = msg.get("id") or o.get("uuid") or ""
        if clave and clave in vistos:
            continue
        vistos.add(clave)
        m = por_modelo[str(msg.get("model", "?"))]
        for c in CAMPOS:
            m[c] += int(uso.get(c) or 0)
        m["mensajes"] += 1
    return por_modelo, primera


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--proyecto", default=".", help="raíz del proyecto (por defecto, la actual)")
    ap.add_argument("--ruta", help="carpeta de registros de Claude Code, si no es la deducida")
    ap.add_argument("--dias", type=float, help="solo sesiones de los últimos N días")
    ap.add_argument("--ultima", action="store_true", help="solo la sesión más reciente (con sus subagentes)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    base = Path(a.ruta) if a.ruta else carpeta_registros(Path(a.proyecto))
    if not base.is_dir():
        print(f"No hay registros en {base}. Usa --ruta con la carpeta de ~/.claude/projects/.", file=sys.stderr)
        for c in parecidas(base):
            print(f"  ¿Será esta? {c}", file=sys.stderr)
        return 1
    archivos = sorted(base.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    if a.dias:
        limite = time.time() - a.dias * 86400
        archivos = [p for p in archivos if p.stat().st_mtime >= limite]
    if a.ultima and archivos:
        principales = [p for p in archivos if p.parent == base]
        ult = principales[-1] if principales else archivos[-1]
        archivos = [p for p in archivos if p == ult or ult.stem in p.parts]
    if not archivos:
        print("No hay sesiones en ese periodo.", file=sys.stderr)
        return 1
    por_agente: dict[str, dict[str, int]] = defaultdict(lambda: dict.fromkeys(CAMPOS, 0) | {"mensajes": 0})
    por_modelo: dict[str, dict[str, int]] = defaultdict(lambda: dict.fromkeys(CAMPOS, 0) | {"mensajes": 0})
    for p in archivos:
        modelos, primera = leer(p)
        sub = p.parent != base or p.name.startswith("agent-")
        agente = rol_de(p, primera) if sub else "orquestador (sesión)"
        for mod, s in modelos.items():
            for destino, k in ((por_agente, agente), (por_modelo, mod)):
                for c in s:
                    destino[k][c] += s[c]
    salida = {"sesiones": len(archivos), "por_agente": por_agente, "por_modelo": por_modelo}
    if a.json:
        print(json.dumps(salida, indent=2, ensure_ascii=False))
        return 0

    def tabla(titulo: str, datos: dict[str, dict[str, int]]) -> None:
        print(f"\n{titulo}")
        print(f"{'':32}{'entrada':>12}{'cach.escr.':>12}{'cach.lect.':>12}{'salida':>12}{'mensajes':>10}")
        for k, s in sorted(datos.items(), key=lambda kv: -sum(kv[1][c] for c in CAMPOS)):
            print(f"{k[:31]:32}{s['input_tokens']:>12,}{s['cache_creation_input_tokens']:>12,}"
                  f"{s['cache_read_input_tokens']:>12,}{s['output_tokens']:>12,}{s['mensajes']:>10,}")

    print(f"Registros leídos: {len(archivos)} archivos en {base}")
    tabla("Por agente", por_agente)
    tabla("Por modelo", por_modelo)
    print("\nLa lectura de caché cuesta una fracción de la entrada normal; la salida es lo más caro por token.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
