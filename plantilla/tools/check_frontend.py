#!/usr/bin/env python3
"""Comprobación estática de seguridad, accesibilidad y legibilidad del frontend (HTML, JS, TS, JSX, Vue, plantillas).

    python tools/check_frontend.py RUTA [RUTA…]      archivos o carpetas
    python tools/check_frontend.py RUTA --sin-excepciones

Errores (hacen fallar): XSS (eval, innerHTML con datos, javascript:, plantillas sin escapar, dangerouslySetInnerHTML, v-html…),
CSP (scripts y manejadores en línea, política con 'unsafe-*'), EXTERNO (librería de CSS o JS cargada de internet: va en local,
.claude/rules/interfaz-librerias.md), SRI (servicio externo autorizado sin integrity), contenido mixto (http://),
enlaces con target=_blank sin noopener, contraseña en un GET, tokens en localStorage/sessionStorage, secretos escritos,
postMessage con «*» o sin comprobar el origen, Math.random para secretos, secretos en consola, debugger, sandbox de iframe débil.
Avisos: accesibilidad (etiquetas, h1, main, title, tabindex, tablas), CSRF no visible, iframe sin sandbox, alert/confirm,
console.log, var, ==, marcas TODO/FIXME, cookies desde JS, redirecciones con datos.

Excepción justificada, en la misma línea o la anterior:  frontend-ok <REGLA>: motivo   (sale como AVISO y la revisa una persona).
Reglas y razones: .claude/rules/frontend-seguridad.md
Sale con 1 si hay errores. Solo biblioteca estándar.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

EXT = {".html", ".htm", ".xhtml", ".ftl", ".jsp", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".mustache", ".ejs"}
HTML_LIKE = {".html", ".htm", ".xhtml", ".ftl", ".jsp", ".vue", ".mustache", ".ejs"}
OMITIR_DIR = {"node_modules", "target", "build", "dist", ".git", ".gradle", "__pycache__", "vendor", "out", ".venv", "venv", "coverage"}
LOCAL = r"(?:localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0)"
RE_COMENTARIO = re.compile(r"^\s*(//|/\*|\*|<!--|#)")
SENSIBLE = r"(?:token|jwt|passw|secret|auth|session|credential|bearer|apikey|api_key)"
# Decidido por el usuario el 2026-12-07: las librerías de CSS y JS se descargan y se sirven desde el proyecto, nunca de internet.
EN_LOCAL = "descárgala en una versión concreta, anótala y sírvela desde el proyecto (interfaz-librerias.md)"
RE_REMOTO = re.compile(rf"(?:https?:)?//(?!{LOCAL})", re.I)

# (id, regex, solo_html, mensaje, severidad)
LINEAS = [
    ("XSS", r"\beval\s*\(", False, "eval(): ejecuta texto como código", "E"),
    ("XSS", r"\bnew\s+Function\s*\(", False, "new Function(): ejecuta texto como código", "E"),
    ("XSS", r"\b(?:setTimeout|setInterval)\s*\(\s*[\"'`]", False, "setTimeout/setInterval con texto: pasa una función", "E"),
    ("XSS", r"\bdocument\.(?:write|writeln)\s*\(", False, "document.write(): inyecta HTML sin control", "E"),
    ("XSS", r"dangerouslySetInnerHTML|\bv-html\b|\[innerHTML\]|bypassSecurityTrust\w+|createContextualFragment", False,
     "HTML sin sanear (dangerouslySetInnerHTML, v-html, innerHTML de Angular, bypassSecurityTrust, createContextualFragment)", "E"),
    ("XSS", r"th:utext|\|\s*safe\b|autoescape\s+false|\?no_esc|noautoesc|\{\{\{|<%-|<%=", True,
     "plantilla sin escapar (th:utext, |safe, autoescape false, ?no_esc, {{{ }}}, <%- , <%= ): usa la salida escapada", "E"),
    ("XSS", r"[\"'\s(=]javascript\s*:", False, "URL javascript:", "E"),
    ("EXTERNO", rf"(?:\bfrom\s+|(?<!@)\bimport\s*\(?\s*|\bimportScripts\s*\(\s*)[\"'`](?:https?:)?//(?!{LOCAL})", False,
     "módulo o script importado de internet: " + EN_LOCAL, "E"),
    ("EXTERNO", rf"@import\s+(?:url\(\s*)?[\"']?(?:https?:)?//(?!{LOCAL})", False, "hoja de estilo importada de internet: " + EN_LOCAL, "E"),
    ("CSP", r"<[a-zA-Z][^>]*\s(?:th:)?on[a-z]{3,}\s*=", True, "manejador en línea (onclick=…): la CSP lo impide; usa addEventListener en un archivo", "E"),
    ("TOKEN", rf"(?:local|session)Storage\s*\.\s*setItem\s*\(\s*[\"'`][^\"'`]*{SENSIBLE}", False,
     "token o dato de sesión en localStorage/sessionStorage: lo roba cualquier XSS; usa cookie HttpOnly del servidor", "E"),
    ("TOKEN", rf"(?:local|session)Storage\s*\.\s*{SENSIBLE}\w*\s*=", False, "token en localStorage/sessionStorage", "E"),
    ("POSTMSG", r"postMessage\s*\([^)]*,\s*[\"']\*[\"']", False, "postMessage con destino «*»: indica el origen exacto", "E"),
    ("ALEATORIO", rf"Math\.random\s*\(.*{SENSIBLE}|{SENSIBLE}.*Math\.random\s*\(|Math\.random\s*\(.*(?:nonce|csrf|uuid|\bkey\b)", False,
     "Math.random para un secreto: usa crypto.getRandomValues / crypto.randomUUID", "E"),
    ("LOG", rf"console\.\w+\s*\([^)]*{SENSIBLE}", False, "dato sensible en la consola", "E"),
    ("DEBUG", r"^\s*debugger\s*;?\s*$", False, "debugger olvidado", "E"),
    ("MIXTO", rf"(?:fetch|axios(?:\.\w+)?|\.open|XMLHttpRequest)\s*\(\s*[\"'`](?:http://(?!{LOCAL})|ws://(?!{LOCAL}))", False,
     "petición sin cifrar (http:// o ws://): usa https:// o wss://", "E"),
    ("MIXTO", rf"new\s+WebSocket\s*\(\s*[\"'`]ws://(?!{LOCAL})", False, "WebSocket sin cifrar: usa wss://", "E"),
    ("DOMINIO", r"document\.domain\s*=", False, "document.domain: debilita el aislamiento entre orígenes", "E"),
    ("COOKIE", r"document\.cookie\s*=", False, "cookie escrita desde JS (no puede ser HttpOnly): que la ponga el servidor", "A"),
    ("REDIR", r"(?:window\.)?location(?:\.href)?\s*=\s*(?![\"'`])", False, "redirección con un valor variable: comprueba que sea una ruta propia (redirección abierta)", "A"),
    ("VENTANA", r"window\.open\s*\((?![^)]*noopener)", False, "window.open sin noopener", "A"),
    ("CORS", r"credentials\s*:\s*[\"']include[\"']|mode\s*:\s*[\"']no-cors[\"']", False, "credenciales entre orígenes o no-cors: confirma que el servidor lo exige", "A"),
    ("UX", r"(?<![\w.])(?:alert|confirm|prompt)\s*\(", False, "alert/confirm/prompt: usa un diálogo o mensaje de la interfaz", "A"),
    ("LEGIBLE", r"console\.(?:log|debug)\s*\(", False, "console.log: quítalo antes de entregar", "A"),
    ("LEGIBLE", r"(?<![\w$.])var\s+[\w$]", False, "var: usa const o let", "A"),
    ("LEGIBLE", r"[^=!<>]==(?!=)\s*(?!null\b)", False, "== en lugar de ===", "A"),
    ("LEGIBLE", r"\b(?:TODO|FIXME|HACK|XXX)\b", False, "marca de trabajo sin hacer", "A"),
]
SECRETOS = [
    re.compile(r"(?i)(?:api[_-]?key|secret|passw(?:or)?d|client[_-]?secret|auth[_-]?token|access[_-]?token)\s*[:=]\s*[\"'`]([^\"'`\s]{8,})[\"'`]"),
    re.compile(r"\bBearer\s+[A-Za-z0-9\-_]{16,}\.[A-Za-z0-9\-_]{8,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----"),
]
PLACEHOLDER = re.compile(r"(?i)process\.env|import\.meta\.env|\$\{|\{\{|<[a-z_ -]+>|your[-_ ]|example|placeholder|xxxx|\*{4,}|getenv")
RE_INNER = re.compile(r"\.(?:innerHTML|outerHTML)\s*\+?=\s*(.*)")
RE_ADJ = re.compile(r"insertAdjacentHTML\s*\(\s*[^,]+,\s*(.*)\)")
RE_JQHTML = re.compile(r"\.html\s*\(\s*(.+)\)")
RE_LITERAL = re.compile(r"^\s*(?:\"[^\"$+]*\"|'[^'$+]*'|`[^`$]*`)\s*[;)]*\s*$")
RE_ATTR = lambda n: re.compile(rf"(?<![\w:-]){n}\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.I)


def attr(tag: str, nombre: str) -> str | None:
    m = RE_ATTR(nombre).search(tag)
    return None if not m else (m.group(1) or m.group(2) or m.group(3) or "")


def tiene(tag: str, nombre: str) -> bool:
    return re.search(rf"(?<![\w:-]){nombre}\b", tag, re.I) is not None


def archivos(rutas: list[str]) -> list[Path]:
    out: list[Path] = []
    for r in rutas:
        p = Path(r)
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and f.suffix.lower() in EXT and not f.name.endswith((".min.js", ".map")) and not (set(f.parts) & OMITIR_DIR):
                    out.append(f)
        else:
            print(f"No existe {r}", file=sys.stderr)
            raise SystemExit(2)
    return out


class Informe:
    def __init__(self, sin_excepciones: bool) -> None:
        self.err: list[str] = []
        self.avi: list[str] = []
        self.sin_excepciones = sin_excepciones

    def poner(self, f: Path, lineas: list[str], n: int, regla: str, msg: str, sev: str) -> bool:
        """Anota el hallazgo. Devuelve True si lleva una excepción justificada (frontend-ok)."""
        contexto = " ".join(lineas[max(0, n - 2):n])
        if not self.sin_excepciones and re.search(rf"frontend-ok\s+{regla}\s*:\s*\S", contexto):
            self.avi.append(f"{f}:{n}: [{regla}] excepción justificada, revisar: {msg}")
            return True
        elif sev == "E":
            self.err.append(f"{f}:{n}: [{regla}] {msg}")
        else:
            self.avi.append(f"{f}:{n}: [{regla}] {msg}")
        return False


def revisar(f: Path, inf: Informe) -> None:
    try:
        texto = f.read_text(encoding="utf-8-sig")
    except (UnicodeDecodeError, OSError):
        inf.avi.append(f"{f}: no se puede leer como UTF-8")
        return
    ext = f.suffix.lower()
    html = ext in HTML_LIKE
    lineas = texto.splitlines()
    linea_de = lambda pos: texto.count("\n", 0, pos) + 1

    for n, linea in enumerate(lineas, 1):
        if RE_COMENTARIO.match(linea):
            continue
        for regla, rx, solo_html, msg, sev in LINEAS:
            if solo_html and not html:
                continue
            if re.search(rx, linea):
                inf.poner(f, lineas, n, regla, msg, sev)
        for rx in SECRETOS:
            m = rx.search(linea)
            if m and not PLACEHOLDER.search(m.group(0)):
                inf.poner(f, lineas, n, "SECRETO", "secreto escrito en el código: va en el servidor o en la configuración, nunca en el cliente", "E")
                break
        for m in RE_INNER.finditer(linea):
            if not RE_LITERAL.match(m.group(1)):
                inf.poner(f, lineas, n, "XSS", "innerHTML/outerHTML con datos variables: usa textContent o crea nodos; si necesitas HTML, sanéalo (DOMPurify)", "E")
        for m in RE_ADJ.finditer(linea):
            if not RE_LITERAL.match(m.group(1)):
                inf.poner(f, lineas, n, "XSS", "insertAdjacentHTML con datos variables", "E")
        for m in RE_JQHTML.finditer(linea):
            if not RE_LITERAL.match(m.group(1)):
                inf.poner(f, lineas, n, "XSS", ".html() con datos variables: usa .text()", "E")

    if re.search(r"addEventListener\s*\(\s*[\"']message[\"']|onmessage\s*=", texto) and not re.search(r"\.origin\b", texto):
        inf.poner(f, lineas, linea_de(re.search(r"addEventListener\s*\(\s*[\"']message[\"']|onmessage\s*=", texto).start()), "POSTMSG",
                  "escucha mensajes sin comprobar event.origin", "E")

    if not html:
        return

    # --- etiquetas ---
    for m in re.finditer(r"<script\b([^>]*)>(.*?)</script\s*>", texto, re.I | re.S):
        a, cuerpo, n = m.group(1), m.group(2), linea_de(m.start())
        src = attr(a, "src")
        tipo = (attr(a, "type") or "").lower()
        if src is None and cuerpo.strip() and not any(t in tipo for t in ("json", "importmap", "template", "text/x-")):
            inf.poner(f, lineas, n, "CSP", "script en línea: la CSP lo impide; muévelo a un archivo (y pasa los datos como JSON o atributos data-)", "E")
        if src:
            if re.match(r"http://", src, re.I) and not re.match(rf"http://{LOCAL}", src, re.I):
                inf.poner(f, lineas, n, "MIXTO", f"script por http:// ({src})", "E")
            if RE_REMOTO.match(src):
                # Solo un servicio que no se puede descargar lleva excepción; entonces se le sigue pidiendo SRI.
                if inf.poner(f, lineas, n, "EXTERNO", f"script cargado de internet ({src}): {EN_LOCAL}", "E"):
                    if not tiene(a, "integrity"):
                        inf.poner(f, lineas, n, "SRI", f"script externo sin integrity (SRI): {src}", "E")
                    elif not tiene(a, "crossorigin"):
                        inf.poner(f, lineas, n, "SRI", f"script externo con integrity pero sin crossorigin: {src}", "A")
    for m in re.finditer(r"<link\b([^>]*)>", texto, re.I):
        a, n = m.group(1), linea_de(m.start())
        href = attr(a, "href") or ""
        if re.search(r"stylesheet", attr(a, "rel") or "", re.I):
            if re.match(r"http://", href, re.I) and not re.match(rf"http://{LOCAL}", href, re.I):
                inf.poner(f, lineas, n, "MIXTO", f"hoja de estilo por http:// ({href})", "E")
            if RE_REMOTO.match(href):
                if inf.poner(f, lineas, n, "EXTERNO", f"hoja de estilo cargada de internet ({href}): {EN_LOCAL}", "E") and not tiene(a, "integrity"):
                    inf.poner(f, lineas, n, "SRI", f"hoja de estilo externa sin integrity (SRI): {href}", "E")
    for m in re.finditer(r"<a\b([^>]*)>", texto, re.I):
        a, n = m.group(1), linea_de(m.start())
        if (attr(a, "target") or "").lower() == "_blank" and not re.search(r"noopener|noreferrer", attr(a, "rel") or "", re.I):
            inf.poner(f, lineas, n, "ENLACE", 'target="_blank" sin rel="noopener noreferrer"', "E")
        h = attr(a, "href") or ""
        if re.match(r"http://", h, re.I) and not re.match(rf"http://{LOCAL}", h, re.I):
            inf.poner(f, lineas, n, "MIXTO", f"enlace por http:// ({h})", "A")
    for m in re.finditer(r"<iframe\b([^>]*)>", texto, re.I):
        a, n = m.group(1), linea_de(m.start())
        sb = attr(a, "sandbox")
        if sb is None and not tiene(a, "sandbox"):
            inf.poner(f, lineas, n, "IFRAME", "iframe sin sandbox", "A")
        elif sb and "allow-scripts" in sb and "allow-same-origin" in sb:
            inf.poner(f, lineas, n, "IFRAME", "sandbox con allow-scripts y allow-same-origin a la vez: anula el aislamiento", "E")
        if attr(a, "title") is None:
            inf.poner(f, lineas, n, "A11Y", "iframe sin title", "A")
        if re.match(r"http://", attr(a, "src") or "", re.I):
            inf.poner(f, lineas, n, "MIXTO", "iframe por http://", "E")
    for m in re.finditer(r"<form\b([^>]*)>(.*?)</form\s*>", texto, re.I | re.S):
        a, cuerpo, n = m.group(1), m.group(2), linea_de(m.start())
        metodo = (attr(a, "method") or "get").lower()
        if re.match(r"http://", attr(a, "action") or "", re.I):
            inf.poner(f, lineas, n, "MIXTO", "formulario que envía por http://", "E")
        if metodo == "get" and re.search(r"type\s*=\s*[\"']?password", cuerpo, re.I):
            inf.poner(f, lineas, n, "FORM", "contraseña en un formulario GET: acaba en la URL y en los registros", "E")
        if metodo == "post" and not re.search(r"csrf|xsrf|th:action|@csrf|_token", texto, re.I):
            inf.poner(f, lineas, n, "CSRF", "formulario POST sin token CSRF visible: confirma que el framework lo añade", "A")
    campos = [(m.start(), m.group(0)) for m in re.finditer(r"<(?:input|select|textarea)\b[^>]*>", texto, re.I)]
    etiquetas = [(m.start(), m.end()) for m in re.finditer(r"<label\b[^>]*>.*?</label\s*>", texto, re.I | re.S)]
    para = set(re.findall(r"<label\b[^>]*\sfor\s*=\s*[\"']([^\"']+)[\"']", texto, re.I))
    for pos, tag in campos:
        tipo = (attr(tag, "type") or "text").lower()
        n = linea_de(pos)
        if tipo == "password" and attr(tag, "autocomplete") is None:
            inf.poner(f, lineas, n, "FORM", "campo de contraseña sin autocomplete (current-password o new-password)", "A")
        if tipo in {"hidden", "submit", "button", "reset", "image"}:
            continue
        idv = attr(tag, "id")
        if (idv and idv in para) or tiene(tag, "aria-label") or tiene(tag, "aria-labelledby") or tiene(tag, "title") \
                or any(a <= pos <= b for a, b in etiquetas) or re.search(r"th:field|v-model|formControlName", tag):
            continue
        inf.poner(f, lineas, n, "A11Y", "campo sin etiqueta asociada (label for, aria-label o dentro de <label>)", "A")
    for m in re.finditer(r"<meta\b[^>]*http-equiv\s*=\s*[\"']Content-Security-Policy[\"'][^>]*>", texto, re.I):
        if re.search(r"unsafe-(inline|eval)|(?<=[\s;])\*(?=[\s;\"'])", m.group(0)):
            inf.poner(f, lineas, linea_de(m.start()), "CSP", "política CSP con 'unsafe-inline', 'unsafe-eval' o «*»", "E")
    for m in re.finditer(r"\stabindex\s*=\s*[\"']?([1-9]\d*)", texto, re.I):
        inf.poner(f, lineas, linea_de(m.start()), "A11Y", "tabindex positivo: rompe el orden natural de tabulación", "A")
    for m in re.finditer(r"<(center|font|marquee|blink|big|strike)\b", texto, re.I):
        inf.poner(f, lineas, linea_de(m.start()), "LEGIBLE", f"etiqueta <{m.group(1)}> obsoleta: usa CSS", "A")
    for m in re.finditer(r"<table\b.*?</table\s*>", texto, re.I | re.S):
        if not re.search(r"<th\b", m.group(0), re.I):
            inf.poner(f, lineas, linea_de(m.start()), "A11Y", "tabla sin <th>", "A")

    # --- página completa ---
    if re.search(r"<html\b", texto, re.I) and not re.search(r"id\s*=\s*[\"'](root|app)[\"']", texto):
        if not re.search(r"<title\b[^>]*>\s*\S", texto, re.I) and not re.search(r"th:text|<title\b[^>]*th:", texto, re.I):
            inf.poner(f, lineas, 1, "A11Y", "página sin <title>", "A")
        if not re.search(r"<main\b|role\s*=\s*[\"']main[\"']", texto, re.I):
            inf.poner(f, lineas, 1, "A11Y", "página sin <main>", "A")
        if len(re.findall(r"<h1\b", texto, re.I)) > 1:
            inf.poner(f, lineas, 1, "A11Y", "más de un <h1>", "A")
        if not re.search(r"Content-Security-Policy", texto, re.I):
            inf.poner(f, lineas, 1, "CSP", "sin CSP en la página: debe mandarla el servidor como cabecera (confirma que existe)", "A")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("rutas", nargs="+")
    ap.add_argument("--sin-excepciones", action="store_true", help="ignora los comentarios «frontend-ok»")
    a = ap.parse_args()
    inf = Informe(a.sin_excepciones)
    fs = archivos(a.rutas)
    for f in fs:
        revisar(f, inf)
    for e in inf.err:
        print("ERROR  " + e)
    for v in inf.avi:
        print("AVISO  " + v)
    print(f"{len(fs)} archivo(s) · {len(inf.err)} error(es) · {len(inf.avi)} aviso(s)")
    return 1 if inf.err else 0


if __name__ == "__main__":
    sys.exit(main())
