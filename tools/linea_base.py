#!/usr/bin/env python3
"""Línea base de Liquibase para una base de datos existente: empieza a versionarla SOLO con su estructura.

SOLO POR PETICIÓN EXPRESA DEL USUARIO (datos-versionado §5): un proyecto que no usa Liquibase sigue como está; esto
no se lanza porque falte el versionado. La base existente no se cambia (datos-modelado §0): esto no ejecuta nada contra ella. Prepara las órdenes, comprueba
lo que Liquibase genera y lo deja listo para marcarlo como ya aplicado. Las órdenes de Liquibase las lanza el usuario,
o un agente con su autorización (el arnés pregunta siempre), y solo contra desarrollo primero.

    py -3 tools/linea_base.py plan --esquema VENTAS                         # muestra los pasos y las órdenes exactas
    py -3 tools/linea_base.py plan --esquema VENTAS --sqlcl --salida doc/datos/linea-base-ventas.md
    py -3 tools/linea_base.py comprobar db/changelog/base/linea-base.xml    # ¿solo estructura? (no escribe)
    py -3 tools/linea_base.py marcar db/changelog/base/linea-base.xml --peticion "Antonio, 2026-11-22"

Pasos (datos-versionado §5):
  1. generate-changelog solo con tipos de estructura (nunca «data»), contra desarrollo.
  2. comprobar: ningún cambio de datos, ningún CSV de datos, objetos fuera de la línea base anotados.
  3. marcar: etiqueta «linea-base», autor «linea-base», precondición que marca como ejecutado lo que ya existe
     (onFail MARK_RAN) e include al principio de un changelog maestro nuevo. Se hace ANTES de sincronizar.
  4. changelog-sync-sql para revisar y changelog-sync para anotar la línea base como aplicada en cada entorno.
Solo biblioteca estándar. «comprobar» sale con 1 si encuentra datos o un changelog no válido.
"""
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "http://www.liquibase.org/xml/ns/dbchangelog"
ETIQUETA = "linea-base"
TIPOS_ESTRUCTURA = "tables,columns,primarykeys,uniqueconstraints,foreignkeys,indexes,views,sequences"
CAMBIOS_DATOS = {"insert", "update", "delete", "loadData", "loadUpdateData"}
DML = re.compile(r"(?i)\b(INSERT\s+INTO|UPDATE\s+\S+\s+SET|DELETE\s+FROM|MERGE\s+INTO)\b")
NO_SON_CAMBIOS = {"comment", "preConditions", "rollback", "validCheckSum"}
QUEDAN_FUERA = ("Procedimientos, funciones, paquetes y disparadores: en Liquibase Community no entran en generate-changelog "
                "(esos tipos son de Liquibase Secure). Se versionan después como código reaplicable, un archivo por "
                "objeto y runOnChange, sin cambiar lo que hay.",
                "Permisos, sinónimos, tablespaces y particiones: revísalos a mano en el changelog generado.",
                "Los datos: no entran nunca en la línea base. Copiar datos es una migración de datos aparte, con "
                "autorización (datos-versionado §4).")


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1]


# ---------------------------------------------------------------- plan

def plan(esquema: str, destino: str, sqlcl: bool) -> str:
    archivo = f"{destino.rstrip('/')}/linea-base.xml"
    maestro = str(Path(destino).parent / "changelog-maestro.xml").replace("\\", "/")
    if sqlcl:
        generar = (f"SQL> connect <conexión de DESARROLLO guardada>\n"
                   f"SQL> lb generate-changelog -changelog-file {archivo}\n"
                   f"     (comprueba antes con «lb help generate-changelog» que tu SQLcl admite los tipos "
                   f"{TIPOS_ESTRUCTURA} y que no incluye «data»; si no, usa Liquibase de línea de órdenes)")
        sync_sql = f"SQL> lb changelog-sync-sql -changelog-file {maestro} -labels {ETIQUETA} -output-file linea-base-sync.sql"
        sync = f"SQL> lb changelog-sync -changelog-file {maestro} -labels {ETIQUETA}"
    else:
        generar = (f"liquibase generate-changelog --changelog-file={archivo} --schemas={esquema} "
                   f"--diff-types={TIPOS_ESTRUCTURA} --author={ETIQUETA} --label-filter={ETIQUETA}")
        sync_sql = f"liquibase changelog-sync-sql --changelog-file={maestro} --label-filter={ETIQUETA} --output-file=linea-base-sync.sql"
        sync = f"liquibase changelog-sync --changelog-file={maestro} --label-filter={ETIQUETA}"
    fuera = "\n".join(f"- {x}" for x in QUEDAN_FUERA)
    return f"""# Línea base de Liquibase · esquema {esquema}

> **Solo porque el usuario lo ha pedido expresamente** para este esquema. Sin esa petición, el proyecto sigue
> desplegando como hasta ahora y esto no se hace.

Empieza a versionar una base de datos **existente** con **solo su estructura**. No cambia la base: genera el changelog
de lo que hay y lo anota como ya aplicado. Los datos no entran (`datos-versionado.instructions.md`, §5).

**Antes:** conexión guardada de **desarrollo** (sin usuario ni contraseña en la orden), carpeta `{destino}` vacía y
rama de Git propia. Cada orden de Liquibase la autoriza el usuario: el arnés pregunta siempre.

## 1. Generar el changelog de la estructura (contra desarrollo)

```
{generar}
```

Tipos: `{TIPOS_ESTRUCTURA}`. **Nunca `data`** ni `--data-output-directory`.

## 2. Comprobar que es solo estructura (no conecta con la base)

```
py -3 tools/linea_base.py comprobar {archivo}
py -3 tools/check_modelo_datos.py --liquibase {archivo}
```

Se revisa, no se «arregla»: nombres, tipos y faltas del estándar se quedan como están.

## 3. Marcar la línea base (antes de sincronizar)

```
py -3 tools/linea_base.py marcar {archivo} --peticion "<quién lo pidió y cuándo>"
```

Etiqueta `{ETIQUETA}` y autor `{ETIQUETA}` en cada changeset, precondición que da por ejecutado lo que ya existe
(`onFail="MARK_RAN"`) y `{maestro}` con la línea base como primer `include`. Después, `git add` y commit.

## 4. Anotar la línea base como aplicada, entorno a entorno

```
{sync_sql}
{sync}
```

Primero `changelog-sync-sql` y se lee el SQL: solo debe insertar filas en `DATABASECHANGELOG`. Después
`changelog-sync`. En desarrollo primero; en el resto de entornos, el usuario.

## Lo que queda fuera de la línea base

{fuera}

## Después

Todo cambio nuevo va en `db/changelog/<versión>/`, añadido al maestro detrás de la línea base, con las reglas de
`datos-versionado.instructions.md`. La línea base no se edita nunca.
"""


# ---------------------------------------------------------------- comprobar

def _cargar(ruta: Path):
    try:
        return ET.parse(ruta)
    except ET.ParseError as e:
        raise SystemExit(f"ERROR  {ruta.name}: XML no válido: {e}") from e


def comprobar(ruta: Path) -> int:
    if ruta.suffix.lower() != ".xml":
        print(f"ERROR  {ruta.name}: la línea base se genera en XML (generate-changelog --changelog-file=….xml)")
        return 1
    arbol = _cargar(ruta)
    raiz = arbol.getroot()
    errores: list[str] = []
    avisos: list[str] = []
    if _local(raiz.tag) != "databaseChangeLog":
        errores.append("no es un changelog de Liquibase (falta databaseChangeLog)")
    tipos: dict[str, int] = {}
    n = 0
    for cs in raiz.iter():
        if _local(cs.tag) != "changeSet":
            continue
        n += 1
        ident = f"{cs.get('author', '?')}:{cs.get('id', '?')}"
        for h in cs:
            tipo = _local(h.tag)
            if tipo in NO_SON_CAMBIOS:
                continue
            tipos[tipo] = tipos.get(tipo, 0) + 1
            texto = "".join(h.itertext())
            if tipo in CAMBIOS_DATOS or (tipo in ("sql", "sqlFile") and DML.search(texto)):
                errores.append(f"changeset {ident}: «{tipo}» copia datos; la línea base es solo estructura")
            if tipo in ("dropTable", "dropColumn", "dropIndex", "dropView", "dropAll", "dropForeignKeyConstraint"):
                errores.append(f"changeset {ident}: «{tipo}» quita algo; una línea base solo describe lo que hay")
    csv = sorted(p.name for p in ruta.parent.rglob("*.csv"))
    if csv:
        errores.append(f"hay CSV de datos junto a la línea base ({', '.join(csv[:3])}…): se generó con datos; bórralos y repite sin «data»")
    if not n:
        errores.append("no hay ningún changeset")
    if not tipos.get("createTable"):
        avisos.append("no hay ninguna tabla: ¿el esquema (--schemas) es el correcto?")
    for p in QUEDAN_FUERA[:2]:
        avisos.append(p)
    for e in errores:
        print(f"ERROR  {ruta.name}: {e}")
    for a in avisos:
        print(f"AVISO  {ruta.name}: {a}")
    resumen = ", ".join(f"{v} {k}" for k, v in sorted(tipos.items()))
    print(f"{ruta.name} · {n} changeset(s) · {resumen or 'sin cambios'} · {len(errores)} error(es)")
    return 1 if errores else 0


# ---------------------------------------------------------------- marcar

def _precondicion(cs: ET.Element, ns: str) -> None:
    """Si el objeto ya existe, el changeset se da por ejecutado (MARK_RAN) en lugar de fallar o recrearlo."""
    if any(_local(h.tag) == "preConditions" for h in cs):
        return
    cambio = next((h for h in cs if _local(h.tag) not in NO_SON_CAMBIOS), None)
    if cambio is None:
        return
    tipo = _local(cambio.tag)
    q = (lambda t: f"{{{ns}}}{t}") if ns else (lambda t: t)
    cond = None
    if tipo == "createTable" and cambio.get("tableName"):
        cond = ET.Element(q("tableExists"), {"tableName": cambio.get("tableName")})
    elif tipo == "createView" and cambio.get("viewName"):
        cond = ET.Element(q("viewExists"), {"viewName": cambio.get("viewName")})
    elif tipo == "createIndex" and cambio.get("indexName"):
        cond = ET.Element(q("indexExists"), {"indexName": cambio.get("indexName")})
    elif tipo == "createSequence" and cambio.get("sequenceName"):
        cond = ET.Element(q("sequenceExists"), {"sequenceName": cambio.get("sequenceName")})
    elif tipo == "addForeignKeyConstraint" and cambio.get("constraintName"):
        cond = ET.Element(q("foreignKeyConstraintExists"), {"foreignKeyName": cambio.get("constraintName")})
    elif tipo == "addPrimaryKey" and cambio.get("tableName"):
        cond = ET.Element(q("primaryKeyExists"), {"tableName": cambio.get("tableName")})
    if cond is None:
        return
    if cambio.get("schemaName"):
        cond.set("schemaName", cambio.get("schemaName"))
    pre = ET.Element(q("preConditions"), {"onFail": "MARK_RAN"})
    pre.append(cond)
    cs.insert(0, pre)


def marcar(ruta: Path, peticion: str) -> int:
    if not (peticion or "").strip():
        print("No se marca: falta --peticion \"<quién lo pidió y cuándo>\". Adoptar el versionado es solo por petición "
              "expresa del usuario (datos-versionado §5).")
        return 1
    if comprobar(ruta):
        print("No se marca: corrige primero los errores de «comprobar».")
        return 1
    ET.register_namespace("", NS)
    arbol = _cargar(ruta)
    raiz = arbol.getroot()
    ns = raiz.tag[1:].split("}")[0] if raiz.tag.startswith("{") else ""
    cambiados = 0
    for i, cs in enumerate([c for c in raiz.iter() if _local(c.tag) == "changeSet"], start=1):
        etiquetas = {e.strip() for e in (cs.get("labels") or "").split(",") if e.strip()}
        if ETIQUETA not in etiquetas:
            cs.set("labels", ",".join(sorted(etiquetas | {ETIQUETA})))
        cs.set("author", ETIQUETA)
        if not cs.get("id", "").startswith("base-"):
            cs.set("id", f"base-{i:04d}-{cs.get('id', '')}".rstrip("-"))
        _precondicion(cs, ns)
        cambiados += 1
    ET.indent(arbol, space="    ")
    arbol.write(ruta, encoding="utf-8", xml_declaration=True)
    maestro = ruta.parent.parent / "changelog-maestro.xml"
    rel = f"{ruta.parent.name}/{ruta.name}"
    if not maestro.exists():
        maestro.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<!-- Changelog maestro: la línea base primero; detrás, solo se añaden includes (datos-versionado §2). -->\n"
            f"<!-- Versionado adoptado por petición expresa: {peticion.replace('--', '-')} -->\n"
            f'<databaseChangeLog xmlns="{NS}">\n'
            f'    <include file="{rel}" relativeToChangelogFile="true"/>\n'
            "</databaseChangeLog>\n", encoding="utf-8")
        print(f"Creado {maestro.as_posix()} con la línea base como primer include.")
    elif rel not in maestro.read_text(encoding="utf-8"):
        print(f"AVISO  {maestro.name} ya existe y no incluye {rel}: añádela tú como PRIMER include (no se reordena un maestro en uso).")
    print(f"Marcados {cambiados} changeset(s) con etiqueta y autor «{ETIQUETA}» y precondición MARK_RAN. "
          "Siguiente: changelog-sync-sql, revisar y changelog-sync (lo autoriza el usuario).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    p = sub.add_parser("plan", help="muestra los pasos y las órdenes exactas; no ejecuta nada")
    p.add_argument("--esquema", required=True)
    p.add_argument("--destino", default="db/changelog/base")
    p.add_argument("--sqlcl", action="store_true", help="órdenes de SQLcl (lb) en lugar de Liquibase")
    p.add_argument("--salida", help="escribe el plan en este archivo (p. ej. doc/datos/linea-base-<esquema>.md)")
    c = sub.add_parser("comprobar", help="comprueba que el changelog generado es solo estructura; no escribe")
    c.add_argument("changelog")
    m = sub.add_parser("marcar", help="etiqueta, autor, precondición MARK_RAN y changelog maestro")
    m.add_argument("changelog")
    m.add_argument("--peticion", default="", help="quién pidió adoptar el versionado y cuándo (obligatorio)")
    a = ap.parse_args()
    if a.orden == "plan":
        texto = plan(a.esquema, a.destino, a.sqlcl)
        if a.salida:
            Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
            Path(a.salida).write_text(texto, encoding="utf-8")
            print(f"Plan escrito en {a.salida}")
        else:
            print(texto)
        return 0
    ruta = Path(a.changelog)
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    return comprobar(ruta) if a.orden == "comprobar" else marcar(ruta, a.peticion)


if __name__ == "__main__":
    sys.exit(main())
