#!/usr/bin/env python3
"""Revisa que el código esté documentado (qué hace y para qué sirve): Javadoc, ApexDoc, docstrings y comentarios PL/SQL.

    python tools/check_documentacion_codigo.py [carpeta o archivos…]     # por defecto, la carpeta actual
    python tools/check_documentacion_codigo.py --git                    # solo los modificados y nuevos según Git

Reglas: .claude/formatos/documentacion-codigo.md. Mira Java, Python, Apex de Salesforce y SQL de Oracle (no firmware ni pruebas).
Es una red heurística: ve lo que falta, no si la explicación es buena (eso lo comprueba el Cuestionador leyendo una muestra).
  ERROR  tipo, clase, función o subprograma sin documentación; método con parámetros o retorno sin @param/@return o Args/Returns;
         paquete PL/SQL sin comentario.
  AVISO  documentación de menos de tres palabras; bloque largo sin ningún comentario; número suelto en una condición.
Python con el módulo ast; Java, Apex y Oracle con expresiones regulares. Solo biblioteca estándar. Sale con 1 si hay errores.
"""
from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path

SALTAR = {".git", ".github", ".claude", ".agentes", "tools", "node_modules", "target", "build", "venv", ".venv", "__pycache__",
          "doc", "graphify-out", "dist", ".idea", ".gradle", "test", "tests"}
TRIVIAL_JAVA = re.compile(r"^(get|set|is|has)[A-Z]\w*$|^(toString|equals|hashCode|main)$")
METODO_JAVA = re.compile(
    r"^\s*(?:@\w+(?:\([^)]*\))?\s*)*((?:public|protected|private|static|final|abstract|synchronized|default)\s+)*"
    r"(?:<[^>]+>\s+)?([\w<>\[\],.? ]+?)\s+(\w+)\s*\(([^)]*)\)\s*(?:throws [\w., ]+)?\s*[{;]\s*$")
TIPO_JAVA = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s*)*(?:(?:public|protected|private|static|final|abstract|sealed|non-sealed)\s+)*"
                       r"(class|interface|enum|record|@interface)\s+(\w+)")
PALABRAS_CONTROL = {"if", "for", "while", "switch", "catch", "return", "new", "else", "try", "throw", "synchronized"}


def archivos(entradas: list[str], git: bool) -> list[Path]:
    if git:
        try:
            r = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
            return [Path(l[3:].strip().split(" -> ")[-1]) for l in r.stdout.splitlines() if l[3:].strip()]
        except (OSError, subprocess.CalledProcessError):
            print("No se pudo leer Git.", file=sys.stderr)
            return []
    salida: list[Path] = []
    for e in entradas or ["."]:
        p = Path(e)
        if p.is_file():
            salida.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and not (set(f.relative_to(p).parts[:-1]) & SALTAR):
                    salida.append(f)
    return salida


def es_prueba(p: Path) -> bool:
    n = p.as_posix().lower()
    return ("/test/" in n or "/tests/" in n or p.name.startswith("test_") or p.name.endswith(("test.java", "tests.java", "_test.py", "it.java"))
            or n.endswith(("test.cls", "tests.cls")))  # en Salesforce las pruebas viven junto a las clases: se distinguen por el nombre


def palabras(texto: str) -> int:
    return len(re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{2,}", texto))


# ---------------------------------------------------------------- Python
def python(ruta: Path, texto: str, errores: list[str], avisos: list[str]) -> None:
    try:
        arbol = ast.parse(texto)
    except SyntaxError as e:
        errores.append(f"{ruta}:{e.lineno}: no se puede analizar ({e.msg})")
        return
    if not ast.get_docstring(arbol):
        errores.append(f"{ruta}:1: el módulo no tiene docstring (qué hace y para qué sirve)")
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        nombre = nodo.name
        donde = f"{ruta}:{nodo.lineno}"
        cuerpo = getattr(nodo, "end_lineno", nodo.lineno) - nodo.lineno + 1
        doc = ast.get_docstring(nodo)
        trivial = isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and (
            nombre.startswith("__") and nombre.endswith("__") or (cuerpo <= 3 and nombre.startswith(("get_", "set_", "is_", "has_"))))
        if not doc:
            if not trivial:
                errores.append(f"{donde}: «{nombre}» sin docstring (qué hace y para qué sirve)")
            continue
        if palabras(doc) < 3:
            avisos.append(f"{donde}: el docstring de «{nombre}» es demasiado corto para explicar qué hace y para qué sirve")
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and not trivial:
            args = [a.arg for a in nodo.args.args + nodo.args.kwonlyargs if a.arg not in {"self", "cls"}]
            devuelve = any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(nodo))
            if args and not re.search(r"(?im)^\s*(args|parameters|par[aá]metros)\s*:|:param ", doc):
                errores.append(f"{donde}: «{nombre}» recibe parámetros y su docstring no los describe (Args:)")
            if devuelve and not re.search(r"(?im)^\s*(returns?|devuelve)\s*:|:returns?:", doc):
                errores.append(f"{donde}: «{nombre}» devuelve un valor y su docstring no lo describe (Returns:)")
            lineas = texto.splitlines()[nodo.lineno: getattr(nodo, "end_lineno", nodo.lineno)]
            if cuerpo > 25 and not any(l.strip().startswith("#") for l in lineas):
                avisos.append(f"{donde}: «{nombre}» tiene {cuerpo} líneas y ningún comentario dentro")
    for n, linea in enumerate(texto.splitlines(), 1):
        if re.match(r"^\s*(if|elif|while)\b.*[<>=!]=?\s*-?\d{2,}\b", linea) and not re.search(r"#", linea):
            avisos.append(f"{ruta}:{n}: número suelto en una condición; dale nombre y di de dónde sale")


# ---------------------------------------------------------------- Java
def java(ruta: Path, texto: str, errores: list[str], avisos: list[str]) -> None:
    lineas = texto.splitlines()

    def doc_previa(i: int) -> str:
        """Javadoc inmediatamente encima de la línea i (saltando anotaciones); '' si no hay."""
        j = i - 1
        while j >= 0 and (lineas[j].strip().startswith("@") or not lineas[j].strip()):
            if not lineas[j].strip() and j < i - 1:
                return ""
            j -= 1
        if j >= 0 and lineas[j].strip().endswith("*/"):
            fin = j
            while j >= 0 and "/**" not in lineas[j]:
                if "/*" in lineas[j] and "/**" not in lineas[j]:
                    return ""
                j -= 1
            return "\n".join(lineas[j: fin + 1]) if j >= 0 else ""
        return ""

    profundidad = 0
    for i, l in enumerate(lineas):
        s = l.strip()
        if s.startswith(("//", "*", "/*", "import ", "package ")):
            continue
        t = TIPO_JAVA.match(l)
        if t and "=" not in l.split("{")[0]:
            if not doc_previa(i):
                errores.append(f"{ruta}:{i + 1}: {t.group(1)} «{t.group(2)}» sin Javadoc (qué es y para qué sirve)")
            elif palabras(doc_previa(i)) < 5:
                avisos.append(f"{ruta}:{i + 1}: el Javadoc de «{t.group(2)}» es demasiado corto")
            continue
        m = METODO_JAVA.match(l)
        if m and m.group(3) not in PALABRAS_CONTROL and not s.startswith(("return", "throw", "new ", "else")) and "=" not in l.split("(")[0]:
            nombre, params, tipo = m.group(3), m.group(4).strip(), (m.group(2) or "").strip()
            if tipo in PALABRAS_CONTROL or not tipo:
                continue
            doc = doc_previa(i)
            es_override = i > 0 and "@Override" in "\n".join(lineas[max(0, i - 3): i + 1])
            if TRIVIAL_JAVA.match(nombre) or (es_override and not doc):
                continue
            if not doc:
                errores.append(f"{ruta}:{i + 1}: método «{nombre}» sin Javadoc (qué hace y para qué sirve)")
                continue
            if params and "@param" not in doc and "{@inheritDoc}" not in doc:
                errores.append(f"{ruta}:{i + 1}: «{nombre}» recibe parámetros y su Javadoc no tiene @param")
            if tipo.split()[-1] != "void" and tipo != "class" and "@return" not in doc and "{@inheritDoc}" not in doc and not nombre[0].isupper():
                errores.append(f"{ruta}:{i + 1}: «{nombre}» devuelve un valor y su Javadoc no tiene @return")
            if palabras(re.sub(r"@\w+.*", "", doc)) < 4:
                avisos.append(f"{ruta}:{i + 1}: el Javadoc de «{nombre}» es demasiado corto para explicar qué hace y para qué sirve")
        if re.match(r"^\s*(if|while)\s*\(.*[<>=!]=?\s*-?\d{3,}\b", l) and "//" not in l:
            avisos.append(f"{ruta}:{i + 1}: número suelto en una condición; dale nombre y di de dónde sale")
    # bloques largos sin comentario
    abierto, inicio, hay = 0, 0, False
    for i, l in enumerate(lineas):
        abierto += l.count("{") - l.count("}")
        if "//" in l or "/*" in l:
            hay = True
        if abierto == 0 and i - inicio > 40:
            if not hay:
                avisos.append(f"{ruta}:{inicio + 1}: bloque de {i - inicio} líneas sin ningún comentario dentro")
        if abierto == 0:
            inicio, hay = i + 1, False


# ---------------------------------------------------------------- Apex (Salesforce)
PROPIO_APEX = re.compile(r"(?i)\b(?:with|without|inherited)\s+sharing\s+|\b(?:global|virtual|override|webservice|testmethod|transient)\s+|@description\s+")  # tras @description va la explicación: cuenta
TRIGGER_APEX = re.compile(r"(?i)^(\s*)trigger\s+(\w+)\s+on\s+\w+\s*\([^)]*\)")


def apex(ruta: Path, texto: str, errores: list[str], avisos: list[str]) -> None:
    """Apex se escribe casi como Java: se quitan sus palabras propias, el trigger se trata como un tipo y se revisa igual."""
    lineas = [TRIGGER_APEX.sub(r"\1class \2", PROPIO_APEX.sub("", l)) for l in texto.splitlines()]
    e: list[str] = []
    v: list[str] = []
    java(ruta, "\n".join(lineas), e, v)
    errores += [x.replace("Javadoc", "ApexDoc") for x in e]
    avisos += [x.replace("Javadoc", "ApexDoc") for x in v]


# ---------------------------------------------------------------- Oracle
def oracle(ruta: Path, texto: str, errores: list[str], avisos: list[str]) -> None:
    lineas = texto.splitlines()
    for i, l in enumerate(lineas):
        m = re.match(r"^\s*(create\s+(?:or\s+replace\s+)?(?:editionable\s+|noneditionable\s+)?(?:package(?:\s+body)?|procedure|function|trigger|view)|"
                     r"procedure|function)\s+([\w.\"]+)", l, re.I)
        if not m:
            continue
        previo = "\n".join(lineas[max(0, i - 12): i])
        interno = "\n".join(lineas[i: i + 6])
        tipo = m.group(1).lower()
        if tipo.startswith("create") and "package body" in tipo:
            if not re.search(r"/\*|--", previo + interno):
                avisos.append(f"{ruta}:{i + 1}: cuerpo de paquete «{m.group(2)}» sin comentario")
            continue
        if not re.search(r"\*/\s*$|^\s*--.*\S", previo, re.M) and not re.search(r"/\*[\s\S]*?\*/", interno):
            errores.append(f"{ruta}:{i + 1}: «{m.group(2)}» sin comentario previo (qué hace y para qué sirve)")
    if re.search(r"(?i)create\s+(or\s+replace\s+)?package\s+(?!body)", texto) and not re.search(r"/\*\*|/\*", texto[:1500]) \
            and not re.search(r"(?m)^\s*--", texto[:600]):
        errores.append(f"{ruta}:1: la especificación del paquete no abre con un comentario (qué agrupa y para qué sirve)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rutas", nargs="*")
    ap.add_argument("--git", action="store_true")
    a = ap.parse_args()
    errores: list[str] = []
    avisos: list[str] = []
    n = 0
    for f in archivos(a.rutas, a.git):
        ext = f.suffix.lower()
        if ext not in {".java", ".py", ".sql", ".pks", ".pkb", ".cls", ".trigger"} or es_prueba(f):
            continue
        try:
            texto = f.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        if ext == ".cls" and re.search(r"(?im)^\s*@istest\b", texto):  # clase de pruebas o de datos de prueba
            continue
        n += 1
        {".py": python, ".java": java, ".cls": apex, ".trigger": apex}.get(ext, oracle)(f, texto, errores, avisos)
    for e in errores:
        print("ERROR  " + e)
    for v in avisos:
        print("AVISO  " + v)
    print(f"{n} archivos revisados · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
