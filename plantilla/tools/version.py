#!/usr/bin/env python3
"""Versión y fecha del producto en todos los sitios donde el proyecto las declara.

Estándar genérico, para firmware y programas: versión SemVer 2.0.0 (MAJOR.MINOR.PATCH, con
etiqueta opcional -beta.1), fecha ISO 8601 (AAAA-MM-DD) y CHANGELOG con una entrada por versión.

El proyecto declara sus sitios en .agentes/version.json (lo escribe el usuario):

    {
      "changelog": "CHANGELOG.md",
      "sitios": [
        {"archivo": "pyproject.toml", "version": "(^version\\\\s*=\\\\s*\\"?)([^\\"\\\\s]+)"},
        {"archivo": "config/release.json", "version": "(\\"version\\"\\\\s*:\\\\s*\\")([^\\"]+)", "fecha": "(\\"buildDate\\"\\\\s*:\\\\s*\\")(\\\\d{4}-\\\\d{2}-\\\\d{2})"}
      ]
    }

Cada expresión tiene dos grupos: lo que precede (se conserva) y el valor (se sustituye). Si hay
varias coincidencias en un archivo, todas se actualizan y todas deben coincidir entre sí.

    python tools/version.py                  # simulación: siguiente PATCH y fecha de hoy
    python tools/version.py --nivel minor    # sube MINOR (o major, patch)
    python tools/version.py --set 2.0.0      # versión explícita
    python tools/version.py --write          # aplica
    python tools/version.py --check          # coherencia entre sitios y CHANGELOG (para CI)

Solo biblioteca estándar. No escribe el CHANGELOG: avisa si falta la entrada.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import re
import sys
from pathlib import Path

SEMVER = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?")


def siguiente(actual: str, nivel: str) -> str:
    m = SEMVER.fullmatch(actual)
    if not m:
        raise SystemExit(f"No entiendo la versión «{actual}». Usa --set.")
    mayor, menor, parche, etiqueta = int(m[1]), int(m[2]), int(m[3]), m[4]
    if etiqueta and nivel == "patch":  # beta2 -> beta3; beta.1 -> beta.2; beta -> beta.1
        n = re.search(r"(\d+)$", etiqueta)
        if n:
            nueva = etiqueta[: n.start()] + str(int(n[1]) + 1)
        else:
            nueva = etiqueta + ".1"
        return f"{mayor}.{menor}.{parche}-{nueva}"
    if nivel == "major":
        return f"{mayor + 1}.0.0"
    if nivel == "minor":
        return f"{mayor}.{menor + 1}.0"
    return f"{mayor}.{menor}.{parche + 1}"


def cargar(raiz: Path) -> dict:
    ruta = raiz / ".agentes" / "version.json"
    if not ruta.is_file():
        raise SystemExit(f"Falta {ruta}: el proyecto debe declarar sus sitios de versión (ver la cabecera de este script).")
    try:
        cfg = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SystemExit(f"{ruta} no es JSON válido: {e}")
    if not isinstance(cfg.get("sitios"), list) or not cfg["sitios"]:
        raise SystemExit(f"{ruta}: «sitios» debe ser una lista con al menos un sitio")
    for s in cfg["sitios"]:
        if not isinstance(s, dict) or not s.get("archivo") or not s.get("version"):
            raise SystemExit(f"{ruta}: cada sitio necesita «archivo» y «version»")
        for clave in ("version", "fecha"):
            if s.get(clave):
                try:
                    if re.compile(s[clave]).groups != 2:
                        raise SystemExit(f"{ruta}: «{clave}» de {s['archivo']} debe tener exactamente dos grupos")
                except re.error as e:
                    raise SystemExit(f"{ruta}: expresión inválida en {s['archivo']}: {e}")
    return cfg


def mostrar_diff(ruta: Path, antes: str, despues: str) -> None:
    print("\n".join(difflib.unified_diff(antes.splitlines(), despues.splitlines(), f"{ruta} (actual)", f"{ruta} (nuevo)", lineterm="", n=0)))


def hay_entrada(texto: str, version: str) -> bool:
    return any(l.startswith("## ") and version in l for l in texto.splitlines())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--set", dest="version", help="versión exacta en vez de autoincrementar")
    ap.add_argument("--nivel", choices=["major", "minor", "patch"], default="patch")
    ap.add_argument("--date", help="AAAA-MM-DD (por defecto, hoy)")
    ap.add_argument("--write", action="store_true", help="aplica los cambios")
    ap.add_argument("--check", action="store_true", help="solo comprueba coherencia")
    a = ap.parse_args()
    cfg = cargar(a.root)

    textos: dict[Path, str] = {}
    versiones: list[tuple[str, str]] = []
    fechas: list[tuple[str, str]] = []
    for s in cfg["sitios"]:
        ruta = a.root / s["archivo"]
        if not ruta.is_file():
            print(f"Falta {ruta}", file=sys.stderr)
            return 2
        try:
            textos[ruta] = ruta.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(f"{ruta} no es UTF-8", file=sys.stderr)
            return 2
        v = [m[2] for m in re.finditer(s["version"], textos[ruta], re.M)]
        if not v:
            print(f"No encuentro la versión en {s['archivo']}", file=sys.stderr)
            return 2
        versiones += [(s["archivo"], x) for x in v]
        if s.get("fecha"):
            f = [m[2] for m in re.finditer(s["fecha"], textos[ruta], re.M)]
            if not f:
                print(f"No encuentro la fecha en {s['archivo']}", file=sys.stderr)
                return 2
            fechas += [(s["archivo"], x) for x in f]

    problemas = []
    distintas = sorted({v for _, v in versiones})
    if len(distintas) > 1:
        problemas.append("versiones distintas entre sitios: " + ", ".join(f"{ar}={v}" for ar, v in versiones))
    if len({d for _, d in fechas}) > 1:
        problemas.append("fechas distintas entre sitios: " + ", ".join(f"{ar}={d}" for ar, d in fechas))
    for ar, v in versiones:
        if not SEMVER.fullmatch(v):
            problemas.append(f"{ar}: «{v}» no es SemVer (MAJOR.MINOR.PATCH)")
    actual = versiones[0][1]
    fecha_actual = fechas[0][1] if fechas else ""
    changelog = a.root / cfg.get("changelog", "CHANGELOG.md")
    texto_cl = changelog.read_text(encoding="utf-8") if changelog.is_file() else None

    if a.check:
        if texto_cl is None:
            problemas.append(f"no existe {changelog.name}")
        elif not hay_entrada(texto_cl, actual):
            problemas.append(f"{changelog.name} no tiene entrada para {actual}")
        for p in problemas:
            print("DESFASE  " + p)
        print("coherente" if not problemas else f"{len(problemas)} problema(s)")
        return 1 if problemas else 0

    if problemas and not a.version:
        for p in problemas:
            print("AVISO  " + p, file=sys.stderr)
        print("Hay desfase previo: indica la versión con --set.", file=sys.stderr)
        return 1
    nueva = a.version or siguiente(actual, a.nivel)
    if not SEMVER.fullmatch(nueva):
        print(f"«{nueva}» no es SemVer", file=sys.stderr)
        return 2
    fecha = a.date or dt.date.today().isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
        print("La fecha debe ser AAAA-MM-DD", file=sys.stderr)
        return 2
    print(f"versión  {actual} -> {nueva}\nfecha    {fecha_actual or '(sin sitio de fecha)'} -> {fecha}\n")

    for s in cfg["sitios"]:
        ruta = a.root / s["archivo"]
        antes = textos[ruta]
        despues = re.sub(s["version"], lambda m: m[1] + nueva, antes, flags=re.M)
        if s.get("fecha"):
            despues = re.sub(s["fecha"], lambda m: m[1] + fecha, despues, flags=re.M)
        textos[ruta] = despues
        if despues != antes:
            mostrar_diff(ruta, antes, despues)
            if a.write:
                ruta.write_text(despues, encoding="utf-8")
    if texto_cl is None or not hay_entrada(texto_cl, nueva):
        print(f"\nPENDIENTE  {changelog.name} no tiene entrada para {nueva}: añádela (## [{nueva}] - {fecha}).")
    print("\nescrito" if a.write else "\nsimulación: nada escrito (usa --write)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
