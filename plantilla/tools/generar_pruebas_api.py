#!/usr/bin/env python3
"""Genera una colección de Postman y un plan de JMeter a partir de una especificación OpenAPI.

    python tools/generar_pruebas_api.py openapi.json                       # escribe en pruebas/api/
    python tools/generar_pruebas_api.py http://localhost:8000/openapi.json --salida pruebas/api
    python tools/generar_pruebas_api.py openapi.json --solo-lectura        # solo GET, para carga sin crear datos

Cada petición comprueba el código de respuesta que declara la especificación. Los valores salen de sus
ejemplos; donde no los hay se rellena un valor de relleno que conviene revisar. No ejecuta ninguna prueba.
Lee JSON; para YAML hace falta PyYAML. Solo OpenAPI 3.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

METHODS = ("get", "post", "put", "patch", "delete")


def load(source: str) -> dict:
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source, timeout=30) as response:
            text = response.read().decode("utf-8")
    else:
        text = Path(source).read_text(encoding="utf-8-sig")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        try:
            import yaml
        except ImportError:
            raise SystemExit("La especificación no es JSON. Para YAML instala PyYAML, o expórtala en JSON.")
        return yaml.safe_load(text)


def resolve(spec: dict, node: dict) -> dict:
    """Sigue las referencias internas ($ref) de la especificación."""
    seen = set()
    while isinstance(node, dict) and "$ref" in node and node["$ref"] not in seen:
        seen.add(node["$ref"])
        target = spec
        for part in node["$ref"].lstrip("#/").split("/"):
            target = target[part]
        node = target
    return node


def example(spec: dict, schema: dict, depth: int = 0):
    """Un valor de ejemplo para un esquema."""
    schema = resolve(spec, schema or {})
    for key in ("example", "default"):
        if key in schema:
            return schema[key]
    if schema.get("enum"):
        return schema["enum"][0]
    for key in ("allOf", "oneOf", "anyOf"):
        if schema.get(key):
            parts = [example(spec, s, depth + 1) for s in schema[key]]
            if key == "allOf" and all(isinstance(p, dict) for p in parts):
                return {k: v for part in parts for k, v in part.items()}
            return parts[0]
    kind = schema.get("type")
    if kind == "object" or "properties" in schema:
        if depth > 4:
            return {}
        return {name: example(spec, sub, depth + 1) for name, sub in schema.get("properties", {}).items()}
    if kind == "array":
        return [example(spec, schema.get("items", {}), depth + 1)] if depth <= 4 else []
    formats = {"date": "2026-01-01", "date-time": "2026-01-01T00:00:00Z", "email": "ejemplo@example.com",
               "uuid": "00000000-0000-0000-0000-000000000001"}
    if schema.get("format") in formats:
        return formats[schema["format"]]
    return {"integer": 1, "number": 1.0, "boolean": True}.get(kind, "texto")


def requests_of(spec: dict, read_only: bool) -> list[dict]:
    found = []
    for path, item in spec.get("paths", {}).items():
        shared = item.get("parameters", [])
        for method in METHODS:
            operation = item.get(method)
            if operation is None or (read_only and method != "get"):
                continue
            url, query, headers = path, [], {}
            for raw in shared + operation.get("parameters", []):
                param = resolve(spec, raw)
                value = param.get("example", example(spec, param.get("schema", {})))
                value = str(value).lower() if isinstance(value, bool) else str(value)
                if param["in"] == "path":
                    url = url.replace("{" + param["name"] + "}", quote(value, safe=""))
                elif param["in"] == "query" and param.get("required"):
                    query.append((param["name"], value))
                elif param["in"] == "header" and param.get("required"):
                    headers[param["name"]] = value
            if query:
                url += "?" + urlencode(query)
            body = None
            content = resolve(spec, operation.get("requestBody", {})).get("content", {})
            media = content.get("application/json")
            if media:
                body = media.get("example", example(spec, media.get("schema", {})))
                headers["Content-Type"] = "application/json"
            codes = sorted(c for c in operation.get("responses", {}) if re.fullmatch(r"2\d\d", str(c)))
            found.append({
                "name": operation.get("operationId") or f"{method.upper()} {path}",
                "group": (operation.get("tags") or ["general"])[0],
                "method": method.upper(), "url": url, "headers": headers, "body": body,
                "status": int(codes[0]) if codes else 200,
                "secured": bool(operation.get("security", spec.get("security"))),
            })
    return found


def postman(title: str, base: str, requests: list[dict]) -> dict:
    groups: dict[str, list] = {}
    for r in requests:
        headers = dict(r["headers"])
        if r["secured"]:
            headers["Authorization"] = "Bearer {{token}}"
        request = {"method": r["method"], "url": "{{baseUrl}}" + r["url"],
                   "header": [{"key": k, "value": v} for k, v in headers.items()]}
        if r["body"] is not None:
            request["body"] = {"mode": "raw", "raw": json.dumps(r["body"], ensure_ascii=False, indent=2)}
        check = [f'pm.test("responde {r["status"]}", function () {{',
                 f'    pm.response.to.have.status({r["status"]});', "});"]
        groups.setdefault(r["group"], []).append(
            {"name": r["name"], "request": request,
             "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": check}}]})
    return {
        "info": {"name": title, "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
        "item": [{"name": name, "item": items} for name, items in groups.items()],
        "variable": [{"key": "baseUrl", "value": base}, {"key": "token", "value": ""}],
    }


def element(parent, tag: str, name: str = None, text: str = None, **attributes):
    node = ET.SubElement(parent, tag, attributes)
    if name is not None:
        node.set("name", name)
    if text is not None:
        node.text = text
    return node


def component(parent, tag: str, gui: str, name: str, test_class: str = None):
    """Un elemento de JMeter seguido de su hashTree, donde van sus hijos."""
    node = element(parent, tag, guiclass=gui, testclass=test_class or tag, testname=name, enabled="true")
    return node, element(parent, "hashTree")


def prop(parent, name: str, value, kind: str = "stringProp"):
    return element(parent, kind, name=name, text=str(value))


def jmeter(title: str, base: str, requests: list[dict]) -> ET.ElementTree:
    url = urlsplit(base)
    root = ET.Element("jmeterTestPlan", version="1.2", properties="5.0")
    tree = element(root, "hashTree")
    _, plan_tree = component(tree, "TestPlan", "TestPlanGui", title)
    group, group_tree = component(plan_tree, "ThreadGroup", "ThreadGroupGui", "Usuarios")
    prop(group, "ThreadGroup.num_threads", "${__P(usuarios,1)}")
    prop(group, "ThreadGroup.ramp_time", "${__P(rampa,1)}")
    prop(group, "ThreadGroup.on_sample_error", "continue")
    loop = element(group, "elementProp", name="ThreadGroup.main_controller", elementType="LoopController",
                   guiclass="LoopControlPanel", testclass="LoopController", enabled="true")
    prop(loop, "LoopController.loops", "${__P(vueltas,1)}")
    prop(loop, "LoopController.continue_forever", "false", "boolProp")
    for r in requests:
        sampler, sampler_tree = component(group_tree, "HTTPSamplerProxy", "HttpTestSampleGui", r["name"])
        prop(sampler, "HTTPSampler.protocol", "${__P(protocolo,%s)}" % (url.scheme or "http"))
        prop(sampler, "HTTPSampler.domain", "${__P(host,%s)}" % (url.hostname or "localhost"))
        prop(sampler, "HTTPSampler.port", "${__P(puerto,%s)}" % (url.port or (443 if url.scheme == "https" else 80)))
        prop(sampler, "HTTPSampler.path", url.path.rstrip("/") + r["url"])
        prop(sampler, "HTTPSampler.method", r["method"])
        prop(sampler, "HTTPSampler.follow_redirects", "true", "boolProp")
        prop(sampler, "HTTPSampler.use_keepalive", "true", "boolProp")
        if r["body"] is not None:
            prop(sampler, "HTTPSampler.postBodyRaw", "true", "boolProp")
            arguments = element(sampler, "elementProp", name="HTTPsampler.Arguments", elementType="Arguments")
            collection = element(arguments, "collectionProp", name="Arguments.arguments")
            argument = element(collection, "elementProp", name="", elementType="HTTPArgument")
            prop(argument, "HTTPArgument.always_encode", "false", "boolProp")
            prop(argument, "Argument.value", json.dumps(r["body"], ensure_ascii=False))
            prop(argument, "Argument.metadata", "=")
        headers = dict(r["headers"])
        if r["secured"]:
            headers["Authorization"] = "Bearer ${__P(token,)}"
        if headers:
            manager, _ = component(sampler_tree, "HeaderManager", "HeaderPanel", "Cabeceras")
            collection = element(manager, "collectionProp", name="HeaderManager.headers")
            for key, value in headers.items():
                header = element(collection, "elementProp", name="", elementType="Header")
                prop(header, "Header.name", key)
                prop(header, "Header.value", value)
        assertion, _ = component(sampler_tree, "ResponseAssertion", "AssertionGui", f"responde {r['status']}")
        strings = element(assertion, "collectionProp", name="Asserion.test_strings")  # la errata es de JMeter
        prop(strings, str(r["status"]), r["status"])
        prop(assertion, "Assertion.test_field", "Assertion.response_code")
        prop(assertion, "Assertion.test_type", 8, "intProp")  # 8 = igual a
    ET.indent(root)
    return ET.ElementTree(root)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("especificacion", help="archivo o URL de OpenAPI 3")
    parser.add_argument("--salida", type=Path, default=Path("pruebas/api"))
    parser.add_argument("--base", help="URL de la API; por defecto, el primer servidor o http://localhost:8000")
    parser.add_argument("--solo-lectura", action="store_true", help="solo peticiones GET")
    args = parser.parse_args()

    spec = load(args.especificacion)
    if not str(spec.get("openapi", "")).startswith("3"):
        raise SystemExit("Solo se admite OpenAPI 3.")
    servers = spec.get("servers") or [{}]
    base = args.base or servers[0].get("url", "")
    if not base.startswith(("http://", "https://")):
        base = "http://localhost:8000" + base.rstrip("/")
    base = base.rstrip("/")
    requests = requests_of(spec, args.solo_lectura)
    if not requests:
        raise SystemExit("La especificación no tiene operaciones que probar.")
    title = spec.get("info", {}).get("title", "API")

    args.salida.mkdir(parents=True, exist_ok=True)
    collection = args.salida / "coleccion.postman.json"
    collection.write_text(json.dumps(postman(title, base, requests), ensure_ascii=False, indent=2), encoding="utf-8")
    plan = args.salida / "plan-carga.jmx"
    jmeter(title, base, requests).write(plan, encoding="UTF-8", xml_declaration=True)
    print(f"{len(requests)} peticiones contra {base}\n  Postman: {collection}\n  JMeter:  {plan}\n"
          f"Carga (solo en entornos de prueba): jmeter -n -t {plan} -Jusuarios=20 -Jrampa=30 -Jvueltas=10 -l resultados.jtl")
    return 0


if __name__ == "__main__":
    sys.exit(main())
