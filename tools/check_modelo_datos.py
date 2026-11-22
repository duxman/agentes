#!/usr/bin/env python3
"""Revisa un modelo de datos (doc/datos/<nombre>.md) y, si se pide, las migraciones SQL que lo construyen.

    py -3 tools/check_modelo_datos.py doc/datos/pedidos.md                    # solo el documento
    py -3 tools/check_modelo_datos.py doc/datos/pedidos.md --ddl db/          # documento y DDL, cruzados
    py -3 tools/check_modelo_datos.py --ddl db/migraciones/V003__lineas.sql   # solo el DDL
    py -3 tools/check_modelo_datos.py doc/datos/pedidos.md --ddl db/nuevo --heredado db/base   # con lo existente
    py -3 tools/check_modelo_datos.py --liquibase db/changelog/               # changelogs de Liquibase

Formato y reglas: .github/instructions/datos-modelado.instructions.md (§0 y §14), datos-nosql, datos-series-temporales
y datos-versionado. Lo existente manda: a las entidades «(existente)» y a las tablas de --heredado no se les aplica el
estándar; lo que no cumplen sale como NOTA, que no hace fallar ni pide arreglarlo.
Es una red heurística: no sabe si el modelo es el adecuado para el negocio; eso lo deciden el Cuestionador y el usuario.

Documento (ERROR hace fallar; AVISO no):
  ERROR  falta la cabecera (Estado, Almacén, Esquema, Versionado) o un valor no previsto · falta una sección obligatoria ·
         esquema existente o mixto sin «Esquema existente» · cambio en tablas existentes sin una DM-n que exista ·
         migración de datos sin «Migración de datos:» o, si la hay, sin «Autorización:» · base existente sin «Adoptar
         versionado» o con línea base planeada sin «Adoptar versionado: sí (petición del usuario…)» ·
         sin diagrama erDiagram (relacional, documental, grafo) · sin patrones de acceso AC-n ·
         entidad relacional sin PK · relación N:M sin resolver en relacional · relación con una entidad que no existe ·
         índice que no cita un AC-n existente · importe o precio en coma flotante · modelo «aprobado» con preguntas
         abiertas · series temporales sin una de sus líneas obligatorias · NoSQL sin «Diseño físico no relacional»
  AVISO  entidad del diagrama que no está en «Entidades» o al revés · atributo sin clasificación · dato personal
         que «Seguridad y privacidad» no nombra · desnormalización sin DM-n · AC-n que nada usa
DDL (.sql; comentarios y literales se ignoran):
  ERROR  CREATE TABLE sin clave primaria · importe o precio en coma flotante · identificador de más de 128 caracteres ·
         DROP, RENAME o MODIFY de una tabla existente (de --heredado o «(existente)» en el modelo)
  AVISO  restricción sin nombre · clave foránea sin índice que empiece por sus columnas · identificador entre comillas ·
         palabra reservada como nombre · nombre de más de 30 caracteres · SELECT * · DROP o TRUNCATE en una migración ·
         con el documento: tabla del modelo sin DDL o tabla del DDL sin entidad en el modelo ·
         ALTER TABLE … ADD sobre una tabla existente (necesita su DM-n ratificada)
Liquibase (--liquibase: changelogs XML y SQL formateado; YAML y JSON solo avisan):
  ERROR  changeset sin id o sin author · pareja id/author repetida · cambio sin rollback automático y sin <rollback> ·
         cambio de datos (insert, update, delete, loadData, o sql con DML) sin la etiqueta migracion-datos · dropAll
  AVISO  más de un cambio por changeset · runOnChange en algo que no es código reaplicable · dropTable o dropColumn
Solo biblioteca estándar. Sale con 1 si hay errores.
"""
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

ALMACENES = {"relacional", "documental", "clave-valor", "columnar", "grafo", "series temporales"}
NOSQL = {"documental", "clave-valor", "columnar", "grafo"}
ESTADOS = {"borrador", "cuestionado", "aprobado"}
ESQUEMAS = {"nuevo", "existente", "mixto"}
CLASIFICACIONES = {"público", "publico", "interno", "confidencial", "personal"}
SECCIONES = ("Elección del almacén", "Patrones de acceso", "Entidades", "Relaciones", "Índices", "Normalización",
             "Volumen y retención", "Seguridad y privacidad", "Migración", "Decisiones", "Preguntas abiertas")
LINEAS_SERIES = ("Serie:", "Instante:", "Granularidad:", "Ritmo de ingesta:", "Cardinalidad:", "Particionado:",
                 "Retención:", "Agregados:", "Datos tardíos:", "Duplicados:")
DINERO = re.compile(r"(?i)(importe|precio|saldo|coste|costo|total|tarifa|amount|price|cost|balance|iva|impuesto)")
FLOTANTE = re.compile(r"(?i)\b(float|real|binary_float|binary_double|double(\s+precision)?|money)\b")
RESERVADAS = {"user", "date", "level", "size", "comment", "order", "number", "group", "type", "uid", "session", "file",
              "access", "mode", "table", "column", "index", "key", "value", "values", "start", "end", "rows", "row",
              "timestamp", "time", "desc", "check", "default", "select", "from", "where", "resource", "successful"}


class Informe:
    def __init__(self) -> None:
        self.errores: list[str] = []
        self.avisos: list[str] = []
        self.notas: list[str] = []

    def error(self, donde: str, msg: str) -> None:
        self.errores.append(f"ERROR  {donde}: {msg}")

    def aviso(self, donde: str, msg: str) -> None:
        self.avisos.append(f"AVISO  {donde}: {msg}")

    def nota(self, donde: str, msg: str) -> None:
        """Observación sobre lo existente: no se arregla salvo que el usuario lo pida (datos-modelado §0)."""
        self.notas.append(f"NOTA   {donde}: {msg} (existente: se deja como está)")


# ---------------------------------------------------------------- documento

def secciones(texto: str) -> dict[str, str]:
    """Secciones de nivel 2 (## Título) → contenido hasta la siguiente de nivel 2."""
    partes = re.split(r"(?m)^## +(.+?)\s*$", texto)
    return {partes[i].strip(): partes[i + 1] for i in range(1, len(partes) - 1, 2)}


def filas(bloque: str) -> list[list[str]]:
    """Filas de las tablas Markdown del bloque, sin cabecera ni separador."""
    salida, cabecera = [], True
    for linea in bloque.splitlines():
        l = linea.strip()
        if not l.startswith("|"):
            cabecera = True
            continue
        celdas = [c.strip() for c in l.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in celdas if c):
            continue
        if cabecera:
            cabecera = False
            continue
        salida.append(celdas)
    return salida


def campo(texto: str, nombre: str) -> str | None:
    m = re.search(rf"(?mi)^\*\*{re.escape(nombre)}:\*\*\s*(.+?)\s*$", texto)
    return m.group(1) if m else None


def entidades_mermaid(texto: str) -> set[str]:
    m = re.search(r"```mermaid\s*\n\s*erDiagram\b(.*?)```", texto, re.S)
    if not m:
        return set()
    cuerpo = m.group(1)
    nombres = set(re.findall(r"(?m)^\s*([A-Za-z_][\w-]*)\s*(?:\[[^\]]*\])?\s*\{", cuerpo))
    for a, b in re.findall(r"(?m)^\s*([A-Za-z_][\w-]*)\s+[|}o][|o]?(?:--|\.\.)[|o]?[|{o]\s+([A-Za-z_][\w-]*)", cuerpo):
        nombres |= {a, b}
    return {n.lower() for n in nombres}


def revisar_documento(ruta: Path, inf: Informe) -> tuple[set[str], set[str]]:
    """Devuelve las entidades del modelo y las marcadas «(existente)» (para cruzar con el DDL)."""
    d = ruta.name
    texto = ruta.read_text(encoding="utf-8-sig")
    estado = (campo(texto, "Estado") or "").lower()
    almacen_txt = (campo(texto, "Almacén") or campo(texto, "Almacen") or "").lower()
    if estado.split(" ")[0] not in ESTADOS:
        inf.error(d, f"«**Estado:**» debe ser {', '.join(sorted(ESTADOS))}")
    almacenes = {a.strip() for a in re.split(r"[,;]", re.sub(r"\(.*?\)", "", almacen_txt)) if a.strip()}
    if not almacenes:
        inf.error(d, "falta «**Almacén:**» (relacional, documental, clave-valor, columnar, grafo o series temporales)")
    for a in almacenes - ALMACENES:
        inf.error(d, f"almacén «{a}» no previsto; usa {', '.join(sorted(ALMACENES))}")
    for c in ("Motor y versión", "Origen"):
        if campo(texto, c) is None:
            inf.aviso(d, f"falta «**{c}:**» en la cabecera")
    esquema = (campo(texto, "Esquema") or "").lower().split(" ")[0]
    if esquema not in ESQUEMAS:
        inf.error(d, "«**Esquema:**» debe ser nuevo, existente o mixto (datos-modelado §0)")
    if not (campo(texto, "Versionado") or "").strip():
        inf.error(d, "falta «**Versionado:**» (Liquibase por defecto; datos-versionado)")
    sec = secciones(texto)
    if esquema in ("existente", "mixto") and "Esquema existente" not in sec:
        inf.error(d, f"esquema {esquema} sin la sección «## Esquema existente» (qué ya existe y no se cambia)")
    adoptar = (campo(texto, "Adoptar versionado") or "").strip().lower()
    if esquema in ("existente", "mixto") and not re.match(r"(no|s[ií])\b", adoptar):
        inf.error(d, "falta «**Adoptar versionado:** no | sí (petición del usuario, <fecha>)»: en una base existente, solo por petición expresa")
    elif re.match(r"s[ií]\b", adoptar) and not re.search(r"(?i)petici[oó]n", adoptar):
        inf.error(d, "«Adoptar versionado: sí» sin decir que es «petición del usuario» y cuándo")
    planea_base = re.search(r"(?i)l[ií]nea[ -]base|linea_base\.py|changelog-sync|generate-changelog", sec.get("Migración", "") + sec.get("Decisiones", ""))
    if esquema in ("existente", "mixto") and planea_base and not re.match(r"s[ií]\b", adoptar):
        inf.error(d, "el plan incluye una línea base de Liquibase sin «Adoptar versionado: sí (petición del usuario…)»: no se versiona lo existente sin petición expresa")
    for s in SECCIONES:
        if s not in sec:
            inf.error(d, f"falta la sección «## {s}»")
    relacional = "relacional" in almacenes
    if almacenes & {"relacional", "documental", "grafo"} and "Diagrama entidad-relación" not in sec:
        inf.error(d, "falta la sección «## Diagrama entidad-relación»")
    en_diagrama = entidades_mermaid(texto)
    if almacenes & {"relacional", "documental", "grafo"} and not en_diagrama:
        inf.error(d, "no hay diagrama ```mermaid erDiagram``` con entidades")
    if almacenes & NOSQL and "Diseño físico no relacional" not in sec:
        inf.error(d, "almacén no relacional sin la sección «## Diseño físico no relacional» (datos-nosql §7)")
    if almacenes & NOSQL and "Consistencia" not in sec:
        inf.aviso(d, "almacén no relacional sin la sección «## Consistencia» (datos-nosql §6)")

    # patrones de acceso
    acs = {f[0] for f in filas(sec.get("Patrones de acceso", "")) if re.fullmatch(r"AC-\d+", f[0])}
    if not acs:
        inf.error(d, "«Patrones de acceso» no tiene ningún AC-n: sin consultas no se puede justificar ni un índice")

    # entidades
    entidades: dict[str, str] = {}
    existentes: set[str] = set()
    bloque_ent = sec.get("Entidades", "")
    trozos = re.split(r"(?m)^### +(.+?)\s*$", bloque_ent)
    for i in range(1, len(trozos) - 1, 2):
        titulo, cuerpo = trozos[i], trozos[i + 1]
        m = re.match(r"(EN-\d+)\s*[·:\-–]\s*([\w-]+)", titulo)
        if not m:
            inf.error(d, f"entidad «{titulo}» sin el formato «### EN-n · nombre»")
            continue
        en_id, nombre = m.group(1), m.group(2).lower()
        entidades[nombre] = en_id
        existente = bool(re.search(r"(?i)\(existente\)", titulo))
        if existente:
            existentes.add(nombre)
            if esquema == "nuevo":
                inf.error(d, f"{en_id} · {nombre} está marcada «(existente)» y el esquema dice «nuevo»")
        marca = inf.nota if existente else inf.error
        marca_aviso = inf.nota if existente else inf.aviso
        atributos = filas(cuerpo)
        if not atributos:
            marca(d, f"{en_id} · {nombre} no tiene tabla de atributos")
            continue
        if relacional and not any(re.search(r"\bPK\b", f[3] if len(f) > 3 else "") for f in atributos):
            marca(d, f"{en_id} · {nombre} no tiene clave primaria (columna «Clave» con PK)")
        for f in atributos:
            if len(f) < 2:
                continue
            nom_attr, tipo = f[0], f[1]
            if DINERO.search(nom_attr) and FLOTANTE.search(tipo):
                marca(d, f"{en_id}.{nom_attr}: un importe no va en coma flotante ({tipo}); usa NUMBER(p,s)")
            clas = (f[5] if len(f) > 5 else "").lower().strip()
            if not clas:
                marca_aviso(d, f"{en_id}.{nom_attr} sin clasificación (público, interno, confidencial o personal)")
            elif clas not in CLASIFICACIONES:
                inf.aviso(d, f"{en_id}.{nom_attr}: clasificación «{clas}» no prevista")
            elif clas in ("personal", "confidencial") and nom_attr.lower() not in sec.get("Seguridad y privacidad", "").lower():
                inf.aviso(d, f"{en_id}.{nom_attr} es {clas} y «Seguridad y privacidad» no dice cómo se trata")
    if entidades and en_diagrama:
        for n in sorted(en_diagrama - set(entidades)):
            inf.aviso(d, f"«{n}» está en el diagrama y no en «Entidades»")
        for n in sorted(set(entidades) - en_diagrama):
            inf.aviso(d, f"{entidades[n]} · {n} no está en el diagrama")

    # relaciones
    for f in filas(sec.get("Relaciones", "")):
        if not re.fullmatch(r"RE-\d+", f[0]) or len(f) < 4:
            continue
        for lado in (f[1], f[2]):
            if entidades and lado.lower() not in entidades:
                inf.error(d, f"{f[0]} une «{lado}», que no está en «Entidades»")
        card = f[3].replace(" ", "").upper()
        if relacional and re.fullmatch(r"[NM\*]:[NM\*]|\d?\.\.[NM\*]:\d?\.\.[NM\*]", card):
            inf.error(d, f"{f[0]} es N:M: en relacional se resuelve con una entidad asociativa (datos-modelado §4)")

    # índices
    usados: set[str] = set()
    for f in filas(sec.get("Índices", "")):
        if not re.fullmatch(r"IX-\d+", f[0]):
            continue
        citados = set(re.findall(r"AC-\d+", " ".join(f[1:])))
        usados |= citados
        if not citados:
            inf.error(d, f"{f[0]} no cita ningún patrón de acceso AC-n que lo justifique")
        for c in sorted(citados - acs):
            inf.error(d, f"{f[0]} cita {c}, que no existe en «Patrones de acceso»")
        if len(f) > 1 and entidades and f[1].lower() not in entidades:
            inf.aviso(d, f"{f[0]} es sobre «{f[1]}», que no está en «Entidades»")
    usados |= set(re.findall(r"AC-\d+", sec.get("Decisiones", "") + sec.get("Normalización", "")
                             + sec.get("Diseño físico no relacional", "") + sec.get("Series temporales", "")))
    for c in sorted(acs - usados):
        inf.aviso(d, f"{c} no lo usa ningún índice ni decisión: ¿cómo se resuelve?")

    # normalización
    norm = sec.get("Normalización", "")
    if re.search(r"(?i)desnormaliz", norm) and not re.search(r"DM-\d+", norm):
        inf.aviso(d, "«Normalización» habla de desnormalizar sin citar la decisión DM-n que lo justifica")

    # preguntas abiertas
    abiertas = [f for f in filas(sec.get("Preguntas abiertas", "")) if re.fullmatch(r"PD-\d+", f[0])]
    if estado.startswith("aprobado") and abiertas:
        inf.error(d, f"el modelo está «aprobado» con {len(abiertas)} pregunta(s) abierta(s)")

    # migración: datos solo con autorización; tablas existentes solo con DM-n
    mig = sec.get("Migración", "")
    dms = set(re.findall(r"(?m)^\|\s*(DM-\d+)\s*\|", sec.get("Decisiones", "")))
    md = re.search(r"(?mi)^\s*[-*]\s*Migraci[oó]n de datos:\s*(.+)$", mig)
    if "Migración" in sec and not md:
        inf.error(d, "«Migración» sin la línea «- Migración de datos: no | sí · Autorización: …» (datos-versionado §4)")
    elif md and re.match(r"(?i)s[ií]\b", md.group(1).strip()) and not re.search(r"(?i)autorizaci[oó]n:\s*\S", md.group(1)):
        inf.error(d, "hay migración de datos y falta «Autorización: pendiente | <quién y cuándo>»: los datos solo se migran con autorización")
    ce = re.search(r"(?mi)^\s*[-*]\s*Cambios en tablas existentes:\s*(.+)$", mig)
    if esquema in ("existente", "mixto"):
        if not ce:
            inf.error(d, "«Migración» sin la línea «- Cambios en tablas existentes: ninguno | <DM-n>» (datos-modelado §0)")
        elif not re.match(r"(?i)ningun", ce.group(1).strip()):
            citadas = set(re.findall(r"DM-\d+", ce.group(1)))
            if not citadas:
                inf.error(d, "«Cambios en tablas existentes» no cita la DM-n que lo decide (y que ratifica el usuario)")
            for c in sorted(citadas - dms):
                inf.error(d, f"«Cambios en tablas existentes» cita {c}, que no está en «Decisiones»")

    # series temporales
    if "series temporales" in almacenes:
        st = sec.get("Series temporales")
        if st is None:
            inf.error(d, "almacén con series temporales sin la sección «## Series temporales»")
        else:
            for l in LINEAS_SERIES:
                if not re.search(rf"(?m)^\s*[-*]\s*{re.escape(l)}\s*\S", st) and not re.search(rf"·\s*{re.escape(l)}\s*\S", st):
                    inf.error(d, f"«Series temporales» sin la línea «{l} …» (datos-series-temporales §7)")
    return set(entidades), existentes


# ---------------------------------------------------------------- DDL

def limpiar_sql(sql: str) -> str:
    """Quita comentarios y el contenido de los literales de texto, conservando la longitud aproximada."""
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = re.sub(r"--[^\n]*", " ", sql)
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def cuerpo_parentesis(texto: str, inicio: int) -> tuple[str, int]:
    """Desde el «(» en inicio, devuelve lo de dentro y la posición del «)» que lo cierra."""
    nivel = 0
    for i in range(inicio, len(texto)):
        if texto[i] == "(":
            nivel += 1
        elif texto[i] == ")":
            nivel -= 1
            if nivel == 0:
                return texto[inicio + 1:i], i
    return texto[inicio + 1:], len(texto)


def partir_nivel_cero(texto: str) -> list[str]:
    partes, nivel, actual = [], 0, []
    for ch in texto:
        if ch == "(":
            nivel += 1
        elif ch == ")":
            nivel -= 1
        if ch == "," and nivel == 0:
            partes.append("".join(actual).strip())
            actual = []
        else:
            actual.append(ch)
    if "".join(actual).strip():
        partes.append("".join(actual).strip())
    return partes


def nombre_simple(n: str) -> str:
    return n.split(".")[-1].strip('"').lower()


def archivos_sql(rutas: list[Path]) -> list[Path]:
    salida: list[Path] = []
    for r in rutas:
        salida += sorted(r.rglob("*.sql")) if r.is_dir() else [r]
    return salida


def tablas_creadas(rutas: list[Path]) -> set[str]:
    """Nombres de las tablas que crean los archivos (para saber qué es existente)."""
    nombres: set[str] = set()
    for f in archivos_sql(rutas):
        sql = limpiar_sql(f.read_text(encoding="utf-8-sig"))
        for m in re.finditer(r'(?is)\bCREATE\s+(?:GLOBAL\s+TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?((?:"[^"]+"|[A-Za-z_][\w$#]*)(?:\.(?:"[^"]+"|[A-Za-z_][\w$#]*))?)', sql):
            nombres.add(nombre_simple(m.group(1)))
    return nombres


def revisar_ddl(rutas: list[Path], inf: Informe, existentes: set[str] | None = None, heredado: bool = False) -> set[str]:
    """Revisa el DDL. Con heredado=True, todo lo que no cumple el estándar es NOTA. «existentes» son las tablas que ya
    estaban (de --heredado o del modelo): cambiarlas desde un DDL nuevo es ERROR (DROP, RENAME, MODIFY) o AVISO (ADD)."""
    existentes = existentes or set()
    archivos = archivos_sql(rutas)
    if heredado:  # todo lo de aquí es existente: se observa, no se exige
        inf_real, inf = inf, Informe()
    tablas: dict[str, dict] = {}
    pk_alter: set[str] = set()
    indices: dict[str, list[list[str]]] = {}
    ident = r'(?:"[^"]+"|[A-Za-z_][\w$#]*)(?:\.(?:"[^"]+"|[A-Za-z_][\w$#]*))?'
    for f in archivos:
        sql = limpiar_sql(f.read_text(encoding="utf-8-sig"))
        donde = f.name
        for m in re.finditer(rf"(?is)\bCREATE\s+(?:GLOBAL\s+TEMPORARY\s+|PRIVATE\s+TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?({ident})\s*\(", sql):
            tabla = nombre_simple(m.group(1))
            cuerpo, _ = cuerpo_parentesis(sql, m.end() - 1)
            info = {"archivo": donde, "pk": False, "fks": []}
            if '"' in m.group(1):
                inf.aviso(donde, f"tabla {m.group(1)} entre comillas: obliga a escribirla así siempre")
            revisar_nombre(donde, tabla, inf)
            for parte in partir_nivel_cero(cuerpo):
                p = parte.strip()
                if re.search(r"(?i)\bPRIMARY\s+KEY\b", p):
                    info["pk"] = True
                if re.match(r"(?i)(CONSTRAINT\b|PRIMARY\b|FOREIGN\b|UNIQUE\b|CHECK\b)", p):
                    if not re.match(r"(?i)CONSTRAINT\b", p):
                        inf.aviso(donde, f"{tabla}: restricción sin nombre «{p[:40]}…» (pk_, fk_, uk_, ck_)")
                    clave = re.search(r"(?i)\b(?:PRIMARY\s+KEY|UNIQUE)\s*\(([^)]*)\)", p)
                    if clave:  # la PK y las UNIQUE crean su índice: cuentan para cubrir una FK
                        indices.setdefault(tabla, []).append([nombre_simple(c.strip()) for c in clave.group(1).split(",")])
                    fk = re.search(r"(?i)\bFOREIGN\s+KEY\s*\(([^)]*)\)", p)
                    if fk:
                        info["fks"].append([nombre_simple(c.strip()) for c in fk.group(1).split(",")])
                    continue
                col = re.match(r'("?[\w$#]+"?)\s+(.+)', p, re.S)
                if not col:
                    continue
                nom, resto = col.group(1), col.group(2)
                if nom.startswith('"'):
                    inf.aviso(donde, f"{tabla}.{nom}: columna entre comillas")
                n = nom.strip('"').lower()
                revisar_nombre(donde, f"{tabla}.{n}", inf, solo=n)
                if DINERO.search(n) and FLOTANTE.search(resto.split()[0] if resto.split() else ""):
                    inf.error(donde, f"{tabla}.{n}: un importe no va en coma flotante; usa NUMBER(p,s) o NUMERIC(p,s)")
                if re.search(r"(?i)\b(PRIMARY\s+KEY|UNIQUE)\b", resto):
                    indices.setdefault(tabla, []).append([n])
                if re.search(r"(?i)\bREFERENCES\b", resto):
                    info["fks"].append([n])
                    if not re.search(r"(?i)\bCONSTRAINT\b", resto):
                        inf.aviso(donde, f"{tabla}.{n}: clave foránea sin nombre (CONSTRAINT fk_…)")
                if re.search(r"(?i)\bPRIMARY\s+KEY\b", resto) and not re.search(r"(?i)\bCONSTRAINT\b", resto):
                    inf.aviso(donde, f"{tabla}.{n}: clave primaria sin nombre (CONSTRAINT pk_{tabla})")
            tablas[tabla] = info
        for m in re.finditer(rf"(?is)\bALTER\s+TABLE\s+({ident})\s+ADD\s+(?:CONSTRAINT\s+\S+\s+)?(PRIMARY\s+KEY|FOREIGN\s+KEY\s*\(([^)]*)\))", sql):
            t = nombre_simple(m.group(1))
            if m.group(2).upper().startswith("PRIMARY"):
                pk_alter.add(t)
            elif m.group(3):
                tablas.setdefault(t, {"archivo": donde, "pk": True, "fks": [], "solo_alter": True})["fks"].append(
                    [nombre_simple(c.strip()) for c in m.group(3).split(",")])
        for m in re.finditer(rf"(?is)\bCREATE\s+(?:UNIQUE\s+|BITMAP\s+)?INDEX\s+{ident}\s+ON\s+({ident})\s*\(([^)]*)\)", sql):
            cols = [nombre_simple(re.split(r"\s+", c.strip())[0]) for c in m.group(2).split(",")]
            indices.setdefault(nombre_simple(m.group(1)), []).append(cols)
        if re.search(r"(?i)\bSELECT\s+\*", sql):
            inf.aviso(donde, "SELECT * en el DDL (vistas): nombra las columnas")
        for m in re.finditer(r"(?i)\b(DROP\s+(TABLE|COLUMN|USER)|TRUNCATE\s+TABLE)\b", sql):
            inf.aviso(donde, f"{m.group(1).upper()}: borra datos; requiere copia o vuelta atrás y autorización")
    for t, info in tablas.items():
        if info.get("solo_alter"):
            continue
        if not info["pk"] and t not in pk_alter:
            inf.error(info["archivo"], f"la tabla {t} no tiene clave primaria")
        # índices que cubren la FK: los de CREATE INDEX y los que crean la PK y las UNIQUE (heurística por nombre de columna)
        for fk in info["fks"]:
            if not any(cols[:len(fk)] == fk for cols in indices.get(t, [])):
                inf.aviso(info["archivo"], f"{t}({', '.join(fk)}): clave foránea sin índice que empiece por sus columnas")
    if heredado:
        for linea in inf.errores + inf.avisos:
            nivel, resto = linea.split("  ", 1)
            donde, msg = resto.strip().split(": ", 1)
            inf_real.nota(donde, msg)
        return set(tablas)
    # cambios sobre tablas existentes desde el DDL nuevo
    for f in archivos:
        sql = limpiar_sql(f.read_text(encoding="utf-8-sig"))
        for m in re.finditer(rf"(?is)\bALTER\s+TABLE\s+({ident})\s+(\w+)(\s+\w+)?", sql):
            t, verbo, obj = nombre_simple(m.group(1)), m.group(2).upper(), (m.group(3) or "").strip().upper()
            if t not in existentes:
                continue
            if verbo in ("DROP", "RENAME", "MODIFY"):
                inf.error(f.name, f"{verbo} sobre la tabla existente {t}: lo existente no se cambia ni se reestructura (datos-modelado §0)")
            else:
                inf.aviso(f.name, f"ALTER TABLE {t} {verbo}: cambia una tabla existente; necesita su DM-n ratificada por el usuario")
        for m in re.finditer(rf"(?is)\b(DROP|TRUNCATE)\s+TABLE\s+({ident})", sql):
            if nombre_simple(m.group(2)) in existentes:
                inf.error(f.name, f"{m.group(1).upper()} de la tabla existente {nombre_simple(m.group(2))}: no se permite sin decisión del usuario")
        for m in re.finditer(rf"(?is)\bRENAME\s+({ident})\s+TO\b", sql):
            if nombre_simple(m.group(1)) in existentes:
                inf.error(f.name, f"RENAME de la tabla existente {nombre_simple(m.group(1))}: lo existente no se renombra")
    return set(tablas)


def revisar_nombre(donde: str, completo: str, inf: Informe, solo: str | None = None) -> None:
    n = solo or completo
    if len(n) > 128:
        inf.error(donde, f"{completo}: más de 128 caracteres")
    elif len(n) > 30:
        inf.aviso(donde, f"{completo}: más de 30 caracteres (datos-modelado §7)")
    if n in RESERVADAS:
        inf.aviso(donde, f"{completo}: «{n}» es palabra reservada o conflictiva en algún motor")


# ---------------------------------------------------------------- Liquibase

ETIQUETA_DATOS = "migracion-datos"
CAMBIOS_DATOS = {"insert", "update", "delete", "loadData", "loadUpdateData"}
CON_ROLLBACK_AUTOMATICO = {"createTable", "addColumn", "createIndex", "addForeignKeyConstraint", "addPrimaryKey",
                           "addUniqueConstraint", "addNotNullConstraint", "createView", "createSequence", "renameTable",
                           "renameColumn", "renameView", "addDefaultValue", "addLookupTable", "tagDatabase",
                           "addAutoIncrement", "createSynonym", "addCheckConstraint"}
NO_SON_CAMBIOS = {"comment", "preConditions", "precondition", "rollback", "validCheckSum"}
DML = re.compile(r"(?i)\b(INSERT\s+INTO|UPDATE\s+\S+\s+SET|DELETE\s+FROM|MERGE\s+INTO)\b")
REAPLICABLE = re.compile(r"(?i)\bCREATE\s+OR\s+REPLACE\b")


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1]


def _changeset(inf: Informe, donde: str, cid: str, autor: str, labels: str, run_on_change: bool,
               cambios: list[tuple[str, str]], tiene_rollback: bool, vistos: dict[tuple[str, str], str]) -> None:
    nombre = f"changeset {autor or '?'}:{cid or '?'}"
    if not cid or not autor:
        inf.error(donde, f"{nombre} sin id o sin author")
    elif (cid, autor) in vistos:
        inf.error(donde, f"{nombre} repetido (también en {vistos[(cid, autor)]})")
    else:
        vistos[(cid, autor)] = donde
    if len(cambios) > 1:
        inf.aviso(donde, f"{nombre} tiene {len(cambios)} cambios: uno por changeset (datos-versionado §3)")
    etiquetas = {e.strip().lower() for e in re.split(r"[,\s]+", labels or "") if e.strip()}
    for tipo, texto in cambios:
        if tipo == "dropAll":
            inf.error(donde, f"{nombre}: dropAll borra todo el esquema; no se permite")
        es_datos = tipo in CAMBIOS_DATOS or (tipo in ("sql", "sqlFile", "formatted") and DML.search(texto or ""))
        if es_datos and ETIQUETA_DATOS not in etiquetas:
            inf.error(donde, f"{nombre} cambia datos ({tipo}) sin la etiqueta «{ETIQUETA_DATOS}»: se ejecutaría en el despliegue normal sin autorización")
        if tipo not in CON_ROLLBACK_AUTOMATICO and not tiene_rollback:
            inf.error(donde, f"{nombre}: «{tipo}» no tiene rollback automático y no lleva rollback escrito")
        if tipo in ("dropTable", "dropColumn"):
            inf.aviso(donde, f"{nombre}: {tipo} quita estructura; ¿es de algo existente? necesita decisión y copia previa")
        if run_on_change and not (tipo in ("createView", "createProcedure", "createFunction", "createPackage", "createPackageBody",
                                           "createTrigger") or REAPLICABLE.search(texto or "")):
            inf.aviso(donde, f"{nombre}: runOnChange solo para código reaplicable (CREATE OR REPLACE)")


def revisar_liquibase(rutas: list[Path], inf: Informe) -> int:
    archivos: list[Path] = []
    for r in rutas:
        archivos += sorted(x for x in r.rglob("*") if x.is_file()) if r.is_dir() else [r]
    vistos: dict[tuple[str, str], str] = {}
    total = 0
    for f in archivos:
        ext = f.suffix.lower()
        if ext in (".yaml", ".yml", ".json"):
            if re.search(r"(?i)changeset", f.read_text(encoding="utf-8-sig", errors="replace")):
                inf.aviso(f.name, "changelog YAML o JSON: el validador no lo revisa; revísalo a mano o usa XML o SQL formateado")
            continue
        if ext == ".xml":
            try:
                raiz = ET.parse(f).getroot()
            except ET.ParseError as e:
                inf.error(f.name, f"XML no válido: {e}")
                continue
            if _local(raiz.tag) != "databaseChangeLog":
                continue
            for cs in raiz.iter():
                if _local(cs.tag) != "changeSet":
                    continue
                total += 1
                hijos = [h for h in cs if _local(h.tag) not in NO_SON_CAMBIOS]
                cambios = []
                for h in hijos:
                    tipo = _local(h.tag)
                    texto = "".join(h.itertext())
                    if tipo == "sqlFile" and h.get("path"):
                        ruta = (f.parent / h.get("path")) if h.get("relativeToChangelogFile") == "true" else Path(h.get("path"))
                        if ruta.is_file():
                            texto = ruta.read_text(encoding="utf-8-sig", errors="replace")
                    cambios.append((tipo, texto))
                rb = [h for h in cs if _local(h.tag) == "rollback"]
                tiene_rb = bool(rb) and (any(len(list(x)) or "".join(x.itertext()).strip() for x in rb))
                _changeset(inf, f.name, cs.get("id", ""), cs.get("author", ""), cs.get("labels", ""),
                           cs.get("runOnChange", "").lower() == "true", cambios, tiene_rb, vistos)
        elif ext == ".sql":
            texto = f.read_text(encoding="utf-8-sig", errors="replace")
            if not re.match(r"(?i)\s*--\s*liquibase\s+formatted\s+sql", texto):
                continue
            partes = re.split(r"(?mi)^\s*--\s*changeset\s+", texto)[1:]
            for parte in partes:
                total += 1
                cabecera, _, cuerpo = parte.partition("\n")
                m = re.match(r'(?:"([^"]+)"|([^:\s]+)):(\S+)(.*)', cabecera.strip())
                autor, cid, attrs = ((m.group(1) or m.group(2)), m.group(3), m.group(4)) if m else ("", "", "")
                labels = re.search(r"(?i)\blabels:(\S+)", attrs)
                roc = bool(re.search(r"(?i)\brunOnChange:true\b", attrs))
                lineas = cuerpo.splitlines()
                rollback = any(re.match(r"(?i)\s*--\s*rollback\s+\S", l) for l in lineas)
                sql = "\n".join(l for l in lineas if not re.match(r"\s*--", l))
                sentencias = [x for x in re.split(r";\s*(?:\n|$)|^\s*/\s*$", sql, flags=re.M) if x and x.strip()]
                cambios = []
                for st in sentencias:
                    st = st.strip()
                    if re.match(r"(?is)CREATE\s+TABLE\b", st):
                        tipo = "createTable"
                    elif re.match(r"(?is)CREATE\s+(UNIQUE\s+)?INDEX\b", st):
                        tipo = "createIndex"
                    elif re.match(r"(?is)CREATE\s+(OR\s+REPLACE\s+)?VIEW\b", st):
                        tipo = "createView"
                    else:
                        tipo = "formatted"
                    cambios.append((tipo, st))
                # en SQL formateado Liquibase no genera rollback: todo cambio necesita «--rollback»
                _changeset(inf, f.name, cid, autor, labels.group(1) if labels else "", roc,
                           [(t if t == "formatted" else "formatted", x) for t, x in cambios], rollback, vistos)
    return total


# ---------------------------------------------------------------- principal

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("modelo", nargs="?", help="documento doc/datos/<nombre>.md")
    ap.add_argument("--ddl", nargs="+", default=[], help="archivos .sql o carpetas de migraciones")
    ap.add_argument("--heredado", nargs="+", default=[], help="DDL o línea base de lo que YA existe: no se le exige el estándar")
    ap.add_argument("--liquibase", nargs="+", default=[], help="changelogs de Liquibase (XML o SQL formateado) o su carpeta")
    a = ap.parse_args()
    if not a.modelo and not a.ddl and not a.liquibase and not a.heredado:
        ap.print_help()
        return 2
    inf = Informe()
    ent: set[str] = set()
    exist_modelo: set[str] = set()
    faltan = [r for r in a.ddl + a.heredado + a.liquibase + ([a.modelo] if a.modelo else []) if not Path(r).exists()]
    if faltan:
        print(f"No existe: {', '.join(faltan)}", file=sys.stderr)
        return 2
    if a.modelo:
        ent, exist_modelo = revisar_documento(Path(a.modelo), inf)
    heredadas: set[str] = set()
    if a.heredado:
        heredadas = revisar_ddl([Path(r) for r in a.heredado], inf, heredado=True)
    if a.ddl:
        tablas = revisar_ddl([Path(r) for r in a.ddl], inf, existentes=heredadas | exist_modelo)
        if a.modelo and ent:
            for t in sorted(ent - tablas - heredadas - exist_modelo):
                inf.aviso("modelo↔DDL", f"la entidad {t} no tiene CREATE TABLE en el DDL revisado")
            for t in sorted(tablas - ent):
                inf.aviso("modelo↔DDL", f"la tabla {t} no está en el modelo")
        for t in sorted(tablas & (heredadas | exist_modelo)):
            inf.error("modelo↔DDL", f"el DDL nuevo vuelve a crear la tabla existente {t}: lo existente no se recrea")
    n_cs = revisar_liquibase([Path(r) for r in a.liquibase], inf) if a.liquibase else 0
    if a.liquibase and not n_cs:
        inf.aviso("liquibase", "no se ha encontrado ningún changeset (¿XML con databaseChangeLog o SQL «--liquibase formatted sql»?)")
    for l in inf.errores + inf.avisos + inf.notas:
        print(l)
    nombre = Path(a.modelo).name if a.modelo else ("Liquibase" if a.liquibase and not a.ddl else "DDL")
    extra = f" · {n_cs} changeset(s)" if a.liquibase else ""
    print(f"{nombre} · {len(inf.errores)} error(es) · {len(inf.avisos)} aviso(s) · {len(inf.notas)} nota(s){extra}")
    return 1 if inf.errores else 0


if __name__ == "__main__":
    sys.exit(main())
