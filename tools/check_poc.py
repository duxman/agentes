#!/usr/bin/env python3
"""Valida la ficha de una prueba de concepto (modo PoC) y los archivos que lista.

    py -3 tools/check_poc.py doc/poc/visor-pedidos.md
    py -3 tools/check_poc.py doc/poc/visor-pedidos.md --raiz <carpeta>      # rutas de «Archivos» relativas a otra carpeta
    py -3 tools/check_poc.py doc/poc/x.md --max-archivos 15 --max-lineas 1500 --hoy 2026-11-21

Reglas: .github/instructions/poc.instructions.md («La ficha de PoC»).
  ERROR  falta un campo o está sin rellenar · tecnología que no es Java, Python, Power Automate, HTML+JSON o APEX · fecha de caducidad no válida · datos que no son ficticios,
         anonimizados o de prueba (los reales no se admiten) · seguridad que no es L1, L2 o L3 · estado desconocido ·
         ficha cerrada sin decisión (tirar, repetir o promover) · bloque <script type="application/json"> de un HTML
         que no es JSON válido (normalmente, un «</script>» sin escapar)
  AVISO  PoC caducada · más archivos o líneas que el límite · archivo de la lista que no existe o sin la marca «PoC»
         en su cabecera (los .json y los .apx quedan exentos) · algo que parece un dato real (correo de un dominio no ficticio,
         DNI o NIE válido, IBAN español) · ayudante desconocido · ficha abierta sin archivos
Solo biblioteca estándar. Códigos: 0 correcto (puede haber avisos) · 1 errores · 2 uso.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

# Campos de la ficha: nombre normalizado (sin tildes, minúsculas) → nombre que se muestra.
OBLIGATORIOS = {"pregunta": "Pregunta", "exito": "Éxito", "caduca": "Caduca", "datos": "Datos",
                "seguridad": "Seguridad", "tecnologia": "Tecnología", "estado": "Estado"}
OPCIONALES = {"ayudantes": "Ayudantes", "decision": "Decisión"}
DATOS_VALIDOS = {"ficticios", "anonimizados", "de prueba"}
AYUDANTES_VALIDOS = {"ninguno", "probador", "cuestionador"}
DECISIONES = {"tirar", "repetir", "promover"}
# Tecnologías del modo PoC: las mismas que el equipo completo (decisión del usuario, 2026-11-22).
TECNOLOGIAS = {"java", "python", "power automate", "html+json", "html + json", "html", "json", "frontend", "javascript",
               "js", "css", "apex", "oracle", "pl/sql", "plsql", "sql", "ords", "arduino", "esp32", "firmware"}
CAMPO = re.compile(r"^\s*[-*]\s*\**([A-Za-zÁÉÍÓÚáéíóúÑñ ]+?)\**\s*:\s*(.*)$")
TITULO = re.compile(r"^#\s+PoC\b", re.I)
SECCION = re.compile(r"^##\s+(.+?)\s*$")
HUECO = re.compile(r"^<.*>$")  # un valor que sigue siendo el de la plantilla
# Datos que parecen reales. Los dominios de ejemplo y los marcados como ficticios no avisan.
CORREO = re.compile(r"\b[\w.+-]+@([\w-]+(?:\.[\w-]+)+)\b")
DOMINIO_FICTICIO = re.compile(r"(?i)(^|\.)(example\.(com|org|net)|ejemplo\.\w+|test|invalid|localhost|ficticio\.\w+|"
                              r"prueba\.\w+|dominio\.\w+|empresa\.local|.*\.(test|invalid|example|local))$")
DNI = re.compile(r"\b(\d{8})([A-Z])\b")
NIE = re.compile(r"\b([XYZ])(\d{7})([A-Z])\b")
IBAN = re.compile(r"\bES\d{2}(?:\s?\d{4}){5}\b")
LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"
BLOQUE_JSON = re.compile(r"<script\b[^>]*type\s*=\s*[\"']application/json[\"'][^>]*>(.*?)</script\s*>", re.I | re.S)


def normalizar(texto: str) -> str:
    """Quita tildes y pasa a minúsculas, para comparar nombres de campo y valores sin depender de cómo se escriban."""
    sin_tildes = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).lower().strip()


def leer_ficha(texto: str) -> tuple[bool, dict[str, str], list[str]]:
    """Lee la ficha y devuelve si tiene título de PoC, sus campos y las rutas de la sección «Archivos».

    Args:
        texto: contenido de la ficha en Markdown.

    Returns:
        (tiene_titulo, campos con nombre normalizado → valor sin comentario, rutas listadas en «Archivos»).
    """
    titulo = False
    campos: dict[str, str] = {}
    archivos: list[str] = []
    seccion = ""
    en_codigo = False
    for linea in texto.splitlines():
        if linea.strip().startswith("```"):  # la plantilla dentro de un bloque de código no cuenta
            en_codigo = not en_codigo
            continue
        if en_codigo:
            continue
        if TITULO.match(linea):
            titulo = True
            continue
        s = SECCION.match(linea)
        if s:
            seccion = normalizar(s.group(1))
            continue
        if seccion == "archivos":
            m = re.match(r"^\s*[-*]\s+`?([^`#]+?)`?\s*(#.*)?$", linea)
            if m and not HUECO.match(m.group(1).strip()):
                archivos.append(m.group(1).strip())
            continue
        m = CAMPO.match(linea)
        if m:
            nombre = normalizar(m.group(1))
            if nombre in OBLIGATORIOS or nombre in OPCIONALES:
                valor = re.sub(r"\s+#.*$", "", m.group(2)).strip()  # el comentario de la plantilla no es parte del valor
                campos.setdefault(nombre, valor)
    return titulo, campos, archivos


def letra_valida(numero: int, letra: str) -> bool:
    """Comprueba la letra de control de un DNI o NIE: así solo avisa de lo que de verdad podría ser un documento."""
    return LETRAS_DNI[numero % 23] == letra


def datos_reales(ruta: Path, texto: str) -> list[str]:
    """Busca en un archivo lo que parece un dato real y devuelve un aviso por cada uno (como mucho tres por archivo).

    Args:
        ruta: ruta que se muestra en el aviso.
        texto: contenido del archivo.

    Returns:
        Avisos con archivo y línea.
    """
    avisos: list[str] = []
    for n, linea in enumerate(texto.splitlines(), 1):
        for m in CORREO.finditer(linea):
            if not DOMINIO_FICTICIO.search(m.group(1)):
                avisos.append(f"{ruta}:{n}: correo de un dominio que no parece ficticio ({m.group(1)})")
        for m in DNI.finditer(linea):
            if letra_valida(int(m.group(1)), m.group(2)):
                avisos.append(f"{ruta}:{n}: parece un DNI válido")
        for m in NIE.finditer(linea):
            if letra_valida(int("XYZ".index(m.group(1)) * 10**7 + int(m.group(2))), m.group(3)):
                avisos.append(f"{ruta}:{n}: parece un NIE válido")
        if IBAN.search(linea):
            avisos.append(f"{ruta}:{n}: parece un IBAN")
        if len(avisos) >= 3:
            break
    return avisos[:3]


def revisar(ficha: Path, raiz: Path, max_archivos: int, max_lineas: int, hoy: dt.date) -> tuple[list[str], list[str]]:
    """Aplica las reglas de la ficha y de sus archivos.

    Args:
        ficha: ruta de la ficha.
        raiz: carpeta desde la que se leen las rutas de «Archivos».
        max_archivos: límite de archivos antes de avisar.
        max_lineas: límite de líneas sumadas antes de avisar.
        hoy: fecha con la que se mira la caducidad.

    Returns:
        (errores, avisos).
    """
    errores: list[str] = []
    avisos: list[str] = []
    titulo, campos, archivos = leer_ficha(ficha.read_text(encoding="utf-8-sig"))
    if not titulo:
        errores.append("falta el título «# PoC · <nombre>»")
    for clave, nombre in OBLIGATORIOS.items():
        valor = campos.get(clave, "")
        if not valor or HUECO.match(valor):
            errores.append(f"falta «{nombre}» o está sin rellenar")

    # Caducidad: una PoC caducada no se para, pero el usuario tiene que decidir qué hace con ella.
    caduca = campos.get("caduca", "")
    if caduca and not HUECO.match(caduca):
        try:
            fecha = dt.date.fromisoformat(caduca)
            if fecha < hoy:
                avisos.append(f"caducó el {fecha.isoformat()}: decide tirar, repetir o promover")
        except ValueError:
            errores.append(f"«Caduca» debe ser una fecha AAAA-MM-DD, no «{caduca}»")

    datos = normalizar(campos.get("datos", ""))
    if datos and not HUECO.match(datos) and datos not in DATOS_VALIDOS:
        if "real" in datos:
            errores.append("una PoC no usa datos reales: usa ficticios o anonimizados, o promuévela al equipo completo")
        else:
            errores.append(f"«Datos» debe ser ficticios, anonimizados o de prueba, no «{campos['datos']}»")

    seguridad = campos.get("seguridad", "").upper()
    if seguridad and not HUECO.match(seguridad) and seguridad not in {"L1", "L2", "L3"}:
        errores.append(f"«Seguridad» debe ser L1, L2 o L3, no «{campos['seguridad']}»")

    tecnologias = {x.strip() for x in normalizar(campos.get("tecnologia", "")).split(",") if x.strip()}
    if tecnologias and not any(HUECO.match(x) for x in tecnologias) and tecnologias - TECNOLOGIAS:
        errores.append("tecnología fuera del modo PoC (" + ", ".join(sorted(tecnologias - TECNOLOGIAS))
                       + "): usa Java, Python, Power Automate, HTML+JSON, Frontend, APEX, Oracle, ORDS o Arduino")
    estado = normalizar(campos.get("estado", ""))
    if estado and estado not in {"abierta", "cerrada"}:
        errores.append(f"«Estado» debe ser abierta o cerrada, no «{campos['estado']}»")
    decision = normalizar(campos.get("decision", ""))
    if estado == "cerrada" and decision not in DECISIONES:
        errores.append("la ficha está cerrada sin «Decisión: tirar | repetir | promover» en «Resultado»")

    ayudantes = {a.strip() for a in re.split(r",|\by\b", normalizar(campos.get("ayudantes", "ninguno"))) if a.strip()}
    desconocidos = ayudantes - AYUDANTES_VALIDOS
    if desconocidos:
        avisos.append("ayudantes desconocidos: " + ", ".join(sorted(desconocidos)) + " (en modo PoC solo probador y cuestionador)")

    # Archivos: límites, marca PoC, datos que parecen reales y JSON embebido en HTML.
    if not archivos and estado == "abierta":
        avisos.append("la sección «Archivos» está vacía: añade cada archivo que crees")
    if len(archivos) > max_archivos:
        avisos.append(f"{len(archivos)} archivos (límite {max_archivos}): la PoC está creciendo, valora promoverla")
    lineas = 0
    for rel in archivos:
        ruta = raiz / rel
        if not ruta.is_file():
            avisos.append(f"{rel}: está en la lista y no existe")
            continue
        try:
            texto = ruta.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            continue  # binario: no se cuentan líneas ni se busca nada
        lineas += texto.count("\n") + (1 if texto and not texto.endswith("\n") else 0)
        if ruta.suffix.lower() not in {".json", ".apx"} and "poc" not in "\n".join(texto.splitlines()[:20]).lower():
            avisos.append(f"{rel}: sin la marca «PoC: <nombre>» en la cabecera")
        avisos.extend(datos_reales(Path(rel), texto))
        if ruta.suffix.lower() in {".html", ".htm", ".aspx"}:
            for i, bloque in enumerate(BLOQUE_JSON.findall(texto), 1):
                try:
                    json.loads(bloque)
                except ValueError as e:
                    errores.append(f"{rel}: el bloque JSON n.º {i} no es JSON válido ({e.args[0][:60]}); "
                                   "si los datos tienen «</script>», escápalo como «<\\/script>»")
    if lineas > max_lineas:
        avisos.append(f"{lineas} líneas (límite {max_lineas}): la PoC está creciendo, valora promoverla")
    return errores, avisos


def main() -> int:
    """Punto de entrada: lee los argumentos, revisa la ficha y sale con 1 si hay errores."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ficha", type=Path)
    ap.add_argument("--raiz", type=Path, default=Path.cwd(), help="carpeta de las rutas de «Archivos» (por defecto, la actual)")
    ap.add_argument("--max-archivos", type=int, default=15)
    ap.add_argument("--max-lineas", type=int, default=1500)
    ap.add_argument("--hoy", type=dt.date.fromisoformat, default=dt.date.today(), help="fecha para la caducidad (AAAA-MM-DD)")
    a = ap.parse_args()
    if not a.ficha.is_file():
        print(f"no existe la ficha {a.ficha}")
        return 2
    errores, avisos = revisar(a.ficha, a.raiz, a.max_archivos, a.max_lineas, a.hoy)
    for e in errores:
        print("ERROR  " + e)
    for v in avisos:
        print("AVISO  " + v)
    if errores:
        print("Si la PoC necesita lo que se prohíbe, no es una PoC: promuévela al equipo completo (poc.instructions.md).")
    print(f"ficha {a.ficha.name} · {len(errores)} error(es) · {len(avisos)} aviso(s)")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
