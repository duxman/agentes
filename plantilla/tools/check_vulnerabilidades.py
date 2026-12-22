#!/usr/bin/env python3
"""Consulta las vulnerabilidades conocidas de las dependencias del proyecto y dice cuáles corregir.

    python tools/check_vulnerabilidades.py [carpeta]          # por defecto, la actual
    python tools/check_vulnerabilidades.py --json             # la misma información, para otra herramienta
    python tools/check_vulnerabilidades.py --escribir         # además, actualiza doc/seguridad/vulnerabilidades.md
    python tools/check_vulnerabilidades.py --solo-inventario  # solo lista lo que encuentra, sin consultar la red

Lee las versiones EXACTAS de: requirements*.txt, uv.lock, poetry.lock, package-lock.json, pom.xml y
build.gradle(.kts). Lo que no trae versión escrita (rangos, versiones heredadas de un padre) se lista aparte como
«no comprobable»: no se da por limpio.

Fuentes (solo lectura, sin clave): OSV (api.osv.dev; agrega PyPI, npm, Maven, GitHub Advisories y más), el catálogo de
vulnerabilidades explotadas de CISA (KEV) y EPSS de FIRST (probabilidad de explotación). Criterio de prioridad (nuestro,
.claude/formatos/vulnerabilidades.md):
    AHORA              está en KEV (se explota en el mundo real)
    ANTES DE LIBERAR   gravedad alta o crítica, o EPSS >= 0.10
    PLANIFICAR         el resto
No sabe si tu código usa la parte afectada: eso lo decide quien revisa.

Códigos de salida: 0 consultado y nada que corregir ahora ni antes de liberar; 1 hay AHORA o ANTES DE LIBERAR;
3 NO se pudo consultar alguna fuente (no es «limpio»: se dice cuál y se repite o se consulta a mano).
Solo biblioteca estándar. Para probar sin internet: AGENTES_OSV_URL, AGENTES_KEV_URL y AGENTES_EPSS_URL.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

OSV = os.environ.get("AGENTES_OSV_URL", "https://api.osv.dev").rstrip("/")
KEV = os.environ.get("AGENTES_KEV_URL", "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json")
EPSS = os.environ.get("AGENTES_EPSS_URL", "https://api.first.org/data/v1/epss")
SALTAR = {".git", ".claude", ".agentes", "node_modules", "target", "build", "dist", "venv", ".venv", "__pycache__", "graphify-out", "referencias"}
LOTE = 100          # consultas por petición a OSV
MAX_DETALLES = 300  # avisos distintos de los que se pide el detalle
EPSS_ALTO = 0.10
GRAVES = {"HIGH", "CRITICAL"}


# ---- inventario -------------------------------------------------------------------------------------------------

def recorrer(raiz: Path):
    """Los archivos de la carpeta, sin entrar en dependencias ya descargadas ni en lo generado."""
    for ruta in sorted(raiz.rglob("*")):
        if ruta.is_file() and not (set(ruta.relative_to(raiz).parts[:-1]) & SALTAR):
            yield ruta


def leer(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8-sig", errors="replace")


def de_requirements(ruta: Path, dep, sin):
    for linea in leer(ruta).splitlines():
        linea = linea.split("#", 1)[0].strip()
        if not linea or linea.startswith(("-", "git+", "http")):
            continue
        m = re.fullmatch(r"([A-Za-z0-9_.\-]+)(\[[^\]]*\])?\s*==\s*([A-Za-z0-9_.\-+!]+)\s*(;.*)?", linea)
        if m:
            dep.append(("PyPI", m.group(1).lower().replace("_", "-"), m.group(3), ruta))
        else:
            sin.append((linea.split(";")[0].strip()[:60], ruta, "sin versión exacta (==)"))


def de_toml_lock(ruta: Path, dep, sin):
    try:
        import tomllib  # Python 3.11+
        datos = tomllib.loads(leer(ruta))
    except (ImportError, ValueError):
        sin.append((ruta.name, ruta, "no se pudo leer (hace falta Python 3.11 o superior)"))
        return
    for paquete in datos.get("package", []):
        if paquete.get("name") and paquete.get("version") and paquete.get("source", {}).get("virtual") is None:
            dep.append(("PyPI", str(paquete["name"]).lower().replace("_", "-"), str(paquete["version"]), ruta))


def de_package_lock(ruta: Path, dep, sin):
    try:
        datos = json.loads(leer(ruta))
    except ValueError:
        sin.append((ruta.name, ruta, "JSON no válido"))
        return
    paquetes = datos.get("packages")
    if isinstance(paquetes, dict):
        for clave, info in paquetes.items():
            if clave and isinstance(info, dict) and info.get("version") and not info.get("link"):
                dep.append(("npm", clave.rsplit("node_modules/", 1)[-1], info["version"], ruta))
    else:  # package-lock de la versión 1
        def baja(arbol):
            for nombre, info in (arbol or {}).items():
                if isinstance(info, dict) and info.get("version"):
                    dep.append(("npm", nombre, info["version"], ruta))
                    baja(info.get("dependencies"))
        baja(datos.get("dependencies"))


def de_pom(ruta: Path, dep, sin):
    texto = re.sub(r"<!--.*?-->", "", leer(ruta), flags=re.S)
    props = dict(re.findall(r"<([\w.\-]+)>([^<]+)</\1>", (re.search(r"<properties>(.*?)</properties>", texto, re.S) or [None, ""])[1]))
    for bloque in re.findall(r"<dependency>(.*?)</dependency>", texto, re.S):
        g, a, v = (re.search(rf"<{t}>\s*([^<]+?)\s*</{t}>", bloque) for t in ("groupId", "artifactId", "version"))
        if not (g and a):
            continue
        version = v.group(1) if v else ""
        m = re.fullmatch(r"\$\{([^}]+)\}", version)
        if m:
            version = props.get(m.group(1), "")
        if version and not re.search(r"[\[\](),$]", version):
            dep.append(("Maven", f"{g.group(1)}:{a.group(1)}", version, ruta))
        else:
            sin.append((f"{g.group(1)}:{a.group(1)}", ruta, "versión heredada o con rango: consulta el árbol (mvn dependency:tree)"))


def de_gradle(ruta: Path, dep, sin):
    for g, a, v in re.findall(r"""['"]([\w.\-]+):([\w.\-]+):([\w.\-+]+)['"]""", leer(ruta)):
        if "$" not in v and "+" not in v:
            dep.append(("Maven", f"{g}:{a}", v, ruta))


def inventario(raiz: Path):
    dep, sin = [], []
    for ruta in recorrer(raiz):
        n = ruta.name
        if re.fullmatch(r"requirements[\w.\-]*\.txt", n):
            de_requirements(ruta, dep, sin)
        elif n in {"uv.lock", "poetry.lock"}:
            de_toml_lock(ruta, dep, sin)
        elif n == "package-lock.json":
            de_package_lock(ruta, dep, sin)
        elif n == "pom.xml":
            de_pom(ruta, dep, sin)
        elif n in {"build.gradle", "build.gradle.kts"}:
            de_gradle(ruta, dep, sin)
        elif n in {"pyproject.toml", "package.json"} and not any((ruta.parent / lock).is_file() for lock in
                                                                   ("uv.lock", "poetry.lock", "package-lock.json", "requirements.txt")):
            sin.append((n, ruta, "sin archivo de bloqueo con versiones exactas: no se puede comprobar lo que de verdad se instala"))
    unicas = {}
    for eco, nombre, version, ruta in dep:
        unicas.setdefault((eco, nombre, version), ruta)
    return unicas, sin


# ---- consultas --------------------------------------------------------------------------------------------------

class Fallo(Exception):
    pass


def http(url: str, cuerpo=None):
    peticion = urllib.request.Request(url, data=None if cuerpo is None else json.dumps(cuerpo).encode(),
                                      headers={"User-Agent": "agentes-check-vulnerabilidades", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=25) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise Fallo(f"{url.split('?')[0]}: {error}") from error


def consultar_osv(deps):
    """{(eco, nombre, versión): [ids de OSV]}."""
    claves = list(deps)
    resultado = {}
    for i in range(0, len(claves), LOTE):
        lote = claves[i:i + LOTE]
        respuesta = http(f"{OSV}/v1/querybatch", {"queries": [{"package": {"ecosystem": e, "name": n}, "version": v} for e, n, v in lote]})
        for clave, r in zip(lote, respuesta.get("results", [])):
            resultado[clave] = [x["id"] for x in r.get("vulns", [])]
    return resultado


def detalle_osv(ident: str) -> dict:
    datos = http(f"{OSV}/v1/vulns/{ident}")
    gravedad = str((datos.get("database_specific") or {}).get("severity", "")).upper()
    arreglos = sorted({e["fixed"] for a in datos.get("affected", []) for r in a.get("ranges", []) for e in r.get("events", []) if "fixed" in e})
    alias = [a for a in datos.get("aliases", []) if a.startswith("CVE-")] + ([ident] if ident.startswith("CVE-") else [])
    return {"id": ident, "cves": sorted(set(alias)), "gravedad": gravedad or "SIN DATO", "arreglo": arreglos,
            "resumen": (datos.get("summary") or "").strip()[:120]}


def consultar_kev():
    return {v["cveID"]: v for v in http(KEV).get("vulnerabilities", [])}


def consultar_epss(cves):
    puntuacion = {}
    cves = sorted(cves)
    for i in range(0, len(cves), 50):
        for fila in http(f"{EPSS}?cve=" + ",".join(cves[i:i + 50])).get("data", []):
            try:
                puntuacion[fila["cve"]] = float(fila["epss"])
            except (KeyError, ValueError):
                pass
    return puntuacion


# ---- tabla del panel --------------------------------------------------------------------------------------------

TABLA = Path("doc") / "seguridad" / "vulnerabilidades.md"
COLUMNAS = ["ID", "Gravedad", "Descripción", "Estado", "Prioridad", "Paquete", "Nota"]  # el panel lee las 4 primeras
DESAPARECIDO = "ya no sale en el inventario: comprobar"


def celda(valor) -> str:
    return " ".join(str(valor).replace("|", "/").split())


def leer_tabla(ruta: Path) -> list[list[str]]:
    if not ruta.is_file():
        return []
    filas = []
    for linea in leer(ruta).splitlines():
        if not linea.strip().startswith("|"):
            continue
        c = [x.strip() for x in linea.strip().strip("|").split("|")]
        if len(c) >= 4 and c[0] != "ID" and not re.fullmatch(r":?-{2,}:?", c[0]):
            filas.append((c + [""] * len(COLUMNAS))[:len(COLUMNAS)])
    return filas


def escribir_tabla(raiz: Path, hallazgos: list[dict], deps: dict, completo: bool) -> str:
    """Funde lo encontrado con lo anotado. Respeta las filas a mano y las descartadas; solo da por corregido lo que
    se consultó entero y cuyo paquete sigue en el inventario sin ese aviso."""
    ruta = raiz / TABLA
    anteriores = leer_tabla(ruta)
    if not ruta.is_file() and not hallazgos and not (completo and deps):
        return "sin tabla: no hay nada consultado que anotar (una tabla vacía parecería «sin vulnerabilidades»)"
    nuevas = {}
    for h in hallazgos:
        nombre, version = h["paquete"].rsplit(" ", 1)
        ident = h["cves"][0] if h["cves"] else h["id"]
        arreglo = ("corrige en " + ", ".join(h["arreglo"][:3])) if h["arreglo"] else "sin corrección publicada"
        texto = f"{nombre} {version}: {h['resumen'] or h['id']} ({arreglo})"
        nuevas[(ident, nombre)] = [celda(x) for x in (ident, h["gravedad"], texto, "abierta", h["prioridad"], nombre, "")]
    presentes = {n for _, n, _ in deps}
    filas = []
    for fila in anteriores:
        clave = (fila[0], fila[5])
        estado = fila[3].lower()
        if clave in nuevas:
            nueva = nuevas.pop(clave)
            if "descartad" in estado:
                nueva[3] = fila[3]
            nueva[6] = "" if fila[6] == DESAPARECIDO else fila[6]
            filas.append(nueva)
            continue
        if completo and fila[5] and estado == "abierta":
            if fila[5] in presentes:
                fila[3] = "corregida"
            else:
                fila[6] = fila[6] or DESAPARECIDO
        filas.append(fila)
    filas.extend(nuevas[c] for c in sorted(nuevas))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    aviso = [] if completo else ["", "**Consulta incompleta:** falta alguna fuente; la tabla puede no estar al día."]
    lineas = ["# Vulnerabilidades", "",
              f"Última actualización: {datetime.now():%Y-%m-%d %H:%M} · fuentes de la herramienta: OSV, CISA KEV y EPSS.", "",
              "La actualiza `python tools/check_vulnerabilidades.py --escribir`. Estados: abierta, corregida, descartada "
              "(con el motivo en Nota). Lo que se añada a mano (framework, base de datos) va con la columna Paquete vacía.",
              *aviso, "",
              "| " + " | ".join(COLUMNAS) + " |", "|" + "---|" * len(COLUMNAS),
              *("| " + " | ".join(f) + " |" for f in filas), ""]
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    abiertas = sum(f[3].lower() == "abierta" for f in filas)
    return f"{TABLA.as_posix()}: {len(filas)} filas, {abiertas} abiertas"


# ---- criterio ---------------------------------------------------------------------------------------------------

def clasificar(hallazgo: dict, kev: dict, epss: dict) -> str:
    cves = hallazgo["cves"]
    if any(c in kev for c in cves):
        return "AHORA"
    if hallazgo["gravedad"] in GRAVES or any(epss.get(c, 0) >= EPSS_ALTO for c in cves):
        return "ANTES DE LIBERAR"
    return "PLANIFICAR"


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    raiz = Path(args[0]) if args else Path(".")
    deps, sin = inventario(raiz)
    como_json = "--json" in sys.argv
    if "--solo-inventario" in sys.argv:
        for (e, n, v), ruta in sorted(deps.items()):
            print(f"{e}\t{n}\t{v}\t{ruta.as_posix()}")
        for n, ruta, motivo in sin:
            print(f"NO COMPROBABLE\t{n}\t{ruta.as_posix()}\t{motivo}")
        return 0

    no_consultado = []
    ids = {}
    detalles, kev, epss = {}, {}, {}
    try:
        ids = consultar_osv(deps)
    except Fallo as error:
        no_consultado.append(f"OSV: {error}")
    unicos = sorted({i for lista in ids.values() for i in lista})
    if len(unicos) > MAX_DETALLES:
        no_consultado.append(f"OSV: {len(unicos)} avisos; solo se detallan {MAX_DETALLES}")
        unicos = unicos[:MAX_DETALLES]
    for ident in unicos:
        try:
            detalles[ident] = detalle_osv(ident)
        except Fallo as error:
            no_consultado.append(f"OSV {ident}: {error}")
            break
    cves = {c for d in detalles.values() for c in d["cves"]}
    if cves:
        try:
            kev = consultar_kev()
        except Fallo as error:
            no_consultado.append(f"CISA KEV: {error}")
        try:
            epss = consultar_epss(cves)
        except Fallo as error:
            no_consultado.append(f"EPSS: {error}")

    filas = []
    for (e, n, v), lista in sorted(ids.items()):
        for ident in lista:
            if ident in detalles:
                d = detalles[ident]
                filas.append({"paquete": f"{n} {v}", "ecosistema": e, **d, "prioridad": clasificar(d, kev, epss),
                              "en_kev": [c for c in d["cves"] if c in kev], "epss": max([epss.get(c, 0) for c in d["cves"]] or [0])})
    orden = {"AHORA": 0, "ANTES DE LIBERAR": 1, "PLANIFICAR": 2}
    filas.sort(key=lambda f: (orden[f["prioridad"]], f["paquete"], f["id"]))
    urgentes = [f for f in filas if f["prioridad"] != "PLANIFICAR"]

    if "--escribir" in sys.argv:
        print(escribir_tabla(raiz, filas, deps, not no_consultado), file=sys.stderr if como_json else sys.stdout)

    if como_json:
        print(json.dumps({"consultado": datetime.now().isoformat(timespec="minutes"), "fuentes": ["OSV", "CISA KEV", "EPSS"],
                          "dependencias": len(deps), "hallazgos": filas, "no_comprobables": [[n, r.as_posix(), m] for n, r, m in sin],
                          "no_consultado": no_consultado}, ensure_ascii=False, indent=2))
    else:
        print(f"{len(deps)} dependencias con versión exacta · {len(filas)} aviso(s) · {len(urgentes)} para corregir ahora o antes de liberar")
        for f in filas:
            arreglo = ("corrige en " + ", ".join(f["arreglo"][:3])) if f["arreglo"] else "sin corrección publicada: mitigar o sustituir"
            extra = " · EN KEV (se explota)" if f["en_kev"] else (f" · EPSS {f['epss']:.2f}" if f["epss"] else "")
            print(f"{f['prioridad']:<17} {f['paquete']}: {f['id']} ({', '.join(f['cves']) or 'sin CVE'}) {f['gravedad']}{extra} · {arreglo}"
                  + (f" · {f['resumen']}" if f["resumen"] else ""))
        for n, ruta, motivo in sin:
            print(f"NO COMPROBABLE    {n} ({ruta.as_posix()}): {motivo}")
        for motivo in no_consultado:
            print(f"NO CONSULTADO     {motivo}")
        if not deps and not sin:
            print("No se encontró ningún archivo de dependencias con versiones.")
    if no_consultado:
        return 3
    return 1 if urgentes else 0


if __name__ == "__main__":
    sys.exit(main())
