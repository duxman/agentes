#!/usr/bin/env python3
"""Revisa la definición de flujos de Power Automate (nube) sin ejecutarlos.

    py -3 tools/check_flujo.py flujos/                       # carpeta con solución descomprimida o JSON sueltos
    py -3 tools/check_flujo.py flujos/pedidos.json           # un flujo
    py -3 tools/check_flujo.py exportacion.zip               # solución o paquete exportado (lee Workflows/*.json)

Acepta tres formas del mismo flujo: el JSON de una solución (properties.definition), la definición suelta
(definition) y el objeto con triggers y actions en la raíz. Es una red heurística: no sabe si el flujo hace lo que
se pidió. Eso lo prueba una persona en el entorno (ver power-automate.instructions.md).

Comprueba (ERROR hace fallar; AVISO no):
  ERROR  JSON inválido · sin disparador o sin acciones · runAfter que apunta a una acción que no existe ·
         expresión con paréntesis o comillas sin cerrar · credenciales escritas dentro del flujo ·
         llamadas HTTP por http:// · flujo de tres o más acciones sin ninguna rama de error (Failed o TimedOut)
  AVISO  nombres por defecto («Condition_2») · direcciones y URL de un entorno escritas en el flujo ·
         HTTP sin autenticación · disparador HTTP abierto · recurrencia muy frecuente · bucles sin límite o sin
         concurrencia indicada · secretos sin entradas y salidas seguras · conexiones sin referencia de conexión ·
         flujo sin descripción
Solo biblioteca estándar. Sale con 1 si hay errores.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

NOMBRE_DEFECTO = re.compile(
    r"^(Compose|Condition|Apply_to_each|Scope|Initialize_variable|Set_variable|Append_to_\w+|Switch|Delay|Terminate|"
    r"HTTP|Parse_JSON|Create_\w+|Get_\w+|Update_\w+|Send_\w+|Filter_array|Select|Do_until|Respond_to_\w+)(_\d+)?$")
CLAVE_SECRETA = re.compile(r"(?i)(password|passwd|secret|apikey|api_key|client_secret|token|authorization|bearer)")
CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
URL_ENTORNO = re.compile(r"https?://[^\s\"']*(sharepoint\.com|\.crm\d*\.dynamics\.com|\.azurewebsites\.net|\.internal|localhost|\d+\.\d+\.\d+\.\d+)", re.I)
BEARER = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{12,}")


def cargar(ruta: Path) -> list[tuple[str, str]]:
    """Devuelve pares (nombre, texto JSON) de cada flujo que haya en la ruta (archivo, carpeta o zip)."""
    salida: list[tuple[str, str]] = []
    if ruta.is_dir():
        for f in sorted(ruta.rglob("*.json")):
            if "node_modules" in f.parts or ".agentes" in f.parts:
                continue
            salida.append((str(f), f.read_text(encoding="utf-8-sig")))
    elif ruta.suffix.lower() == ".zip":
        with zipfile.ZipFile(ruta) as z:
            for n in sorted(z.namelist()):
                if n.lower().endswith(".json") and re.search(r"(?i)workflows?/", n):
                    salida.append((f"{ruta.name}:{n}", z.read(n).decode("utf-8-sig")))
    else:
        salida.append((str(ruta), ruta.read_text(encoding="utf-8-sig")))
    return salida


def definicion(datos: dict) -> tuple[dict | None, dict]:
    """Localiza la definición del flujo y las propiedades que la rodean, sea cual sea la envoltura."""
    if isinstance(datos.get("properties"), dict) and isinstance(datos["properties"].get("definition"), dict):
        return datos["properties"]["definition"], datos["properties"]
    if isinstance(datos.get("definition"), dict):
        return datos["definition"], datos
    if "triggers" in datos or "actions" in datos:
        return datos, {}
    return None, {}


def niveles(actions: dict, ruta: str = ""):
    """Recorre las acciones por niveles: cada ámbito, rama o caso es un nivel con sus nombres propios."""
    yield ruta, actions
    for nombre, a in actions.items():
        if not isinstance(a, dict):
            continue
        sub = f"{ruta}/{nombre}"
        if isinstance(a.get("actions"), dict):
            yield from niveles(a["actions"], sub)
        if isinstance(a.get("else"), dict) and isinstance(a["else"].get("actions"), dict):
            yield from niveles(a["else"]["actions"], sub + "/else")
        if isinstance(a.get("default"), dict) and isinstance(a["default"].get("actions"), dict):
            yield from niveles(a["default"]["actions"], sub + "/default")
        if isinstance(a.get("cases"), dict):
            for c, v in a["cases"].items():
                if isinstance(v, dict) and isinstance(v.get("actions"), dict):
                    yield from niveles(v["actions"], f"{sub}/{c}")


def cadenas(nodo, ruta=""):
    """Recorre todos los textos del flujo con su ruta, para buscar expresiones, credenciales y direcciones."""
    if isinstance(nodo, dict):
        for k, v in nodo.items():
            yield from cadenas(v, f"{ruta}/{k}")
    elif isinstance(nodo, list):
        for i, v in enumerate(nodo):
            yield from cadenas(v, f"{ruta}[{i}]")
    elif isinstance(nodo, str):
        yield ruta, nodo


def expresion_equilibrada(texto: str) -> bool:
    """Comprueba que los paréntesis y las comillas simples de una expresión @… están cerrados."""
    fuera, profundidad, i = True, 0, 0
    while i < len(texto):
        c = texto[i]
        if c == "'":
            if not fuera and texto[i + 1:i + 2] == "'":
                i += 2
                continue
            fuera = not fuera
        elif fuera and c == "(":
            profundidad += 1
        elif fuera and c == ")":
            profundidad -= 1
            if profundidad < 0:
                return False
        i += 1
    return fuera and profundidad == 0


def revisar(nombre: str, texto: str, errores: list[str], avisos: list[str]) -> int:
    """Revisa un flujo y anota sus errores y avisos; devuelve cuántas acciones tiene."""
    try:
        datos = json.loads(texto)
    except json.JSONDecodeError as e:
        errores.append(f"{nombre}: JSON inválido (línea {e.lineno}): {e.msg}")
        return 0
    if not isinstance(datos, dict):
        return 0
    d, props = definicion(datos)
    if d is None:
        return 0                      # un JSON que no es un flujo (manifiesto, configuración) se ignora
    triggers, actions = d.get("triggers") or {}, d.get("actions") or {}
    if not triggers:
        errores.append(f"{nombre}: no tiene disparador")
    if not actions:
        errores.append(f"{nombre}: no tiene acciones")
    total, con_error, usa_conector = 0, False, False
    for ruta, nivel in niveles(actions):
        for n, a in nivel.items():
            if not isinstance(a, dict):
                continue
            total += 1
            donde = f"{nombre}: acción «{n}»"
            for previa, estados in (a.get("runAfter") or {}).items():
                if previa not in nivel:
                    errores.append(f"{donde} depende de «{previa}», que no existe en su ámbito")
                if any(s in ("Failed", "TimedOut") for s in (estados or [])):
                    con_error = True
            if NOMBRE_DEFECTO.match(n):
                avisos.append(f"{donde} tiene nombre por defecto; ponle uno que diga qué hace")
            tipo = str(a.get("type", ""))
            ent = a.get("inputs") if isinstance(a.get("inputs"), dict) else {}
            if tipo in ("OpenApiConnection", "ApiConnection", "OpenApiConnectionWebhook"):
                usa_conector = True
                if "connection" in ent.get("host", {}) and "connectionReferenceLogicalName" not in json.dumps(ent["host"]):
                    avisos.append(f"{donde} usa una conexión sin referencia de conexión; en una solución, usa referencias")
            if tipo == "Http":
                uri = str(ent.get("uri", ""))
                if uri.lower().startswith("http://"):
                    errores.append(f"{donde} llama por http://; usa https")
                if uri and not uri.startswith("@") and "authentication" not in ent:
                    avisos.append(f"{donde} es una llamada HTTP sin autenticación")
            if tipo == "Until" and "limit" not in a:
                avisos.append(f"{donde} es un bucle «hasta» sin límite de iteraciones ni de tiempo")
            if tipo == "Foreach" and not (a.get("runtimeConfiguration") or {}).get("concurrency"):
                avisos.append(f"{donde} es un bucle sin concurrencia indicada; fíjala (1 si cambia variables)")
            if re.search(r"(?i)keyvault|get_secret|secret", n + json.dumps(a.get("inputs", ""))[:300]):
                if not (a.get("runtimeConfiguration") or {}).get("secureData"):
                    avisos.append(f"{donde} maneja un secreto sin entradas y salidas seguras (secureData)")
    if not con_error and total >= 3:
        errores.append(f"{nombre}: no tiene ninguna rama de error (acción con ejecución en Failed o TimedOut)")
    elif not con_error and usa_conector:
        avisos.append(f"{nombre}: usa conectores y no tiene rama de error")
    for t, tr in triggers.items():
        if isinstance(tr, dict):
            if str(tr.get("kind", "")).lower() == "http" and str(tr.get("type", "")).lower() == "request":
                avisos.append(f"{nombre}: el disparador «{t}» es una llamada HTTP; comprueba quién puede lanzarlo")
            rec = tr.get("recurrence") or {}
            if str(rec.get("frequency", "")).lower() in ("second", "minute") and int(rec.get("interval", 99) or 99) < 5:
                avisos.append(f"{nombre}: el disparador «{t}» se repite cada menos de 5 minutos")
    vistos: set[str] = set()
    for ruta, s in cadenas(d):
        if s.startswith("@") and not s.startswith("@@") and not expresion_equilibrada(s):
            errores.append(f"{nombre}: expresión con paréntesis o comillas sin cerrar en {ruta}: {s[:60]}")
        clave = ruta.rsplit("/", 1)[-1]
        if (CLAVE_SECRETA.search(clave) and s and not s.startswith("@") and "parameters(" not in s
                and clave.lower() not in ("authentication", "authenticationtype") and len(s) >= 6):
            errores.append(f"{nombre}: parece una credencial escrita en el flujo ({ruta})")
        if BEARER.search(s):
            errores.append(f"{nombre}: hay un token escrito en el flujo ({ruta})")
        if not s.startswith("@") and (CORREO.search(s) or URL_ENTORNO.search(s)) and "outlook.office.com/mail" not in s:
            m = (CORREO.search(s) or URL_ENTORNO.search(s)).group(0)
            if m not in vistos and "schema" not in ruta.lower() and "$schema" not in ruta:
                vistos.add(m)
                avisos.append(f"{nombre}: «{m[:50]}» está escrito en el flujo; usa una variable de entorno o un parámetro")
    if props and not str(props.get("description", "")).strip() and not str(d.get("description", "")).strip():
        avisos.append(f"{nombre}: el flujo no tiene descripción (qué hace y para qué sirve)")
    return total


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    ruta = Path(sys.argv[1])
    if not ruta.exists():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    errores: list[str] = []
    avisos: list[str] = []
    flujos = acciones = 0
    for nombre, texto in cargar(ruta):
        n = revisar(nombre, texto, errores, avisos)
        if n or '"triggers"' in texto:
            flujos += 1
            acciones += n
    if not flujos and not errores:
        errores.append(f"No he encontrado ningún flujo en {ruta}")
    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{flujos} flujos · {acciones} acciones · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
