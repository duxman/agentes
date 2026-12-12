#!/usr/bin/env python3
"""Resume una especificación OpenAPI/Swagger para decidir qué operaciones publicar como tools MCP.

Uso:
    python resumen_openapi.py spec.json|spec.yaml [--solo-lectura] [--catalogo]

--solo-lectura  muestra solo GET (y POST cuyo operationId/resumen sugiera búsqueda, marcados como "revisar").
--catalogo      imprime además un borrador del bloque `operaciones:` para catalogo-apis.yaml.

Solo usa la biblioteca estándar; para YAML necesita PyYAML instalado.
"""
import json
import re
import sys
from pathlib import Path

METODOS = ["get", "post", "put", "patch", "delete", "head", "options"]
PATRON_BUSQUEDA = re.compile(r"search|query|find|list|buscar|consulta|filter", re.I)


def cargar(ruta: Path) -> dict:
    texto = ruta.read_text(encoding="utf-8")
    if ruta.suffix.lower() in (".yaml", ".yml"):
        try:
            import yaml  # type: ignore
        except ImportError:
            sys.exit("Para YAML instala PyYAML: pip install pyyaml")
        return yaml.safe_load(texto)
    return json.loads(texto)


def parametros(op: dict, comunes: list) -> list[str]:
    salida = []
    for p in comunes + op.get("parameters", []):
        if "$ref" in p:
            salida.append(p["$ref"].split("/")[-1])
            continue
        marca = "*" if p.get("required") else ""
        salida.append(f"{p.get('name')}{marca}({p.get('in')})")
    if "requestBody" in op:
        salida.append("body")
    return salida


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    solo_lectura = "--solo-lectura" in sys.argv
    con_catalogo = "--catalogo" in sys.argv

    spec = cargar(Path(args[0]))
    version = spec.get("openapi") or spec.get("swagger") or "?"
    info = spec.get("info", {})
    servidores = [s.get("url") for s in spec.get("servers", [])] or [spec.get("host", "")]
    print(f"# {info.get('title', 'sin título')} v{info.get('version', '?')}  (OpenAPI {version})")
    print(f"Servidores: {', '.join(filter(None, servidores)) or 'no indicados'}\n")

    filas, total, sin_id = [], 0, 0
    for ruta, item in spec.get("paths", {}).items():
        comunes = item.get("parameters", [])
        for metodo in METODOS:
            op = item.get(metodo)
            if not op:
                continue
            total += 1
            op_id = op.get("operationId")
            if not op_id:
                sin_id += 1
            resumen = (op.get("summary") or op.get("description") or "").strip().split("\n")[0][:90]
            if metodo == "get":
                clase = "lectura"
            elif metodo == "post" and PATRON_BUSQUEDA.search(f"{op_id or ''} {resumen} {ruta}"):
                clase = "revisar (¿búsqueda por POST?)"
            else:
                clase = "escritura"
            if solo_lectura and clase == "escritura":
                continue
            filas.append((metodo.upper(), ruta, op_id or "(sin operationId)", clase,
                          ", ".join(parametros(op, comunes)), ",".join(op.get("tags", [])), resumen))

    print(f"Operaciones: {total} en total, {len(filas)} mostradas, {sin_id} sin operationId\n")
    print("| Método | Ruta | operationId | Clase | Parámetros (*=obligatorio) | Tags | Resumen |")
    print("|---|---|---|---|---|---|---|")
    for f in filas:
        print("| " + " | ".join(x.replace("|", "/") for x in f) + " |")

    if sin_id:
        print("\nAviso: hay operaciones sin operationId; asígnales uno (o nombre en `renombrados`) antes de publicarlas.")

    if con_catalogo:
        print("\n# Borrador para catalogo-apis.yaml (revisa y deja solo lo necesario)")
        print("operaciones:")
        for metodo, ruta, op_id, clase, *_ in filas:
            if clase != "escritura" and not op_id.startswith("("):
                comentario = "" if clase == "lectura" else "   # revisar: POST"
                print(f"  - {op_id}{comentario}   # {metodo} {ruta}")


if __name__ == "__main__":
    main()
