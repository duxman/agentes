#!/usr/bin/env python3
"""Comprueba que el contrato de una API (OpenAPI 3) se entiende sin leer el código: por una persona, por otro programa o por un agente de IA (MCP).

    python tools/check_api.py doc/api/openapi.json
    python tools/check_api.py http://localhost:8000/openapi.json     # el del servicio en marcha

Errores (hacen fallar): operación sin operationId, repetido o que no vale como nombre de herramienta de MCP;
sin summary ni description; entrada o salida JSON sin esquema o con un objeto sin forma; GET con cuerpo o que
no dice qué devuelve.
Avisos: descripción demasiado corta, parámetro sin descripción, lista sin paginar, operación sin ningún error
declarado o que no dice cómo se autentica.

La regla es .claude/rules/api.md. Lee JSON; para YAML hace falta PyYAML. Solo OpenAPI 3. No llama a ninguna operación.
"""
from __future__ import annotations

import re
import sys

from generar_pruebas_api import METHODS, load, resolve

TOOL_NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}")  # nombre de herramienta de MCP (especificación 2026-07-28)
PAGING = {"limit", "offset", "page", "size", "cursor", "after", "before", "first", "last", "top", "skip", "max",
          "perpage", "pagesize", "pagenumber", "maxresults"}
LIST_FIELDS = ("items", "data", "results", "content", "elements", "records")  # dónde suele ir la lista cuando va envuelta
SHORT = 20  # con menos letras una descripción no dice cuándo usar la operación


def kinds(schema: dict) -> list:
    kind = schema.get("type")
    return kind if isinstance(kind, list) else [kind]


def shapeless(spec: dict, schema) -> bool:
    """Un esquema que no dice qué forma tiene el dato: vacío, o un objeto sin propiedades."""
    schema = resolve(spec, schema or {})
    if not isinstance(schema, dict) or not schema:
        return True
    if any(key in schema for key in ("allOf", "oneOf", "anyOf", "properties", "enum", "const")):
        return False
    if isinstance(schema.get("additionalProperties"), dict):  # un diccionario con valores de un tipo
        return False
    if "array" in kinds(schema):
        return shapeless(spec, schema.get("items"))
    return any(kind in (None, "object") for kind in kinds(schema))


def json_media(spec: dict, holder) -> list[dict]:
    """Los contenidos JSON de un cuerpo o de una respuesta."""
    content = resolve(spec, holder or {}).get("content") or {}
    return [media or {} for kind, media in content.items() if kind.split(";")[0].strip().endswith("json")]


def is_list(spec: dict, schema) -> bool:
    schema = resolve(spec, schema or {})
    if "array" in kinds(schema):
        return True
    properties = schema.get("properties") or {}
    return any("array" in kinds(resolve(spec, properties[name])) for name in LIST_FIELDS if name in properties)


def review(spec: dict) -> tuple[list[str], list[str], int]:
    errors, warnings, count, seen = [], [], 0, {}
    for path, item in (spec.get("paths") or {}).items():
        item = resolve(spec, item)
        for method in (*METHODS, "head"):
            operation = item.get(method)
            if not isinstance(operation, dict):
                continue
            count += 1
            where = f"{method.upper()} {path}"
            name = operation.get("operationId")
            if not name:
                errors.append(f"[OPERACION] {where}: no tiene operationId; es el nombre con el que se llama a la operación")
            elif not TOOL_NAME.fullmatch(str(name)):
                errors.append(f"[OPERACION] {where}: «{name}» no vale como nombre de herramienta: solo letras sin acento, cifras, _ - y ., y 128 caracteres como mucho")
            elif name in seen:
                errors.append(f"[OPERACION] {where}: el operationId «{name}» ya lo usa {seen[name]}")
            else:
                seen[name] = where

            text = " ".join(str(operation.get(key) or "").strip() for key in ("summary", "description")).strip()
            if not text:
                errors.append(f"[DESCRIPCION] {where}: sin summary ni description; nadie sabe qué hace sin leer el código")
            elif len(text) < SHORT:
                warnings.append(f"[DESCRIPCION] {where}: «{text}» no dice cuándo se usa ni qué devuelve")

            parameters = [resolve(spec, raw) for raw in [*item.get("parameters", []), *operation.get("parameters", [])]]
            for parameter in parameters:
                if not parameter.get("schema") and not parameter.get("content"):
                    errors.append(f"[ENTRADA] {where}: el parámetro «{parameter.get('name')}» no tiene tipo")
            undescribed = [str(p.get("name")) for p in parameters if not str(p.get("description") or "").strip()]
            if undescribed:
                warnings.append(f"[ENTRADA] {where}: parámetros sin descripción: {', '.join(undescribed)}")

            if "requestBody" in operation:
                if method in ("get", "head"):
                    errors.append(f"[LECTURA] {where}: una lectura no lleva cuerpo; los filtros van en la dirección")
                if any(shapeless(spec, media.get("schema")) for media in json_media(spec, operation["requestBody"])):
                    errors.append(f"[ENTRADA] {where}: el cuerpo no tiene esquema o es un objeto sin forma")

            responses = operation.get("responses") or {}
            fine = {str(code): resolve(spec, response) for code, response in responses.items() if re.fullmatch(r"2\d\d|2XX", str(code))}
            bodies = [media for response in fine.values() for media in json_media(spec, response)]
            if any(shapeless(spec, media.get("schema")) for media in bodies):
                errors.append(f"[SALIDA] {where}: la respuesta no tiene esquema o es un objeto sin forma")
            if method == "get" and not any(response.get("content") for response in fine.values()):
                errors.append(f"[SALIDA] {where}: no dice qué devuelve (ninguna respuesta 2xx con contenido)")
            if not any(re.fullmatch(r"[45]\d\d|[45]XX|default", str(code)) for code in responses):
                warnings.append(f"[ERROR] {where}: no declara ningún error (4xx, 5xx o default)")

            names = {re.sub(r"[^a-z]", "", str(p.get("name")).lower()) for p in parameters}
            if method == "get" and not names & PAGING and any(is_list(spec, media.get("schema")) for media in bodies):
                warnings.append(f"[PAGINA] {where}: devuelve una lista y no tiene parámetros de paginación")

            if operation.get("security", spec.get("security")) is None:
                warnings.append(f"[SEGURIDAD] {where}: no dice cómo se autentica (si es pública, security: [])")
    return errors, warnings, count


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) == 2 else 2
    try:
        spec = load(sys.argv[1])
    except (Exception, SystemExit) as error:  # borde del programa: no existe, no responde, no es JSON o falta PyYAML
        print(f"No se puede leer {sys.argv[1]}: {error}", file=sys.stderr)
        return 2
    if not isinstance(spec, dict) or not str(spec.get("openapi", "")).startswith("3."):
        print(f"{sys.argv[1]} no es una especificación OpenAPI 3 (falta «openapi: 3.x»).", file=sys.stderr)
        return 2
    errors, warnings, count = review(spec)
    if not count:
        errors.append("[OPERACION] el contrato no tiene ninguna operación")
    for error in errors:
        print("ERROR  " + error)
    for warning in warnings:
        print("AVISO  " + warning)
    print(f"{count} operación(es) · {len(errors)} error(es) · {len(warnings)} aviso(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
