#!/usr/bin/env python3
"""Comprueba (e instala) el estilo corporativo Cencora en una interfaz web.

    py -3 tools/check_estilo.py RUTA [RUTA…]            archivos o carpetas (css, scss, html, jsx, tsx, vue, jsp, ftl)
    py -3 tools/check_estilo.py --instalar DESTINO      copia cencora-theme.css a DESTINO (carpeta de estáticos)
    py -3 tools/check_estilo.py --instalar DESTINO --bootstrap    copia cencora-bootstrap.css (se carga DESPUÉS de bootstrap)
    py -3 tools/check_estilo.py --instalar DESTINO --apex         copia cencora-apex.css (Oracle APEX 26.1, archivo estático de la aplicación)

Errores (hacen fallar): colores fuera de los tokens (hex, rgb, hsl, nombres), fuentes distintas de Arial o fuentes remotas,
esquinas de más de 12 px, página completa que no carga el tema o lo carga antes que Bootstrap, tema Cencora modificado,
aplicación APEX (application.apx de APEXlang) que no carga cencora-apex.css.
Avisos: más de un botón primario, emojis, animaciones, `outline: none`, imágenes sin `alt`, sin `lang` ni `viewport`.

Reglas y componentes: .github/instructions/interfaz-cencora.instructions.md y .agentes/estilo/CENCORA-STYLE-GUIDE.md
Sale con 1 si hay errores. Solo biblioteca estándar.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

RAIZ = Path(__file__).resolve().parents[1]
EXT = {".css", ".scss", ".html", ".htm", ".jsx", ".tsx", ".vue", ".jsp", ".ftl", ".xhtml"}
OMITIR_DIR = {"node_modules", "target", "build", "dist", ".git", ".gradle", "__pycache__", "vendor", "out", ".venv", "venv"}
TEMAS = ("cencora-theme.css", "cencora-bootstrap.css", "cencora-apex.css")
APEX_CSS = "#APP_FILES#css/cencora-apex.css"
COLOR_NOMBRE = {"beige", "ivory", "cornsilk", "wheat", "bisque", "linen", "antiquewhite", "oldlace", "seashell", "tan", "khaki",
                "red", "blue", "green", "black", "white", "orange", "yellow", "pink", "purple", "gray", "grey", "navy", "teal",
                "lime", "maroon", "olive", "aqua", "fuchsia", "silver", "gold", "brown", "cream"}
PROP_COLOR = r"(?:color|background(?:-color)?|border(?:-(?:top|right|bottom|left))?(?:-color)?|fill|stroke|outline(?:-color)?)"
RE_HEX = re.compile(r"[\w-]+\s*:\s*[^;{}]*?(?<![\w&])(#[0-9a-fA-F]{3,8})\b")
RE_FUNC = re.compile(r"(?<![\w-])(rgba?|hsla?)\s*\(", re.I)
RE_NOMBRE = re.compile(rf"(?<![\w-]){PROP_COLOR}\s*:\s*([a-zA-Z]+)\b")
RE_FAMILY = re.compile(r"font-family\s*:\s*([^;}\"]+)", re.I)
RE_RADIO = re.compile(r"border(?:-[a-z]+)*-radius\s*:\s*(\d+(?:\.\d+)?)px", re.I)
RE_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-⛿✀-➿]")
RE_BTN = re.compile(r"class\s*=\s*[\"']([^\"']*)[\"']")


def hash_de(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def carpeta_estilo() -> Path | None:
    for c in (RAIZ / ".agentes" / "estilo", RAIZ / "estilo"):
        if (c / "cencora-theme.css").is_file():
            return c
    return None


def archivos(rutas: list[str]) -> list[Path]:
    out: list[Path] = []
    for r in rutas:
        p = Path(r)
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and (f.suffix.lower() in EXT or f.name == "application.apx") and not (set(f.parts) & OMITIR_DIR):
                    out.append(f)
        else:
            print(f"No existe {r}", file=sys.stderr)
            raise SystemExit(2)
    return out


def revisar(f: Path, estilo: Path | None, err: list[str], avi: list[str]) -> None:
    nombre = f.name.lower()
    if nombre in TEMAS:
        if estilo and (estilo / nombre).is_file() and hash_de(f) != hash_de(estilo / nombre):
            err.append(f"{f}: el tema Cencora está modificado. No se edita: los ajustes de la aplicación van en un CSS propio con variables --cen-*")
        return
    if nombre.endswith(".min.css") or nombre.startswith("bootstrap"):
        return
    if nombre == "application.apx":
        # APEXlang: la capa corporativa se carga a nivel de aplicación, después del tema (oracle-apex.instructions.md).
        try:
            texto = f.read_text(encoding="utf-8-sig")
        except (UnicodeDecodeError, OSError):
            avi.append(f"{f}: no se puede leer como UTF-8")
            return
        if "cencora-apex.css" not in texto:
            err.append(f"{f}: la aplicación APEX no carga cencora-apex.css (css {{ fileUrls: {APEX_CSS} }} en application.apx)")
        return
    try:
        texto = f.read_text(encoding="utf-8-sig")
    except (UnicodeDecodeError, OSError):
        avi.append(f"{f}: no se puede leer como UTF-8")
        return
    pagina = f.suffix.lower() in {".html", ".htm", ".jsp", ".ftl", ".xhtml"}
    for n, linea in enumerate(texto.splitlines(), 1):
        for m in RE_HEX.finditer(linea):
            err.append(f"{f}:{n}: color {m.group(1)} fuera de los tokens (usa var(--cen-*))")
        for m in RE_FUNC.finditer(linea):
            if "var(" not in linea[max(0, m.start() - 8):m.start()]:
                err.append(f"{f}:{n}: color {m.group(1)}() fuera de los tokens (usa var(--cen-*))")
        for m in RE_NOMBRE.finditer(linea):
            if m.group(1).lower() in COLOR_NOMBRE:
                err.append(f"{f}:{n}: color «{m.group(1)}» fuera de los tokens (usa var(--cen-*))")
        for m in RE_FAMILY.finditer(linea):
            v = m.group(1).strip().lower()
            if not ("var(--cen-font)" in v or "var(--bs-body-font-family)" in v or v.startswith(("inherit", "arial"))):
                err.append(f"{f}:{n}: fuente «{m.group(1).strip()}»: solo Arial (var(--cen-font))")
        if re.search(r"@font-face|@import\s+url\([^)]*font|fonts\.(googleapis|gstatic)\.com", linea, re.I):
            err.append(f"{f}:{n}: fuente remota o propia: solo Arial")
        for m in RE_RADIO.finditer(linea):
            if float(m.group(1)) > 12:
                err.append(f"{f}:{n}: esquina de {m.group(1)} px (máximo 12)")
        if "@keyframes" in linea:
            avi.append(f"{f}:{n}: animación: las decorativas están prohibidas")
        if re.search(r"outline\s*:\s*(none|0)\b", linea):
            avi.append(f"{f}:{n}: «outline: none»: el foco tiene que seguir visible (--cen-focus)")
        if pagina and RE_EMOJI.search(linea):
            avi.append(f"{f}:{n}: emoji o símbolo decorativo")
        if pagina and re.search(r"<img\b(?![^>]*\balt\s*=)", linea, re.I):
            avi.append(f"{f}:{n}: <img> sin alt")
    if not pagina:
        return
    if re.search(r"<html\b", texto, re.I) and not re.search(r"id\s*=\s*[\"'](root|app)[\"']", texto):
        enlaces = [m.group(0) for m in re.finditer(r"<link\b[^>]*>", texto, re.I)]
        pos_tema = next((i for i, l in enumerate(enlaces) if "cencora-theme.css" in l or "cencora-bootstrap.css" in l), None)
        pos_bs = next((i for i, l in enumerate(enlaces) if re.search(r"bootstrap(?!.*cencora)", l, re.I) and "cencora" not in l), None)
        if pos_tema is None:
            err.append(f"{f}: la página no carga cencora-theme.css (o cencora-bootstrap.css con Bootstrap)")
        elif pos_bs is not None:
            if "cencora-bootstrap.css" not in enlaces[pos_tema]:
                err.append(f"{f}: con Bootstrap se usa cencora-bootstrap.css, no cencora-theme.css")
            elif pos_tema < pos_bs:
                err.append(f"{f}: cencora-bootstrap.css debe cargarse DESPUÉS de bootstrap")
        elif "cencora-bootstrap.css" in enlaces[pos_tema]:
            err.append(f"{f}: cencora-bootstrap.css sin Bootstrap: usa cencora-theme.css")
        if not re.search(r"<html\b[^>]*\blang\s*=|th:lang|xml:lang", texto, re.I):
            avi.append(f"{f}: <html> sin lang")
        if not re.search(r"name\s*=\s*[\"']viewport[\"']", texto, re.I):
            avi.append(f"{f}: sin meta viewport (responsive)")
    primarios = 0
    for m in RE_BTN.finditer(texto):
        clases = m.group(1).split()
        if "btn-primary" in clases or ("cen-btn" in clases and not any(c.startswith("cen-btn--") for c in clases)):
            primarios += 1
    if primarios > 1:
        avi.append(f"{f}: {primarios} botones primarios (uno por vista; el resto, secundarios)")


def instalar(destino: str, bootstrap: bool, apex: bool = False) -> int:
    estilo = carpeta_estilo()
    if not estilo:
        print("No encuentro .agentes/estilo/ (reinstala el equipo de agentes).", file=sys.stderr)
        return 2
    nombre = "cencora-apex.css" if apex else ("cencora-bootstrap.css" if bootstrap else "cencora-theme.css")
    dst = Path(destino) / nombre
    if dst.exists() and hash_de(dst) != hash_de(estilo / nombre):
        print(f"{dst} ya existe y es distinto: no se sobrescribe. Bórralo a mano si quieres restaurar el original.", file=sys.stderr)
        return 1
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(estilo / nombre, dst)
    carga = ('<link href="…/bootstrap.min.css" rel="stylesheet">\n<link href="…/cencora-bootstrap.css" rel="stylesheet">  <!-- después -->'
             if bootstrap else '<link href="…/cencora-theme.css" rel="stylesheet">')
    if apex:
        carga = ('shared-components/static-files.apx:  file "css/cencora-apex.css" ( mimeType: text/css  charSet: utf-8 )\n'
                 f'application.apx (después del tema, estilo base Vita):  css {{ fileUrls: {APEX_CSS} }}')
    print(f"copiado {dst}\nCárgalo así:\n{carga}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("rutas", nargs="*")
    ap.add_argument("--instalar", metavar="DESTINO")
    ap.add_argument("--bootstrap", action="store_true")
    ap.add_argument("--apex", action="store_true", help="con --instalar: cencora-apex.css para Oracle APEX 26.1")
    a = ap.parse_args()
    if a.instalar:
        return instalar(a.instalar, a.bootstrap, a.apex)
    if not a.rutas:
        ap.error("indica archivos o carpetas, o --instalar DESTINO")
    estilo = carpeta_estilo()
    err, avi = [], []
    fs = archivos(a.rutas)
    for f in fs:
        revisar(f, estilo, err, avi)
    for e in err:
        print("ERROR  " + e)
    for v in avi:
        print("AVISO  " + v)
    print(f"{len(fs)} archivo(s) · {len(err)} error(es) · {len(avi)} aviso(s)")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
