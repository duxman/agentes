#!/usr/bin/env python3
"""Añade a la política de TU proyecto lo que falta de los roles nuevos, sin tocar nada más.

    py -3 tools\\aplicar_politica.py "C:\\ruta\\de\\tu\\proyecto"

El instalador nunca pisa .agentes/politica.json (son tus decisiones). Este script, que se ejecuta desde el paquete,
copia a tu política solo lo que el paquete trae y a ti te falta: el rol `poc` del modo PoC (sin que lo llame el Orquestador; si tenías `programador-ligero`, se renombra conservando lo tuyo), `tools/modo.py`, `tools/express.py` y `.github/prompts/**` como protegidos, los roles `disenador-interfaz`, `experto-bd`, `programador-frontend`, `programador-power-automate`, `comite-voz` y `comite-presidente`,
su permiso en `orquestador.llama`, sus alias, el perfil de órdenes `frontend`, las órdenes de `npm`, `npx` y similares que
siempre preguntan, `doc/interfaz/**` y `doc/datos/**` como zonas ajenas de los programadores, los canales nuevos (como
`consulta-datos`), las órdenes de Liquibase y Flyway que siempre preguntan (y `drop-all` y `flyway clean` prohibidos) y las
pruebas JavaScript del Probador.
Es repetible: lo que ya está, no se toca. Guarda antes una copia en .agentes/politica.json.antes. Solo biblioteca estándar.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

PAQUETE = Path(__file__).resolve().parents[1]
ROLES_NUEVOS = ("disenador-interfaz", "experto-bd", "programador-frontend", "programador-power-automate", "comite-voz", "comite-presidente")
PROGRAMADORES = ("programador-java", "programador-python", "programador-arduino", "programador-oracle", "programador-frontend", "programador-power-automate")
PALABRAS_NPM = ("npm", "npx", "yarn", "pnpm", "bun")
PALABRAS_VERSIONADO = ("liquibase", "flyway", "lb")


def cargar(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def fusionar(mia: dict, paquete: dict) -> list[str]:
    cambios: list[str] = []
    roles, rp = mia["roles"], paquete["roles"]
    # 2.6.0: el Programador ligero pasa a llamarse «poc» (se elige con /poc). Se conserva lo que tuvieras en tu rol.
    if "programador-ligero" in roles and "poc" not in roles and "poc" in rp:
        roles["poc"] = roles.pop("programador-ligero")
        cambios.append("rol programador-ligero → poc (se elige con /poc)")
        for k, v in list(mia.get("alias_agentes", {}).items()):
            if v == "programador-ligero":
                mia["alias_agentes"][k] = "poc"
        for k, v in paquete.get("alias_agentes", {}).items():
            if v == "poc" and k not in mia.setdefault("alias_agentes", {}):
                mia["alias_agentes"][k] = v
                cambios.append(f"alias «{k}»")
    prot = mia.setdefault("protegidos", [])
    for g in ("tools/modo.py", "tools/express.py", ".github/prompts/**"):
        if g in paquete.get("protegidos", []) and g not in prot:
            prot.append(g)
            cambios.append(f"protegido {g}")
    for r in ROLES_NUEVOS:
        if r not in roles and r in rp:
            roles[r] = rp[r]
            cambios.append(f"rol {r}")
    # roles que son sesión principal (modo PoC): se añaden con sus alias, pero el Orquestador no los llama
    for r, d in rp.items():
        if isinstance(d, dict) and d.get("sesion_principal") and r not in roles:
            roles[r] = d
            cambios.append(f"rol {r} (sesión principal, modo PoC)")
            for k, v in paquete.get("alias_agentes", {}).items():
                if v == r and k not in mia.setdefault("alias_agentes", {}):
                    mia["alias_agentes"][k] = v
                    cambios.append(f"alias «{k}»")
        elif isinstance(d, dict) and d.get("sesion_principal") and isinstance(roles[r].get("perfil"), list):
            # rol PoC ya instalado: se le suman los perfiles nuevos del paquete (p. ej. «oracle» o «arduino»)
            for perfil in d.get("perfil", []):
                if perfil not in roles[r]["perfil"]:
                    roles[r]["perfil"].append(perfil)
                    cambios.append(f"{r}: perfil de órdenes «{perfil}»")
    llama = roles.setdefault("orquestador", {}).setdefault("llama", [])
    for r in ROLES_NUEVOS:
        if r not in llama:
            llama.append(r)
            cambios.append(f"el orquestador puede llamar a {r}")
    alias = mia.setdefault("alias_agentes", {})
    for k, v in paquete.get("alias_agentes", {}).items():
        if v in ROLES_NUEVOS and k not in alias:
            alias[k] = v
            cambios.append(f"alias «{k}»")
    # canales y edición de tareas: donde el paquete da de alta a un rol nuevo, se lo damos a tu política
    for nombre, canal in paquete.get("canales", {}).items():
        if not isinstance(canal, dict):
            continue
        canales = mia.setdefault("canales", {})
        if nombre not in canales:
            # canal que el paquete trae y tu política no tiene (p. ej. consulta-datos): se copia entero
            canales[nombre] = canal
            cambios.append(f"canal {nombre}")
            continue
        suyo = canales[nombre]
        for lado, lista in canal.items():
            if isinstance(lista, list) and isinstance(suyo.get(lado), list):
                for r in ROLES_NUEVOS:
                    if r in lista and r not in suyo[lado]:
                        suyo[lado].append(r)
                        cambios.append(f"canal {nombre}/{lado}: {r}")
    for doc, reparto in paquete.get("edicion_por_campos", {}).items():
        if isinstance(reparto, dict) and isinstance(mia.get("edicion_por_campos", {}).get(doc), dict):
            for r in ROLES_NUEVOS:
                if r in reparto and r not in mia["edicion_por_campos"][doc]:
                    mia["edicion_por_campos"][doc][r] = reparto[r]
                    cambios.append(f"edición por campos de {doc}: {r}")
    perfiles = mia.setdefault("comandos", {}).setdefault("perfil", {})
    nuevos = [o for o in paquete["comandos"]["perfil"].get("frontend", []) if o not in perfiles.get("frontend", [])]
    if nuevos:
        perfiles.setdefault("frontend", []).extend(nuevos)
        cambios.append(f"perfil de órdenes frontend (+{len(nuevos)})")
    nuevas_h = [o for o in paquete["comandos"]["perfil"].get("herramientas", []) if "linea_base.py" in o and o not in perfiles.get("herramientas", [])]
    if nuevas_h:
        perfiles.setdefault("herramientas", []).extend(nuevas_h)
        cambios.append(f"perfil de órdenes herramientas: linea_base.py comprobar (+{len(nuevas_h)})")
    sp = mia["comandos"].setdefault("siempre_preguntar", [])
    faltan = [x for x in paquete["comandos"].get("siempre_preguntar", []) if x not in sp and any(p in x for p in PALABRAS_NPM)]
    if faltan:
        sp.extend(faltan)
        cambios.append(f"órdenes que siempre preguntan: npm, npx, yarn, pnpm (+{len(faltan)})")
    # versionado del esquema (2.8.0): Liquibase y Flyway preguntan siempre; drop-all y flyway clean, prohibidos
    for clave, donde in (("siempre_preguntar", mia["comandos"]), ("siempre_preguntar_todo", mia["comandos"]),
                         ("comandos_prohibidos", mia)):
        origen = paquete["comandos"].get(clave, []) if clave != "comandos_prohibidos" else paquete.get(clave, [])
        lista = donde.setdefault(clave, [])
        nuevas = [x for x in origen if x not in lista and any(p in x for p in PALABRAS_VERSIONADO)]
        if nuevas:
            lista.extend(nuevas)
            cambios.append(f"{clave}: Liquibase y Flyway (+{len(nuevas)})")
    for r in PROGRAMADORES:
        nb = roles.get(r, {}).get("no_escribe")
        for zona in ("doc/interfaz/**", "doc/datos/**"):
            if nb is not None and zona not in nb:
                nb.append(zona)
                cambios.append(f"{r}: {zona} es zona ajena")
    pf = roles.get("probador-funcional")
    if pf is not None and "probador-funcional" in rp:
        extra = [g for g in rp["probador-funcional"]["escribe"] if g not in pf.get("escribe", [])]
        if extra:
            pf.setdefault("escribe", []).extend(extra)
            cambios.append(f"probador-funcional: pruebas JavaScript (+{len(extra)})")
        if "frontend" not in pf.get("perfil", []):
            pf.setdefault("perfil", []).insert(0, "frontend")
            cambios.append("probador-funcional: perfil frontend")
    return cambios


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    ruta = Path(sys.argv[1]) / ".agentes" / "politica.json"
    origen = PAQUETE / "raiz" / ".agentes" / "politica.json"
    if not ruta.is_file() or not origen.is_file():
        print(f"No existe {ruta if not ruta.is_file() else origen}. Indica la carpeta de tu proyecto (donde está .agentes) "
              "y ejecuta el script desde el paquete.", file=sys.stderr)
        return 2
    try:
        mia, paquete = cargar(ruta), cargar(origen)
        mia["roles"]
        paquete["roles"]
    except (ValueError, KeyError) as e:
        print(f"Política no válida: {e}", file=sys.stderr)
        return 2
    cambios = fusionar(mia, paquete)
    if not cambios:
        print("La política ya tiene todo lo del paquete. Nada que hacer.")
        return 0
    shutil.copy2(ruta, ruta.with_name(ruta.name + ".antes"))
    ruta.write_text(json.dumps(mia, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Política actualizada (copia anterior en politica.json.antes):")
    for c in cambios:
        print("  + " + c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
