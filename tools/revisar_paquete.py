#!/usr/bin/env python3
"""Revisión automática del paquete del equipo de agentes. Pensada para una revisión externa.

Ejecútalo en la raíz del paquete descomprimido:

    python tools/revisar_paquete.py

No modifica el paquete: todo lo que genera va a carpetas temporales. Sale con 0 si todas las
comprobaciones pasan y con 1 si alguna falla. Requiere Python 3.10 o superior; PyYAML es opcional
(si falta, la comprobación de cabeceras YAML se omite y se avisa).
"""
from __future__ import annotations

import glob
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

RAIZ = Path(__file__).resolve().parents[1]
PY = sys.executable
resultados: list[tuple[str, str, str]] = []


def anotar(nombre: str, ok: bool | None, detalle: str = "") -> None:
    resultados.append((nombre, "PASA" if ok else ("OMITIDA" if ok is None else "FALLA"), detalle))


def correr(args, cwd=RAIZ, env=None, timeout=300) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})})   # los hijos escriben en UTF-8 y se leen en UTF-8, también en Windows


def cabecera(ruta: str) -> str:
    s = open(ruta, encoding="utf-8").read()
    return s[3:s.index("\n---", 3)] if s.startswith("---") else ""


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="revision-agentes-"))

    # 1. Sintaxis de las herramientas
    errores = []
    for f in sorted(glob.glob(str(RAIZ / "tools" / "*.py"))):
        try:
            py_compile.compile(f, cfile=str(tmp / "c.pyc"), doraise=True)
        except py_compile.PyCompileError as e:
            errores.append(f"{Path(f).name}: {e.msg}")
    anotar("Sintaxis de tools/*.py", not errores, "; ".join(errores))

    # 2. JSON de configuración
    errores = []
    for f in ["raiz/.agentes/politica.json", "raiz/.agentes/autorizados.json", "raiz/.vscode/settings.json",
              "copilot/hooks/guardia.json", "claude-code/.claude/settings.json"]:
        try:
            json.loads((RAIZ / f).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            errores.append(f"{f}: {e}")
    anotar("JSON de configuración válidos", not errores, "; ".join(errores))

    # 3. Cabeceras YAML de agentes e instrucciones
    archivos = glob.glob(str(RAIZ / "copilot/agents/*.md")) + glob.glob(str(RAIZ / "copilot/instructions/*.md")) + \
        glob.glob(str(RAIZ / "claude-code/.claude/agents/*.md"))
    try:
        import yaml  # type: ignore
        errores = []
        for f in archivos:
            try:
                d = yaml.safe_load(cabecera(f)) or {}
                if "/agents/" in f and not (d.get("name") and d.get("description")):
                    errores.append(f"{Path(f).name}: falta name o description")
            except Exception as e:  # noqa: BLE001
                errores.append(f"{Path(f).name}: {e}")
        anotar(f"Cabeceras YAML ({len(archivos)} archivos)", not errores, "; ".join(errores))
    except ImportError:
        anotar("Cabeceras YAML", None, "PyYAML no instalado: pip install pyyaml para incluir esta comprobación")

    # 4. Referencias internas a instrucciones y agentes
    existentes = {Path(f).name for f in glob.glob(str(RAIZ / "copilot/instructions/*.md"))} | \
                 {Path(f).name for f in glob.glob(str(RAIZ / "copilot/agents/*.md"))}
    rotas = set()
    for f in archivos + [str(RAIZ / "claude-code/CLAUDE.md")]:
        for ref in re.findall(r"([a-z0-9\-]+\.(?:instructions|agent)\.md)", open(f, encoding="utf-8").read()):
            if ref not in existentes:
                rotas.add(f"{Path(f).name} → {ref}")
    anotar("Referencias a instrucciones y agentes", not rotas, "; ".join(sorted(rotas)))

    # 5. Coherencia agentes ↔ política ↔ Claude Code
    politica = json.loads((RAIZ / "raiz/.agentes/politica.json").read_text(encoding="utf-8"))
    roles = set(politica["roles"]) - {"comun"}
    errores = []
    for f in glob.glob(str(RAIZ / "copilot/agents/*.agent.md")):
        m = re.search(r"guardia\.py ([a-z\-]+)", cabecera(f))
        if not m or m.group(1) not in roles:
            errores.append(f"{Path(f).name}: hook sin rol válido")
    # Los modos de la sesión principal (orquestador y los de «sesion_principal») no son subagentes: se eligen con
    # /<rol> (comando de Claude Code y prompt de Copilot). El resto de roles sí tiene subagente.
    principales = {r for r, d in politica["roles"].items() if isinstance(d, dict) and d.get("sesion_principal")}
    modos = principales | {"orquestador"}
    for f in glob.glob(str(RAIZ / "copilot/agents/*.agent.md")):
        m = re.search(r"guardia\.py ([a-z\-]+)", cabecera(f))
        if m and m.group(1) in roles - modos and not (RAIZ / f"claude-code/.claude/agents/{m.group(1)}.md").is_file():
            errores.append(f"{m.group(1)}: sin subagente de Claude Code")
    for rol in roles - modos:
        if not (RAIZ / f"claude-code/.claude/agents/{rol}.md").is_file():
            errores.append(f"rol {rol} sin subagente de Claude Code")
    for rol in modos:
        if (RAIZ / f"claude-code/.claude/agents/{rol}.md").is_file():
            errores.append(f"{rol} es un modo de la sesión, no un subagente: sobra claude-code/.claude/agents/{rol}.md")
        if not (RAIZ / f"claude-code/.claude/commands/{rol}.md").is_file():
            errores.append(f"modo {rol} sin comando /{rol} de Claude Code")
        if not (RAIZ / f"copilot/prompts/{rol}.prompt.md").is_file():
            errores.append(f"modo {rol} sin prompt /{rol} de Copilot")
    faltan = roles - {"orquestador"} - principales - set(politica["roles"]["orquestador"]["llama"])
    if faltan:
        errores.append("el Orquestador no puede llamar a: " + ", ".join(sorted(faltan)))
    anotar(f"Coherencia de {len(roles)} roles (VS Code, Claude Code, política)", not errores, "; ".join(errores))

    # 6. Skills de chat al día con sus fuentes
    r = correr([PY, "tools/sync_claude_skill.py", "--check"])
    anotar("Skills de chat generadas al día", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:])

    # 7. Pruebas del guardián
    r = correr([PY, "tools/test_guardia.py"])
    ultima = (r.stderr.strip().splitlines() or ["?"])[-1]
    anotar("Pruebas del guardián (test_guardia.py)", r.returncode == 0,
           re.search(r"Ran \d+ tests", r.stderr).group(0) + " · " + ultima if "Ran" in r.stderr else r.stderr[-300:])

    # 8. Validadores sobre los ejemplos
    r = correr([PY, "tools/check_tareas.py", "ejemplos/2026-11-12-boton-modos.md", "--siguiente"])
    anotar("check_tareas.py sobre el ejemplo", r.returncode == 0 and "SIGUIENTE   T-03" in r.stdout, r.stdout.strip().splitlines()[0])
    r = correr([PY, "tools/check_plan_pruebas.py", "ejemplos/pruebas-check-tareas/plan.md"])
    anotar("check_plan_pruebas.py: el plan de ejemplo es adversario", r.returncode == 0, r.stdout.strip().splitlines()[-1])
    r = correr([PY, "tools/check_analisis.py", "ejemplos/analisis-boton-modos.md"])
    anotar("check_analisis.py sobre el ejemplo", r.returncode == 0, r.stdout.strip().splitlines()[-1])
    # 8 ter. check_analisis por tamaño: M sin UAT falla, M completo pasa, XS mínimo pasa
    base = (RAIZ / "ejemplos/analisis-boton-modos.md").read_text(encoding="utf-8")
    am = tmp / "analisis_m.md"
    am.write_text(base.replace("**Tamaño:** S", "**Tamaño:** M"), encoding="utf-8")
    r = correr([PY, "tools/check_analisis.py", str(am)])
    anotar("check_analisis.py: tamaño M sin UAT ni AS-IS falla", r.returncode == 1 and "sin UAT" in r.stdout, r.stdout.strip().splitlines()[-1])
    extra = ("\n## AS-IS y TO-BE\n\nHoy: sin botón. Después: un pulsador.\n\n## UAT\n\n"
             "| ID | RF | Dado | Cuando | Entonces | Resultado en fallo |\n|---|---|---|---|---|---|\n"
             + "".join(f"| UAT-{i} | RF-{i} | a | b | c | d |\n" for i in (1, 2, 3))
             + "\n## Riesgos y dependencias\n\n| ID | Riesgo o dependencia | Probabilidad (A/M/B) | Impacto (A/M/B) | Mitigación |\n|---|---|---|---|---|\n| RI-1 | x | B | B | y |\n")
    am.write_text(am.read_text(encoding="utf-8") + extra, encoding="utf-8")
    r = correr([PY, "tools/check_analisis.py", str(am)])
    anotar("check_analisis.py: tamaño M completo pasa", r.returncode == 0, r.stdout.strip().splitlines()[-1])
    ax = tmp / "analisis_xs.md"
    ax.write_text("# Análisis: x\n\n- **Tamaño:** XS\n- **Nivel de seguridad:** no aplica (firmware)\n- **Estado:** borrador\n\n## Objetivo\n\nHacer x.\n\n"
                  "## Requisitos funcionales\n\n| ID | Requisito | Criterio de aceptación | Prioridad | Origen |\n|---|---|---|---|---|\n"
                  "| RF-1 | El sistema hace x. | Dado a, cuando b, entonces c. | imprescindible | usuario |\n\n## Fuera de alcance\n\nY.\n",
                  encoding="utf-8")
    r = correr([PY, "tools/check_analisis.py", str(ax)])
    anotar("check_analisis.py: tamaño XS mínimo pasa", r.returncode == 0, r.stdout.strip().splitlines()[-1])
    # 8 quater. check_estilo: detecta lo que no es Cencora, acepta lo correcto y no deja tocar el tema
    es = tmp / "estilo"
    es.mkdir()
    (es / "mal.html").write_text('<!doctype html><html lang="es"><head><meta name="viewport" content="width=device-width"></head>'
                                 '<body style="color:#333;font-family:Inter">x</body></html>', encoding="utf-8")
    (es / "bien.html").write_text('<!doctype html><html lang="es"><head><meta name="viewport" content="width=device-width">'
                                  '<link rel="stylesheet" href="bootstrap.min.css"><link rel="stylesheet" href="cencora-bootstrap.css"></head>'
                                  '<body><button class="btn btn-primary">a</button></body></html>', encoding="utf-8")
    r1 = correr([PY, "tools/check_estilo.py", str(es / "mal.html")])
    r2 = correr([PY, "tools/check_estilo.py", str(es / "bien.html"), "estilo"])
    r3 = correr([PY, "tools/check_estilo.py", "--instalar", str(es / "st"), "--bootstrap"])
    (es / "st" / "cencora-bootstrap.css").write_text("/* tocado */", encoding="utf-8")
    r4 = correr([PY, "tools/check_estilo.py", str(es / "st")])
    anotar("check_estilo.py: rechaza color y fuente ajenos, acepta Cencora con Bootstrap, instala y detecta el tema tocado",
           (r1.returncode, r2.returncode, r3.returncode, r4.returncode) == (1, 0, 0, 1), f"códigos {r1.returncode}, {r2.returncode}, {r3.returncode}, {r4.returncode}")
    # 8 quinquies. APEX 26.1: capa Cencora para Universal Theme y validación de APEXlang sin bash
    ap_dir = tmp / "apexapp"
    (ap_dir / "shared-components" / "static-files" / "css").mkdir(parents=True)
    # newline="\n": en Windows write_text pondría CRLF, y apex_validar.py rechaza los .apx con CRLF (SQLcl no los acepta)
    (ap_dir / "application.apx").write_text("app demo (\n    name: Demo\n)\n", encoding="utf-8", newline="\n")
    a1 = correr([PY, "tools/check_estilo.py", str(ap_dir)])
    (ap_dir / "application.apx").write_text("app demo (\n    name: Demo\n    css {\n        fileUrls: #APP_FILES#css/cencora-apex.css\n    }\n)\n", encoding="utf-8", newline="\n")
    a2 = correr([PY, "tools/check_estilo.py", "--instalar", str(ap_dir / "shared-components" / "static-files" / "css"), "--apex"])
    a3 = correr([PY, "tools/check_estilo.py", str(ap_dir)])
    falso = tmp / ("sql.cmd" if os.name == "nt" else "sql")
    if os.name == "nt":
        falso.write_text("@echo off\r\nmore > nul\r\nif \"%FALLAR%\"==\"1\" (echo Error: page 3) else (echo Validation successful)\r\n", encoding="utf-8")
    else:
        falso.write_text('#!/bin/sh\ncat > /dev/null\nif [ "$FALLAR" = "1" ]; then echo "Error: page 3"; else echo "Validation successful"; fi\n', encoding="utf-8")
        falso.chmod(0o755)
    env_ok = dict(os.environ, SQLCL_BIN=str(falso), FALLAR="0")
    env_mal = dict(os.environ, SQLCL_BIN=str(falso), FALLAR="1")
    v1 = correr([PY, "tools/apex_validar.py", str(ap_dir)], env=env_ok)
    v2 = correr([PY, "tools/apex_validar.py", str(ap_dir)], env=env_mal)
    v3 = correr([PY, "tools/apex_validar.py", str(tmp / "no-existe")], env=env_ok)
    (ap_dir / "pages").mkdir(exist_ok=True)
    (ap_dir / "pages" / "p00001-crlf.apx").write_bytes(b"page 1 (\r\n)\r\n")
    v4 = correr([PY, "tools/apex_validar.py", str(ap_dir)], env=env_ok)            # CRLF: falla y lo dice
    v5 = correr([PY, "tools/apex_validar.py", str(ap_dir), "--lf"], env=env_ok)    # --lf lo arregla y valida
    e1 = correr([PY, str(RAIZ / "tools" / "apex_empaquetar.py"), "apexapp"], cwd=tmp)   # sin supporting-objects: no empaqueta
    skills = RAIZ / "skills" / "oracle-apex" / "apex"
    sk_ok = all((skills / s / "SKILL.md").is_file() for s in ("apexlang-router", "apexlang-compile", "apexlang-deploy",
                                                               "apexlang-26-1-inventory", "apexlang-26-1-example-applications"))
    sk_ok = sk_ok and (skills / "SKILL.md").is_file() and (skills / "LICENSE.txt").is_file()
    codigos = (a1.returncode, a2.returncode, a3.returncode, v1.returncode, v2.returncode, v3.returncode, v4.returncode,
               v5.returncode, e1.returncode)
    anotar("APEX 26.1: check_estilo exige cencora-apex.css en application.apx y lo instala con --apex; apex_validar.py da por buena "
           "solo la salida «Validation successful», rechaza CRLF salvo con --lf; apex_empaquetar.py exige lo que pide el importador; skills oficiales de Oracle (26.1, router, compile, deploy y licencia) presentes",
           codigos == (1, 0, 0, 0, 1, 2, 1, 0, 1) and sk_ok, f"códigos {codigos} · skills {'sí' if sk_ok else 'faltan'}")
    r = correr([PY, "tools/check_analisis.py", "ejemplos/analisis-empresarial-seguridad.md"])
    anotar("check_analisis.py: análisis empresarial con las 13 áreas de seguridad", r.returncode == 0 and "13 de seguridad" in r.stdout,
           r.stdout.strip().splitlines()[-1])

    # 8 ter. Seguridad: el nivel se pregunta siempre y se puede llegar a L3
    base_a = (RAIZ / "ejemplos/analisis-empresarial-seguridad.md").read_text(encoding="utf-8")
    ts = tmp / "seg"
    ts.mkdir()

    def variante(nombre: str, texto: str) -> int:
        (ts / nombre).write_text(texto, encoding="utf-8")
        return correr([PY, "tools/check_analisis.py", str(ts / nombre)]).returncode

    l3 = base_a.replace("**Nivel de seguridad:** L2", "**Nivel de seguridad:** L3").replace("| SEG-1 | Nivel | L2 |", "| SEG-1 | Nivel | L3 |")
    anotar("check_analisis.py acepta el nivel L3", variante("l3.md", l3) == 0)
    anotar("check_analisis.py rechaza un análisis sin nivel de seguridad",
           variante("sin-nivel.md", base_a.replace("- **Nivel de seguridad:** L2\n", "")) == 1)
    anotar("check_analisis.py rechaza una fila de nivel que no coincide con la cabecera",
           variante("nivel-dispar.md", base_a.replace("| SEG-1 | Nivel | L2 |", "| SEG-1 | Nivel | L1 |")) == 1)
    anotar("check_analisis.py rechaza un origen «defecto»",
           variante("defecto.md", base_a.replace("| SEG-3 | Autenticación | Acceso corporativo OIDC, sin contraseñas locales | Dado un usuario sin sesión, cuando pide cualquier ruta, entonces se le redirige al acceso corporativo. | usuario |",
                                                 "| SEG-3 | Autenticación | Acceso corporativo OIDC, sin contraseñas locales | Dado un usuario sin sesión, cuando pide cualquier ruta, entonces se le redirige al acceso corporativo. | defecto |")) == 1)
    anotar("check_analisis.py rechaza un área de seguridad que falta",
           variante("sin-area.md", "\n".join(l for l in base_a.splitlines() if not l.startswith("| SEG-9 |"))) == 1)
    sin13 = "\n".join(l for l in base_a.splitlines() if not l.startswith("| SEG-13 |"))
    anotar("check_analisis.py: «Aislamiento de datos» se exige solo con «Acceso de empresa: sí» (bajo petición)",
           variante("sin-aislamiento.md", sin13) == 1 and variante("sin-empresa.md", sin13.replace("- **Acceso de empresa:** sí\n", "")) == 0)
    anotar("check_analisis.py rechaza «no aplica» fuera de firmware",
           variante("no-aplica.md", base_a.replace("**Nivel de seguridad:** L2", "**Nivel de seguridad:** no aplica")) == 1)

    # 8 quater. Código: falta el login, contraseña escrita y secreto en el log
    java = tmp / "java-malo"
    (java / "src/main/java").mkdir(parents=True)
    (java / "src/main/java/Home.java").write_text(
        '@RestController class Home { void a() { log.info("clave " + password); String password = "Abc12345!"; System.out.println("x"); } }\n', encoding="utf-8")
    r = correr([PY, "tools/check_seguridad_codigo.py", str(java)])
    anotar("check_seguridad_codigo.py detecta controlador sin seguridad, secreto en el log y credencial escrita",
           r.returncode == 1 and r.stdout.count("ERROR") >= 3, r.stdout.strip().splitlines()[-1])
    (java / "pom.xml").write_text("<artifactId>spring-boot-starter-security</artifactId>", encoding="utf-8")
    (java / "src/main/java/Home.java").write_text('@RestController class Home { void a() { log.info("acceso correcto"); } }\n', encoding="utf-8")
    r = correr([PY, "tools/check_seguridad_codigo.py", str(java)])
    anotar("check_seguridad_codigo.py acepta un código con Spring Security y sin secretos", r.returncode == 0, r.stdout.strip().splitlines()[-1])

    # Inyecciones, órdenes, deserialización, CORS y SQL de Oracle: cada uno tiene que saltar
    ataques = tmp / "codigo-ataques"
    (ataques / "src").mkdir(parents=True)
    (ataques / "src/Dao.java").write_text(
        'class Dao { void a(String n) { st.executeQuery("SELECT * FROM t WHERE n = \'" + n + "\'"); '
        'Runtime.getRuntime().exec("ls " + n); } }\n@CrossOrigin(origins = "*")\nclass C {}\n', encoding="utf-8")
    (ataques / "src/app.py").write_text(
        'import os, pickle, yaml\ncur.execute(f"SELECT * FROM t WHERE n = {n}")\nos.system("ls " + n)\n'
        'pickle.loads(d)\nyaml.load(d)\nverify = requests.get(u, verify=False)\n', encoding="utf-8")
    (ataques / "src/p.pkb").write_text("BEGIN EXECUTE IMMEDIATE 'SELECT * FROM t WHERE n = ' || p_n; END;\n", encoding="utf-8")
    r = correr([PY, "tools/check_seguridad_codigo.py", str(ataques)])
    salida = r.stdout
    esperados = ["SQL concatenada", "orden del sistema", "CORS abierto", "f-string", "os.system", "deserialización insegura", "verify=False", "EXECUTE IMMEDIATE"]
    faltan = [e for e in esperados if e not in salida]
    anotar("check_seguridad_codigo.py detecta inyección SQL y de órdenes, deserialización, CORS abierto y SQL dinámico de Oracle",
           r.returncode == 1 and not faltan, "faltan: " + ", ".join(faltan) if faltan else salida.strip().splitlines()[-1])
    limpio = tmp / "codigo-limpio"
    (limpio / "src").mkdir(parents=True)
    (limpio / "src/ok.py").write_text(
        'import yaml, subprocess\ncur.execute("SELECT * FROM t WHERE n = %s", (n,))\nyaml.safe_load(d)\n'
        'subprocess.run(["ls", n], check=True, timeout=5)\nlogging.info("acceso correcto")\n', encoding="utf-8")
    r = correr([PY, "tools/check_seguridad_codigo.py", str(limpio)])
    anotar("check_seguridad_codigo.py no da falsos positivos con consultas parametrizadas, safe_load y subprocess con lista",
           r.returncode == 0 and "ERROR" not in r.stdout, r.stdout.strip().splitlines()[-1])
    # Acceso en la empresa: token sin firma, VPD saltado, ámbito desde la petición y cabecera de identidad
    amb = tmp / "codigo-ambito"
    (amb / "src").mkdir(parents=True)
    (amb / "src/C.java").write_text('class C { P a(@PathVariable Long clienteId, @RequestHeader("X-Cliente") String c) { '
                                    'Jwts.parser().unsecured().build().parseUnsecuredClaims(t); return null; } }\n', encoding="utf-8")
    (amb / "src/a.py").write_text('c = request.args.get("cliente_id")\nd = jwt.decode(t, options={"verify_signature": False})\n', encoding="utf-8")
    (amb / "src/g.sql").write_text("GRANT SELECT ON pedidos TO PUBLIC;\nGRANT EXEMPT ACCESS POLICY TO app_user;\n", encoding="utf-8")
    r0 = correr([PY, "tools/check_seguridad_codigo.py", str(amb), "--sin-autenticacion"]).stdout
    r = correr([PY, "tools/check_seguridad_codigo.py", str(amb), "--sin-autenticacion", "--acceso-empresa"])
    s = r.stdout
    ok = r.returncode == 1 and s.count("sin comprobar la firma") == 2 and "EXEMPT ACCESS POLICY" in s and \
        s.count("llega de la petición") == 2 and "cabecera de identidad" in s and "TO PUBLIC" in s and \
        r0.count("sin comprobar la firma") == 2 and "EXEMPT" not in r0 and "llega de la petición" not in r0 and "TO PUBLIC" not in r0
    anotar("check_seguridad_codigo.py: token sin firma siempre; EXEMPT ACCESS POLICY, ámbito desde la petición, cabecera de identidad y GRANT TO PUBLIC solo con --acceso-empresa",
           ok, s.strip().splitlines()[-1])
    ambok = tmp / "codigo-ambito-ok"
    (ambok / "src").mkdir(parents=True)
    (ambok / "src/ok.py").write_text('claims = jwt.decode(t, clave, algorithms=["RS256"], audience=aud, issuer=iss)\n'
                                     'ambitos = permisos.ambitos(claims["oid"])\n', encoding="utf-8")
    r = correr([PY, "tools/check_seguridad_codigo.py", str(ambok), "--sin-autenticacion", "--acceso-empresa"])
    anotar("check_seguridad_codigo.py acepta un token validado y los ámbitos sacados de los permisos",
           r.returncode == 0 and "AVISO" not in r.stdout, r.stdout.strip().splitlines()[-1])
    from importlib import util as _u
    sp = _u.spec_from_file_location("vh", RAIZ / "tools/valores_hostiles.py")
    vh = _u.module_from_spec(sp); sp.loader.exec_module(vh)
    cats = " ".join(e for e, _ in vh.ataques_web())
    anotar("valores_hostiles.ataques_web cubre inyección, XSS, SSRF, rutas, XXE y asignación masiva",
           all(k in cats for k in ("SQL", "XSS", "SSRF", "ruta", "XXE", "asignación masiva")), f"{len(vh.ataques_web())} entradas")
    # 7 ter. Cuestionador crítico, documentación del código, documentos en lenguaje humano e historial
    r = correr([PY, "tools/check_acta.py", "ejemplos/acta-cuestionamiento.md"])
    anotar("check_acta.py acepta un acta con solución por objeción", r.returncode == 0, r.stdout.strip().splitlines()[-1])
    acta = (RAIZ / "ejemplos/acta-cuestionamiento.md").read_text(encoding="utf-8")
    malas = {
        "sin solución": acta.replace("Caché de sesiones válidas en memoria 60 s con la base de datos como respaldo (media jornada; mantiene el acceso en caídas cortas; la baja de una sesión tarda hasta 60 s)", ""),
        "con elogios": acta.replace("Veredicto: se sostiene", "Veredicto: excelente decisión, se sostiene"),
        "sin intentos de refutación": acta.replace("Intentos de refutación:", "Notas:"),
    }
    codigos = []
    for nombre, texto in malas.items():
        f = tmp / f"acta-{len(codigos)}.md"
        f.write_text(texto, encoding="utf-8")
        codigos.append(correr([PY, "tools/check_acta.py", str(f)]).returncode)
    anotar("check_acta.py rechaza el acta sin solución, con elogios y sin intentos de refutación", codigos == [1, 1, 1], f"códigos {codigos}")
    doc = tmp / "docs"
    (doc / "src").mkdir(parents=True)
    (doc / "src/mal.py").write_text("def calcula(a, b):\n    return a * 1.21 + b\n", encoding="utf-8")
    (doc / "src/bien.py").write_text(
        '"""Calcula importes de pedidos para que el comercial los vea."""\n\n\ndef importe(base: float, iva: float) -> float:\n'
        '    """Calcula el importe con IVA de un pedido.\n\n    Sirve para que el comercial vea cuánto debe pagar el cliente.\n\n'
        '    Args:\n        base: importe sin IVA, en euros.\n        iva: tanto por uno de IVA, entre 0 y 1.\n\n'
        '    Returns:\n        El importe con IVA, en euros.\n    """\n    return base * (1 + iva)\n', encoding="utf-8")
    r1 = correr([PY, "tools/check_documentacion_codigo.py", str(doc / "src/mal.py")])
    r2 = correr([PY, "tools/check_documentacion_codigo.py", str(doc / "src/bien.py")])
    anotar("check_documentacion_codigo.py rechaza el código sin documentar y acepta el documentado",
           r1.returncode == 1 and r2.returncode == 0, f"códigos {r1.returncode} y {r2.returncode}")
    r1 = correr([PY, "tools/check_documento.py", "funcional", "ejemplos/funcional-pedidos.md"])
    r2 = correr([PY, "tools/check_documento.py", "diseno", "ejemplos/diseno-pedidos.md"])
    roto = tmp / "roto.md"
    roto.write_text("# Documento funcional\n\n- **Estado:** borrador\n\n## Para qué sirve\n\nTODO\n", encoding="utf-8")
    r3 = correr([PY, "tools/check_documento.py", "funcional", str(roto)])
    anotar("check_documento.py acepta los documentos funcional y de diseño de ejemplo y rechaza uno incompleto",
           (r1.returncode, r2.returncode, r3.returncode) == (0, 0, 1), f"códigos {r1.returncode}, {r2.returncode} y {r3.returncode}")
    h = tmp / "hist"
    h.mkdir()
    ahora = "2026-11-18T10:00:00+01:00"
    (h / "conv.jsonl").write_text(
        json.dumps({"fecha": ahora, "de": "orquestador", "a": "programador-java", "tipo": "encargo", "texto": "Implementa la tarea T-01"}, ensure_ascii=False) + "\n" +
        json.dumps({"fecha": ahora, "de": "programador-java", "a": "orquestador", "tipo": "entrega", "texto": "Hecho", "estado": "completada"}, ensure_ascii=False) + "\n", encoding="utf-8")
    (h / "conversaciones.jsonl").write_text((h / "conv.jsonl").read_text(encoding="utf-8"), encoding="utf-8")
    r = correr([PY, "tools/historial.py", "--registro", str(h), "--stdout", "--sin-html"])
    anotar("historial.py convierte las conversaciones entre agentes en un documento de revisión legible",
           r.returncode == 0 and "Implementa la tarea T-01" in r.stdout and "Programador Java" in r.stdout, f"{len(r.stdout.splitlines())} líneas")
    # 8 sexies. check_frontend: rechaza lo inseguro, acepta lo correcto y respeta las excepciones justificadas
    fe = tmp / "frontend"
    fe.mkdir()
    (fe / "mal.html").write_text('<!doctype html><html lang="es"><head><title>x</title><script src="https://cdn.x.com/a.js"></script></head>'
                                 '<body><main><h1>a</h1><a href="https://x.com" target="_blank">x</a><button onclick="go()">ir</button>'
                                 '<form method="get"><input type="password" aria-label="p"></form>'
                                 '<script>localStorage.setItem("authToken", t); el.innerHTML = "<b>" + x + "</b>"; eval(x);</script></main></body></html>',
                                 encoding="utf-8")
    (fe / "bien.html").write_text('<!doctype html><html lang="es"><head><title>x</title><meta http-equiv="Content-Security-Policy" content="default-src \'self\'">'
                                  '<script src="/app.js"></script></head><body><main><h1>a</h1>'
                                  '<a href="https://x.com" target="_blank" rel="noopener noreferrer">x</a>'
                                  '<form method="post" action="/a"><input type="hidden" name="_csrf" value="t"><label for="n">N</label><input id="n"></form></main></body></html>',
                                  encoding="utf-8")
    (fe / "excepcion.js").write_text("// frontend-ok XSS: HTML sanado con DOMPurify\nel.innerHTML = sanear(dato);\n", encoding="utf-8")
    f1 = correr([PY, "tools/check_frontend.py", str(fe / "mal.html")])
    f2 = correr([PY, "tools/check_frontend.py", str(fe / "bien.html")])
    f3 = correr([PY, "tools/check_frontend.py", str(fe / "excepcion.js")])
    f4 = correr([PY, "tools/check_frontend.py", str(fe / "excepcion.js"), "--sin-excepciones"])
    esperados = ["[SRI]", "[ENLACE]", "[CSP]", "[FORM]", "[TOKEN]", "[XSS]"]
    anotar("check_frontend.py: detecta XSS, CSP, SRI, token en localStorage, enlace y GET con contraseña; acepta lo correcto; la excepción solo avisa",
           f1.returncode == 1 and all(e in f1.stdout for e in esperados) and f2.returncode == 0 and f3.returncode == 0
           and "excepción justificada" in f3.stdout and f4.returncode == 1,
           f"códigos {f1.returncode}, {f2.returncode}, {f3.returncode}, {f4.returncode}")
    # 7 quater. Power Automate: validador de flujos y rol dado de alta
    r = correr([PY, "tools/check_flujo.py", "ejemplos/flujo-aviso-pedidos.json"])
    anotar("check_flujo.py acepta el flujo de ejemplo (ámbito de fallo, variables de entorno, sin secretos)",
           r.returncode == 0 and "0 errores" in r.stdout, r.stdout.strip().splitlines()[-1])
    base = json.loads((RAIZ / "ejemplos/flujo-aviso-pedidos.json").read_text(encoding="utf-8"))
    def variante(modifica):
        d = json.loads(json.dumps(base))
        modifica(d["properties"]["definition"])
        return d
    def sin_fallo(d):
        d["actions"].pop("Ambito_Tratar_el_fallo")
    def referencia_rota(d):
        d["actions"]["Ambito_Tratar_el_fallo"]["runAfter"] = {"Ambito_que_no_existe": ["Failed"]}
    def con_secreto(d):
        d["actions"]["Ambito_Avisar_al_responsable"]["actions"]["Buscar_responsable_del_cliente"]["inputs"]["headers"] = {"Authorization": "Bearer abcdefghijklmnop12345678"}
    def sin_cerrar(d):
        d["actions"]["Ambito_Tratar_el_fallo"]["actions"]["Anotar_el_motivo_del_fallo"]["inputs"] = "@result('Ambito_Avisar_al_responsable'"
    def por_http(d):
        d["actions"]["Ambito_Avisar_al_responsable"]["actions"]["Llamar_al_servicio"] = {"type": "Http", "runAfter": {}, "inputs": {"method": "GET", "uri": "http://servicio.interno/api"}}
    codigos = []
    for i, m in enumerate((sin_fallo, referencia_rota, con_secreto, sin_cerrar, por_http)):
        f = tmp / f"flujo-{i}.json"
        f.write_text(json.dumps(variante(m)), encoding="utf-8")
        codigos.append(correr([PY, "tools/check_flujo.py", str(f)]).returncode)
    anotar("check_flujo.py rechaza sin rama de error, referencia rota, token escrito, expresión sin cerrar y http://",
           codigos == [1, 1, 1, 1, 1], f"códigos {codigos}")
    malo = tmp / "flujo-aviso-nombre.json"
    malo.write_text(json.dumps(variante(lambda d: d["actions"].update({"Condition_2": {"type": "If", "runAfter": {"Ambito_Tratar_el_fallo": ["Succeeded", "Failed"]}, "expression": {"equals": [1, 1]}, "actions": {}}}))), encoding="utf-8")
    r = correr([PY, "tools/check_flujo.py", str(malo)])
    anotar("check_flujo.py avisa de nombres por defecto sin hacer fallar", r.returncode == 0 and "AVISO" in r.stdout and "nombre por defecto" in r.stdout, r.stdout.strip().splitlines()[-1])
    pol = json.loads((RAIZ / "raiz/.agentes/politica.json").read_text(encoding="utf-8"))
    faltan = [a for a in ("programador-power-automate",)
              if a not in pol["roles"] or a not in pol["canales"]["defecto"]["a"] or a not in pol["edicion_por_campos"]["doc/tareas/**"]]
    ficha = (RAIZ / "claude-code/.claude/agents/programador-power-automate.md").is_file() and (RAIZ / "copilot/agents/programador-power-automate.agent.md").is_file()
    anotar("El Programador Power Automate está en la política, en los canales, en las tareas y tiene sus dos fichas", not faltan and ficha, ", ".join(faltan))
    # 7 quater bis. Experto en bases de datos: modelo de datos, DDL y su rol
    r1 = correr([PY, "tools/check_modelo_datos.py", "ejemplos/datos-pedidos.md", "--ddl", "ejemplos/datos-pedidos-ddl/V001__cartera_y_registro.sql",
                 "--heredado", "ejemplos/datos-pedidos-ddl/heredado"])
    r2 = correr([PY, "tools/check_modelo_datos.py", "ejemplos/datos-telemetria.md"])
    anotar("check_modelo_datos.py acepta el modelo mixto (lo existente como NOTA, sin errores) con su DDL y el de series temporales de ejemplo",
           r1.returncode == 0 and r2.returncode == 0 and "NOTA" in r1.stdout, f"{r1.stdout.strip().splitlines()[-1]} · {r2.stdout.strip().splitlines()[-1]}")
    base_m = (RAIZ / "ejemplos/datos-pedidos.md").read_text(encoding="utf-8")
    base_t = (RAIZ / "ejemplos/datos-telemetria.md").read_text(encoding="utf-8")
    mut_m = [
        ("sin PK", base_m, "| comercial_id | NUMBER(12) identidad | no | PK |", "| comercial_id | NUMBER(12) identidad | no | |", "clave primaria"),
        ("N:M sin resolver", base_m, "| RE-1 | comercial | asignacion_cartera | 1:N |", "| RE-1 | comercial | cliente | N:M |", "N:M"),
        ("índice sin AC", base_m, "| AC-4, FK de RE-4 |", "| FK de RE-4 |", "no cita ningún patrón"),
        ("importe flotante en tabla nueva (sin «existente»)", base_m, "### EN-4 · pedido (existente)", "### EN-4 · pedido", "ERROR  modelo-3.md: EN-4.importe_total"),
        ("aprobado con preguntas", base_m, "**Estado:** cuestionado", "**Estado:** aprobado", "pregunta(s) abierta(s)"),
        ("sin diagrama", base_m, "erDiagram", "flowchart", "erDiagram"),
        ("NoSQL sin diseño físico", base_m, "**Almacén:** relacional", "**Almacén:** documental", "Diseño físico no relacional"),
        ("serie sin retención", base_t, "- Retención: crudo 90 días", "- Conservación: crudo 90 días", "Retención:"),
        ("sin Esquema", base_m, "**Esquema:** mixto", "**Tipo:** mixto", "Esquema:"),
        ("sin Versionado", base_m, "**Versionado:**", "**Herramienta:**", "Versionado:"),
        ("mixto sin Esquema existente", base_m, "## Esquema existente", "## Lo que había", "Esquema existente"),
        ("datos sin autorización", base_m, "- Migración de datos: no", "- Migración de datos: sí", "Autorización:"),
        ("tabla existente cambiada sin DM", base_m, "- Cambios en tablas existentes: ninguno", "- Cambios en tablas existentes: DM-9 añade email a CLIENTES", "DM-9"),
        ("existente en esquema nuevo", base_m, "**Esquema:** mixto", "**Esquema:** nuevo", "esquema dice «nuevo»"),
        ("base existente sin «Adoptar versionado»", base_m, "**Adoptar versionado:**", "**Otra cosa:**", "Adoptar versionado"),
        ("línea base sin petición expresa", base_m, "- Cambios en tablas existentes: ninguno", "- Cambios en tablas existentes: ninguno\n\nLínea base de CLIENTES y PEDIDOS con linea_base.py.", "petición expresa"),
    ]
    fallos_m = []
    for i, (nombre, texto, de, a_, esperado) in enumerate(mut_m):
        f = tmp / f"modelo-{i}.md"
        f.write_text(texto.replace(de, a_), encoding="utf-8")
        rr = correr([PY, "tools/check_modelo_datos.py", str(f)])
        if rr.returncode != 1 or esperado not in rr.stdout:
            fallos_m.append(nombre)
    ddl = tmp / "malo.sql"
    ddl.write_text("create table sin_pk (a number);\ncreate table linea (precio float, pedido_id number references pedido(pedido_id),"
                   " constraint pk_linea primary key (pedido_id, precio));\n", encoding="utf-8")
    rd = correr([PY, "tools/check_modelo_datos.py", "--ddl", str(ddl)])
    if not (rd.returncode == 1 and "sin_pk no tiene clave primaria" in rd.stdout and "coma flotante" in rd.stdout and "sin nombre" in rd.stdout):
        fallos_m.append("DDL sin PK, con float y FK sin nombre")
    anotar("check_modelo_datos.py rechaza sin PK, N:M sin resolver, índice sin AC-n, importe flotante, aprobado con preguntas, "
           "sin diagrama, NoSQL sin diseño físico, serie sin retención, sin Esquema ni Versionado, mixto sin «Esquema existente», "
           "datos sin autorización, tabla existente cambiada sin DM y DDL sin PK", not fallos_m, ", ".join(fallos_m))
    # 7 quater ter. Lo existente manda y el versionado con Liquibase
    cambio = tmp / "cambia-existente.sql"
    cambio.write_text("ALTER TABLE pedidos DROP COLUMN importe;\nRENAME clientes TO cliente;\nALTER TABLE pedidos ADD (nota VARCHAR2(50 CHAR));\n", encoding="utf-8")
    rc = correr([PY, "tools/check_modelo_datos.py", "--ddl", str(cambio), "--heredado", "ejemplos/datos-pedidos-ddl/heredado"])
    rl = correr([PY, "tools/check_modelo_datos.py", "--liquibase", "ejemplos/datos-pedidos-liquibase"])
    lq = tmp / "liquibase-malo"
    lq.mkdir()
    (lq / "a.sql").write_text("--liquibase formatted sql\n--changeset p:1\nCREATE TABLE a (id NUMBER CONSTRAINT pk_a PRIMARY KEY);\n"
                              "--changeset p:1\nINSERT INTO a (id) VALUES (1);\n--rollback DELETE FROM a;\n", encoding="utf-8")
    (lq / "b.xml").write_text('<databaseChangeLog xmlns="http://www.liquibase.org/xml/ns/dbchangelog">'
                              '<changeSet id="2" author="p"><update tableName="a"><column name="id" value="2"/></update></changeSet>'
                              '<changeSet id="3" author="p"><dropAll/><rollback/></changeSet></databaseChangeLog>', encoding="utf-8")
    rm = correr([PY, "tools/check_modelo_datos.py", "--liquibase", str(lq)])
    esperados = ("no lleva rollback", "repetido", "sin la etiqueta", "dropAll")
    anotar("Lo existente manda: el DDL heredado sale como NOTA y quitar o renombrar una tabla existente es error; Liquibase: "
           "acepta el changelog de ejemplo y rechaza sin rollback, id repetido, datos sin «migracion-datos» y dropAll",
           rc.returncode == 1 and "DROP sobre la tabla existente pedidos" in rc.stdout and "RENAME de la tabla existente clientes" in rc.stdout
           and "ALTER TABLE pedidos ADD" in rc.stdout and rl.returncode == 0 and "5 changeset(s)" in rl.stdout
           and rm.returncode == 1 and all(e in rm.stdout for e in esperados),
           f"existente {rc.returncode} · ejemplo {rl.stdout.strip().splitlines()[-1]} · malo {rm.returncode}")
    # 7 quater quater. Línea base de Liquibase: solo estructura, marcada y repetible
    lb_dir = tmp / "linea-base"
    shutil.copytree(RAIZ / "ejemplos/linea-base-ventas", lb_dir)
    lbx = lb_dir / "base" / "linea-base.xml"
    c1 = correr([PY, "tools/linea_base.py", "comprobar", str(lbx)])
    m0 = correr([PY, "tools/linea_base.py", "marcar", str(lbx)])  # sin petición expresa: no marca
    sin_peticion = m0.returncode == 1 and "petición" in m0.stdout and 'labels="linea-base"' in lbx.read_text(encoding="utf-8") \
        and "base-0001-" not in lbx.read_text(encoding="utf-8")
    m1 = correr([PY, "tools/linea_base.py", "marcar", str(lbx), "--peticion", "usuario, 2026-11-22"])
    m2 = correr([PY, "tools/linea_base.py", "marcar", str(lbx), "--peticion", "usuario, 2026-11-22"])
    marcado = lbx.read_text(encoding="utf-8")
    maestro_lb = (lb_dir / "changelog-maestro.xml").read_text(encoding="utf-8") if (lb_dir / "changelog-maestro.xml").is_file() else ""
    cl = correr([PY, "tools/check_modelo_datos.py", "--liquibase", str(lb_dir)])
    sucio = tmp / "linea-base-con-datos.xml"
    sucio.write_text((RAIZ / "ejemplos/linea-base-ventas/base/linea-base.xml").read_text(encoding="utf-8").replace(
        "</databaseChangeLog>", '<changeSet author="x" id="d1"><insert tableName="CLIENTES"><column name="NIF" value="1"/></insert></changeSet></databaseChangeLog>'), encoding="utf-8")
    c2 = correr([PY, "tools/linea_base.py", "comprobar", str(sucio)])
    pl = correr([PY, "tools/linea_base.py", "plan", "--esquema", "VENTAS"])
    anotar("linea_base.py: sin --peticion no marca; plan solo de estructura (sin «data»), comprueba, rechaza datos, marca con etiqueta, autor y MARK_RAN, crea el maestro y es repetible",
           sin_peticion and c1.returncode == 0 and m1.returncode == 0 and m2.returncode == 0 and marcado.count('onFail="MARK_RAN"') == 3
           and marcado.count('author="linea-base"') == 4 and "base-0001-" in marcado and "base-base-" not in marcado
           and 'include file="base/linea-base.xml"' in maestro_lb and cl.returncode == 0 and c2.returncode == 1 and "copia datos" in c2.stdout
           and pl.returncode == 0 and "--diff-types=tables,columns" in pl.stdout and ",data" not in pl.stdout,
           f"comprobar {c1.returncode}/{c2.returncode} · marcar {m1.returncode}/{m2.returncode} · liquibase {cl.returncode}")
    pol_lq = json.loads((RAIZ / "raiz/.agentes/politica.json").read_text(encoding="utf-8"))
    anotar("Liquibase y Flyway preguntan siempre; drop-all y flyway clean, prohibidos; existe datos-versionado",
           "\\bliquibase\\b" in pol_lq["comandos"]["siempre_preguntar"] and "\\bflyway\\b" in pol_lq["comandos"]["siempre_preguntar"]
           and any("drop-all" in x for x in pol_lq["comandos_prohibidos"]) and any("clean" in x for x in pol_lq["comandos_prohibidos"])
           and (RAIZ / "copilot/instructions/datos-versionado.instructions.md").is_file())
    pol_bd = json.loads((RAIZ / "raiz/.agentes/politica.json").read_text(encoding="utf-8"))
    rol_bd = pol_bd["roles"].get("experto-bd", {})
    prog = ("programador-java", "programador-python", "programador-arduino", "programador-oracle", "programador-frontend", "programador-power-automate")
    ok_bd = (rol_bd.get("escribe") == ["doc/datos/**"] and "experto-bd" in pol_bd["roles"]["orquestador"]["llama"]
             and pol_bd["canales"].get("consulta-datos", {}).get("a") == ["experto-bd"]
             and all("doc/datos/**" in pol_bd["roles"][r]["no_escribe"] for r in prog)
             and all((RAIZ / x).is_file() for x in ("claude-code/.claude/agents/experto-bd.md", "copilot/agents/experto-bd.agent.md",
                     "copilot/instructions/datos-modelado.instructions.md", "copilot/instructions/datos-nosql.instructions.md",
                     "copilot/instructions/datos-series-temporales.instructions.md")))
    anotar("El Experto en bases de datos escribe solo en doc/datos/, lo llama el Orquestador, tiene el canal consulta-datos, "
           "sus fichas y sus tres instrucciones, y doc/datos/ es zona ajena de los programadores", ok_bd)
    # 7 quinquies. Comité de decisión: seis voces, acta, citas y umbral
    com = "ejemplos/comite-pedidos"
    rr = [correr([PY, "tools/check_comite.py", "voz", f"{com}/voz-{v}.md"]).returncode for v in ("negativista", "conservador", "optimista", "tecnologo", "operador", "negocio")]
    ra = correr([PY, "tools/check_comite.py", "acta", f"{com}/acta-comite.md", "--voces", com])
    anotar("check_comite.py acepta las seis voces y el acta de ejemplo, cruzados entre sí", rr == [0] * 6 and ra.returncode == 0, f"voces {rr} · acta {ra.returncode} {ra.stdout.strip().splitlines()[-1]}")
    voz_op = (RAIZ / f"{com}/voz-operador.md").read_text(encoding="utf-8")
    acta_c = (RAIZ / f"{com}/acta-comite.md").read_text(encoding="utf-8")
    # (nombre, tipo, texto original, de, a, texto esperado en la salida)
    mutaciones = [
        ("hallazgo sin solución", "voz", voz_op, "| P-3 | H-3 |", "| P-3 | H-1 |", "hallazgo sin solución"),
        ("propuesta sin coste", "voz", voz_op, "| 1 día | Soporte sigue cada caso |", "| — | Soporte sigue cada caso |", "«Coste» está vacío"),
        ("veredicto inválido", "voz", voz_op, "Veredicto: a favor con condiciones", "Veredicto: quizás", "veredicto debe ser"),
        ("elogio de relleno", "voz", voz_op, "Si falla un lunes", "Excelente idea. Si falla un lunes", "elogio"),
        ("sin supuestos del análisis", "voz", voz_op, "## Supuestos del análisis que cuestiono", "## Otras cosas", "supuestos del análisis"),
        ("propuesta principal que no existe", "voz", voz_op, "Mi propuesta principal: P-1", "Mi propuesta principal: P-9", "no existe en «Lo que propongo»"),
        ("voz que falta en el acta", "acta", acta_c, "| Negocio | a favor | P-1: medir las consultas actuales antes de empezar |\n", "", "Falta la voz «negocio»"),
        ("opción sin «En contra»", "acta", acta_c, "- **En contra:** ninguna.\n", "", "«En contra:»"),
        ("sin opción mínima", "acta", acta_c, "### Opción B · mínima", "### Opción B · intermedia", "«mínima»"),
        ("sin «Decide: el usuario»", "acta", acta_c, "Decide: el usuario", "Decide: el presidente", "Decide: el usuario"),
        ("cita que no existe", "acta", acta_c, "operador:P-2.", "operador:P-9.", "no existe en el archivo"),
        ("cita literal que no está en la voz", "acta", acta_c, "«Exige P-1 y P-2 dentro del alcance.»", "«Exige algo distinto que nadie escribió.»", "no está tal cual"),
        ("riesgo sin solución que no llega al acta", "acta", acta_c, "- negativista:R-1:", "- Otro riesgo:", "no aparece en el acta"),
        ("propuesta principal distinta de la que marcó la voz", "acta", acta_c, "| Negativista | a favor con condiciones | P-1:", "| Negativista | a favor con condiciones | P-2:", "ella marcó"),
        ("tipo de cambio inválido", "acta", acta_c, "| reapertura |", "| quizá |", "«ampliación» o «reapertura»"),
        ("sin la frase de que no es un tribunal", "acta", acta_c, "Esto es un generador de ángulos y compromisos, no un tribunal: que varias voces coincidan no es evidencia.", "", "generador de ángulos"),
    ]
    fallos = []
    for i, (nombre, tipo, orig, de, a, esperado) in enumerate(mutaciones):
        if de not in orig:
            fallos.append(f"{nombre} (mutación sin efecto)")
            continue
        d = tmp / f"comite-{i}"
        shutil.copytree(RAIZ / com, d)
        archivo = d / ("voz-operador.md" if tipo == "voz" else "acta-comite.md")
        archivo.write_text(orig.replace(de, a, 1), encoding="utf-8")
        args = [PY, "tools/check_comite.py", tipo, str(archivo)] + (["--voces", str(d)] if tipo == "acta" else [])
        r = correr(args)
        if r.returncode != 1 or esperado not in r.stdout:
            fallos.append(nombre)
    anotar("check_comite.py rechaza, cada uno por su motivo: hallazgo sin solución, sin coste, veredicto, elogio, supuestos, propuesta principal, voz que falta, opción sin «En contra», sin mínima, sin «Decide», cita inexistente, cita literal falsa, riesgo perdido, principal cambiada, tipo de cambio y frase fija",
           not fallos, ", ".join(fallos) or f"{len(mutaciones)} casos")
    d = tmp / "comite-gen"
    shutil.copytree(RAIZ / com, d)
    texto = (d / "voz-operador.md").read_text(encoding="utf-8").replace("Un identificador de traza por petición, visible en el error del usuario", "Añadir un log")
    (d / "voz-operador.md").write_text(texto, encoding="utf-8")
    r = correr([PY, "tools/check_comite.py", "voz", str(d / "voz-operador.md")])
    anotar("check_comite.py avisa de las soluciones genéricas sin bloquear", r.returncode == 0 and "genérica" in r.stdout, r.stdout.strip().splitlines()[-1])
    d2 = tmp / "comite-dif"
    shutil.copytree(RAIZ / com, d2)
    (d2 / "voz-negocio.md").write_text((d2 / "voz-negocio.md").read_text(encoding="utf-8").replace("Veredicto: a favor,", "Veredicto: en contra,"), encoding="utf-8")
    r = correr([PY, "tools/check_comite.py", "acta", str(d2 / "acta-comite.md"), "--voces", str(d2)])
    anotar("check_comite.py detecta que el acta no coincide con el veredicto de una voz", r.returncode == 1 and "su archivo dice" in r.stdout, r.stdout.strip().splitlines()[-1])
    u1 = correr([PY, "tools/check_umbral_comite.py", "ejemplos/analisis-empresarial-seguridad.md"]).stdout
    u2 = correr([PY, "tools/check_umbral_comite.py", "ejemplos/analisis-boton-modos.md"]).stdout
    u3 = correr([PY, "tools/check_umbral_comite.py", "ejemplos/analisis-boton-modos.md", "--forzar"]).stdout
    anotar("check_umbral_comite.py convoca con integraciones y L2, no convoca en un análisis pequeño y obedece a --forzar",
           u1.startswith("Convocar: sí") and u2.startswith("Convocar: no") and u3.startswith("Convocar: sí") and "no convoco" not in u2 + u3.lower(),
           f"{u1.splitlines()[0]} · {u2.splitlines()[0]} · {u3.splitlines()[0]}")
    pol = json.loads((RAIZ / "raiz/.agentes/politica.json").read_text(encoding="utf-8"))
    ok = all(a in pol["roles"] and a in pol["roles"]["orquestador"]["llama"] for a in ("comite-voz", "comite-presidente"))
    ok = ok and all((RAIZ / f"claude-code/.claude/agents/{a}.md").is_file() and (RAIZ / f"copilot/agents/{a}.agent.md").is_file() for a in ("comite-voz", "comite-presidente"))
    anotar("El comité (voz y presidente) está en la política, lo llama el orquestador y tiene sus dos fichas", ok)
    r = correr([PY, "tools/check_arquitectura.py", "ejemplos/arquitectura-boton-modos.md"])
    anotar("check_arquitectura.py sobre el ejemplo", r.returncode == 0, r.stdout.strip().splitlines()[-1])
    r = correr([PY, "tools/check_diseno.py", "ejemplos/diseno-riego.md"])
    anotar("check_diseno.py sobre el ejemplo", r.returncode == 0, r.stdout.strip().splitlines()[-1])

    # 8 bis. Contratos y ciclo TDD de extremo a extremo
    r = correr([PY, "tools/contratos.py"])
    anotar("Contratos ENCARGO y ENTREGA (ejemplos válidos)", r.returncode == 0, r.stdout.strip())
    t = tmp / "tdd"
    (t / "doc" / "tareas").mkdir(parents=True)
    (t / "src").mkdir()
    shutil.copy(RAIZ / "ejemplos/2026-11-12-boton-modos.md", t / "doc/tareas/t.md")
    (t / "src" / "__init__.py").write_text("")
    (t / "src" / "suma.py").write_text("def suma(a, b):\n    raise NotImplementedError\n")
    (t / "prueba_suma.py").write_text("import sys\nfrom src.suma import suma\nsys.exit(0 if suma(2, 3) == 5 else 1)\n")
    orden = [PY, "prueba_suma.py"]
    tdd = [PY, str(RAIZ / "tools" / "tdd.py")]
    r0 = correr(tdd + ["rojo", "doc/tareas/t.md", "T-03", "--revision", "hecha", "--pruebas", "prueba_suma.py", "--"] + orden, cwd=t)  # sin registro: no vale
    r1 = correr(tdd + ["rojo", "doc/tareas/t.md", "T-03", "--revision", "no-aplica:prueba de humo", "--pruebas", "prueba_suma.py", "--"] + orden, cwd=t)
    (t / "src" / "suma.py").write_text("def suma(a, b):\n    return a + b\n")
    (t / "prueba_suma.py").write_text((t / "prueba_suma.py").read_text() + "# retocada\n")
    r2 = correr(tdd + ["verde", "doc/tareas/t.md", "T-03", "--"] + orden, cwd=t)
    (t / "prueba_suma.py").write_text((t / "prueba_suma.py").read_text().replace("# retocada\n", ""))
    r3 = correr(tdd + ["verde", "doc/tareas/t.md", "T-03", "--"] + orden, cwd=t)
    anotar("TDD: revisión previa comprobada en el registro, rojo, verde rechazado si se toca la prueba, verde válido",
           (r0.returncode, r1.returncode, r2.returncode, r3.returncode) == (1, 0, 1, 0),
           f"códigos {r0.returncode}, {r1.returncode}, {r2.returncode}, {r3.returncode}")

    # 9. Arnés de pruebas funcionales: ejecución guiada (apta) y sin persona (incompleta)
    salida = tmp / "pruebas"
    resp = tmp / "respuestas.json"
    resp.write_text(json.dumps({"PF-05": {"estado": "pasa", "observaciones": "revisión automática"}}))
    r1 = correr([PY, "ejemplos/pruebas-check-tareas/run.py", "--respuestas", str(resp), "--salida", str(salida / "apto")])
    r2 = correr([PY, "ejemplos/pruebas-check-tareas/run.py", "--no-interactivo", "--salida", str(salida / "incompleto")])
    anotar("Arnés de pruebas: guiada → apto (0); sin persona → incompleto (2)", (r1.returncode, r2.returncode) == (0, 2),
           f"códigos {r1.returncode} y {r2.returncode}")

    # 10. Manual de ejemplo contra los resultados aptos e incompletos
    apto = next((salida / "apto").glob("resultados-*.json"))
    incompleto = next((salida / "incompleto").glob("resultados-*.json"))
    r1 = correr([PY, "tools/check_manual.py", "ejemplos/usuario/validador-tareas.md", "--resultados", str(apto)])
    r2 = correr([PY, "tools/check_manual.py", "ejemplos/usuario/validador-tareas.md", "--resultados", str(incompleto)])
    anotar("check_manual.py: acepta lo probado y rechaza lo no probado", r1.returncode == 0 and r2.returncode == 1,
           f"códigos {r1.returncode} y {r2.returncode}")

    # 11. Estado del proyecto
    doc = tmp / "proyecto" / "doc"
    (doc / "tareas").mkdir(parents=True)
    shutil.copy(RAIZ / "ejemplos/2026-11-12-boton-modos.md", doc / "tareas")
    r = correr([PY, "tools/estado.py", "--doc", str(doc)])
    estado = (doc / "ESTADO.md").read_text(encoding="utf-8") if (doc / "ESTADO.md").is_file() else ""
    anotar("estado.py genera doc/ESTADO.md", r.returncode == 0 and "Próxima entrega" in estado and "T-03" in estado,
           "siguiente tarea y próxima entrega presentes" if "T-03" in estado else r.stderr[-200:])

    # 12. Instalación en un repositorio vacío y verificación de VS Code
    repo = tmp / "repo"
    repo.mkdir()
    r = correr([PY, str(RAIZ / "tools/instalar_agentes.py"), str(repo), "--vscode", "--claude"])
    v = correr([PY, "tools/verificar_vscode.py"], cwd=repo)
    pv = Path(tempfile.mkdtemp(prefix="revision-version-"))
    (pv / ".agentes").mkdir()
    (pv / ".agentes" / "version.json").write_text(json.dumps({"sitios": [{"archivo": "app.cfg", "version": "(^version=)(\\S+)", "fecha": "(^date=)(\\d{4}-\\d{2}-\\d{2})"}]}))
    (pv / "app.cfg").write_text("version=1.0.0\ndate=2026-01-01\n")
    (pv / "CHANGELOG.md").write_text("## [1.0.1] - 2026-11-14\n")
    r1 = correr([PY, "tools/version.py", "--root", str(pv), "--write", "--date", "2026-11-14"])
    r2 = correr([PY, "tools/version.py", "--root", str(pv), "--check"])
    anotar("version.py: sube versión y fecha y --check lo confirma", r1.returncode == 0 and r2.returncode == 0 and (pv / "app.cfg").read_text() == "version=1.0.1\ndate=2026-11-14\n",
           "1.0.0 → 1.0.1")
    gt = Path(tempfile.mkdtemp(prefix="revision-gestor-")) / "t.md"
    shutil.copy(RAIZ / "ejemplos" / "2026-11-12-boton-modos.md", gt)
    g1 = correr([PY, "tools/gestor_tareas.py", "estado", str(gt), "--tarea", "T-03", "--estado", "en curso", "--rol", "programador-arduino"])
    g2 = correr([PY, "tools/gestor_tareas.py", "estado", str(gt), "--tarea", "T-03", "--estado", "hecha", "--rol", "programador-arduino"])
    g3 = correr([PY, "tools/gestor_tareas.py", "estado", str(gt), "--tarea", "T-03", "--estado", "por verificar", "--rol", "programador-java"])
    g4 = correr([PY, "tools/check_tareas.py", str(gt)])
    g5 = correr([PY, "tools/gestor_tareas.py", "estado", str(gt), "--tarea", "T-03", "--estado", "por_verificar", "--rol", "programador-arduino"])
    anotar("gestor_tareas.py: el rechazo en curso → hecha indica «por verificar» y el alias por_verificar se acepta",
           "por verificar" in g2.stderr and g5.returncode == 0, g2.stderr.strip()[-120:])
    anotar("gestor_tareas.py: acepta lo válido, rechaza salto de estado y rol ajeno, deja el documento válido",
           (g1.returncode, g2.returncode, g3.returncode, g4.returncode) == (0, 1, 1, 0), "códigos 0, 1, 1 y documento válido")
    da = Path(tempfile.mkdtemp(prefix="revision-decisiones-"))
    (da / "doc" / "tareas").mkdir(parents=True)
    shutil.copy(RAIZ / "ejemplos" / "2026-11-12-boton-modos.md", da / "doc" / "tareas" / "t.md")
    base = [PY, str(RAIZ / "tools" / "decision_auto.py")]
    d1 = correr(base + ["registrar", "--rol", "orquestador", "--fase", "F1", "--categoria", "arquitectura", "--conflicto", "x", "--regla", "y",
                        "--decision", "z", "--alternativa", "w"], cwd=da)
    d2 = correr([PY, str(RAIZ / "tools" / "gestor_tareas.py"), "fase", "doc/tareas/t.md", "--fase", "F1", "--estado", "cerrada", "--rol", "orquestador"], cwd=da)
    d3 = correr(base + ["registrar", "--rol", "programador-java", "--fase", "F1", "--categoria", "otra", "--conflicto", "x", "--regla", "y",
                        "--decision", "z", "--alternativa", "w"], cwd=da)
    anotar("decision_auto.py: la decisión síncrona bloquea el cierre de fase y solo la registra el Orquestador",
           (d1.returncode, d2.returncode, d3.returncode) == (0, 1, 1) and "pendientes" not in d2.stdout and "D-001" in d2.stderr,
           f"códigos {d1.returncode}, {d2.returncode}, {d3.returncode}")
    cb = Path(tempfile.mkdtemp(prefix="revision-cabecera-"))
    ahora = correr([PY, "tools/ahora.py"]).stdout.strip()
    (cb / "ok.py").write_text(f'"""Prueba.\n\nVersión: 1.0.0\nFecha: {ahora}\nFunción: de prueba.\n"""\n')
    (cb / "mala.py").write_text('"""Prueba.\n\nVersión: 1.0.0\nFecha: 2020-01-01 10:00 +01:00\nFunción: de prueba.\n"""\n')
    (cb / "sin.py").write_text("x = 1\n")
    c1 = correr([PY, str(RAIZ / "tools" / "check_cabecera.py"), "ok.py"], cwd=cb)
    c2 = correr([PY, str(RAIZ / "tools" / "check_cabecera.py"), "mala.py"], cwd=cb)
    c3 = correr([PY, str(RAIZ / "tools" / "check_cabecera.py"), "sin.py"], cwd=cb)
    c4 = correr([PY, str(RAIZ / "tools" / "check_cabecera.py"), "--estampar", "mala.py"], cwd=cb)
    anotar("check_cabecera.py: acepta una cabecera real, rechaza la inventada y la que falta, y la estampa con la hora del sistema",
           (c1.returncode, c2.returncode, c3.returncode, c4.returncode) == (0, 1, 1, 0), "códigos 0, 1, 1 y 0")
    mh = correr([PY, "tools/medir_hooks.py", "--llamadas", "3", "--paralelo", "4"])
    anotar("medir_hooks.py: el registro aguanta guardianes concurrentes", mh.returncode == 0,
           next((l.strip() for l in mh.stdout.splitlines() if "OK" in l or "FALLO" in l), mh.stderr[-150:]))
    anotar("Instalación limpia + verificar_vscode.py", r.returncode == 0 and v.returncode == 0,
           next((l for l in v.stdout.splitlines() if "Prueba de humo" in l), v.stdout[-200:]).replace("OK     ", ""))
    r = correr([PY, str(RAIZ / "tools/instalar_agentes.py"), str(repo), "--vscode", "--claude"])
    anotar("Reinstalar no cambia nada", "0 archivo(s)" in r.stdout, r.stdout.splitlines()[0] if r.stdout else r.stderr[-200:])

    # 9. Modo PoC: ficha, ejemplo HTML con JSON, rol y los dos modos instalados
    rp = correr([PY, "tools/check_poc.py", "ejemplos/ficha-poc.md", "--raiz", "ejemplos", "--hoy", "2026-11-21"])
    fe = correr([PY, "tools/check_frontend.py", "ejemplos/poc-visor"])
    anotar("check_poc.py acepta la ficha de ejemplo y check_frontend.py el visor HTML con JSON embebido",
           rp.returncode == 0 and "0 aviso" in rp.stdout and fe.returncode == 0,
           f"poc {rp.returncode} · frontend {fe.returncode} · {rp.stdout.strip().splitlines()[-1]}")
    pz = tmp / "poc"
    (pz / "p").mkdir(parents=True)
    html = (RAIZ / "ejemplos/poc-visor/index.html").read_text(encoding="utf-8").replace("<\\/script>", "</script>")
    (pz / "p/index.html").write_text(html, encoding="utf-8")
    (pz / "p/a.py").write_text('"""Prueba."""\n# correo: ana.garcia@empresa-real.es\n', encoding="utf-8")
    base = (RAIZ / "ejemplos/ficha-poc.md").read_text(encoding="utf-8").split("## Archivos")[0]

    def ficha_poc(nombre: str, cambios: dict, archivos: str = "") -> subprocess.CompletedProcess:
        texto = base
        for viejo_, nuevo_ in cambios.items():
            texto = texto.replace(viejo_, nuevo_)
        (pz / nombre).write_text(texto + "## Archivos\n\n" + archivos + "\n## Resultado\n\n- Decisión: tirar\n", encoding="utf-8")
        return correr([PY, str(RAIZ / "tools/check_poc.py"), nombre, "--raiz", ".", "--hoy", "2026-11-21", "--max-archivos", "1"], cwd=pz)
    casos = {
        "reales": ficha_poc("reales.md", {"Datos: ficticios": "Datos: reales"}),
        "sin campo": ficha_poc("sin.md", {"- Éxito:": "- Exito_no:"}),
        "fecha": ficha_poc("fecha.md", {"Caduca: 2026-12-21": "Caduca: mañana"}),
        "tecnologia": ficha_poc("cobol.md", {"Tecnología: HTML+JSON": "Tecnología: Python, Cobol"}),
        "json roto": ficha_poc("json.md", {}, "- p/index.html\n"),
    }
    errores_poc = [k for k, r in casos.items() if r.returncode != 1]
    (pz / "apex/poc-pedidos").mkdir(parents=True)
    (pz / "apex/poc-pedidos/application.apx").write_text("application poc-pedidos\n", encoding="utf-8")
    apex = ficha_poc("apex.md", {"Tecnología: HTML+JSON": "Tecnología: APEX, Python"}, "- apex/poc-pedidos/application.apx\n")
    if apex.returncode != 0 or "marca" in apex.stdout:
        errores_poc.append("APEX con .apx sin marca")
    # mismas tecnologías que el equipo completo (decisión del usuario, 2026-11-22)
    for tec in ("Oracle, ORDS", "Arduino", "Frontend"):
        if ficha_poc("tec.md", {"Tecnología: HTML+JSON": "Tecnología: " + tec}).returncode != 0:
            errores_poc.append("rechaza " + tec)
    avisos = ficha_poc("avisos.md", {"Caduca: 2026-12-21": "Caduca: 2026-01-01"}, "- p/a.py\n- p/falta.js\n")
    esperados = ("caducó", "límite 1", "no existe", "marca", "no parece ficticio")
    sin_aviso = [e for e in esperados if e not in avisos.stdout]
    anotar("check_poc.py acepta APEX (sin exigir marca en los .apx), Oracle, ORDS, Arduino y frontend, y rechaza datos reales, campo que falta, fecha inválida, tecnología desconocida y </script> sin escapar; avisa de caducidad, límites, "
           "archivo que falta, marca PoC y dato que parece real",
           not errores_poc and avisos.returncode == 0 and not sin_aviso,
           f"sin error: {errores_poc or 'ninguno'} · sin aviso: {sin_aviso or 'ninguno'}")
    rl = politica["roles"].get("poc", {})
    ok_rol = (rl.get("sesion_principal") is True and sorted(rl.get("llama", [])) == ["probador-funcional"]
              and "poc" not in politica["roles"]["orquestador"]["llama"]
              and {"oracle", "arduino", "frontend", "java", "python"} <= set(rl.get("perfil", []))
              and (RAIZ / "copilot/agents/poc.agent.md").is_file()
              and (RAIZ / "copilot/instructions/poc.instructions.md").is_file()
              and politica["alias_agentes"].get("programador ligero") == "poc")
    anotar("El agente PoC es sesión principal, solo llama al Probador (el Cuestionador solo en arquitectura, 1.9.2), tiene los perfiles de todas las tecnologías y sus fichas", ok_rol)
    rl_repo = tmp / "repo-modos"
    (rl_repo / ".claude/agents").mkdir(parents=True)
    (rl_repo / ".claude/agents/programador-ligero.md").write_text("viejo", encoding="utf-8")   # resto de la 2.5.x
    i1 = correr([PY, str(RAIZ / "tools/instalar_agentes.py"), str(rl_repo), "--claude", "--vscode", "--oracle", "--forzar"])
    ajustes = json.loads((rl_repo / ".claude/settings.json").read_text(encoding="utf-8"))
    hook = json.dumps(ajustes.get("hooks", {}))
    claude1 = (rl_repo / "CLAUDE.md").read_text(encoding="utf-8")
    piezas = ["tools/modo.py", ".claude/commands/orquestador.md", ".claude/commands/poc.md",
              ".github/prompts/orquestador.prompt.md", ".github/prompts/poc.prompt.md", ".github/agents/poc.agent.md",
              ".github/agents/orquestador.agent.md", "tools/check_poc.py"]
    faltan_p = [x for x in piezas if not (rl_repo / x).is_file()]
    retirado = not (rl_repo / ".claude/agents/programador-ligero.md").exists() and (rl_repo / ".claude/agents/programador-ligero.md.antes").is_file()
    sobra = [x for x in (".claude/agents/orquestador.md", ".claude/agents/poc.md") if (rl_repo / x).exists()]
    i2 = correr([PY, str(RAIZ / "tools/instalar_agentes.py"), str(rl_repo), "--claude", "--ligero"])
    m1 = correr([PY, str(rl_repo / "tools/modo.py"), "poc"])
    modo1 = json.loads((rl_repo / ".agentes/modo.json").read_text(encoding="utf-8"))
    skills = any((rl_repo / ".claude/skills/apex").rglob("SKILL.md"))
    ok_inst = (i1.returncode == 0 and "agent" not in ajustes and "guardia.py sesion" in hook and "guardia.py comun" not in hook
               and "/orquestador" in claude1 and "/poc" in claude1 and not faltan_p and retirado and not sobra
               and i2.returncode == 0 and "ya no hace falta" in i2.stdout and m1.returncode == 0
               and modo1.get("modo") == "poc" and modo1.get("sesion") is None and skills)
    anotar("Instalar deja los dos modos: sin agente fijo, hook «sesion», /orquestador y /poc en Claude Code y Copilot, retira lo de la 2.5.x con --forzar y --ligero ya no hace falta",
           ok_inst, f"faltan {faltan_p or 'ninguna'} · sobran {sobra or 'ninguno'} · retirado {retirado} · agent {ajustes.get('agent')} · skills {skills}")

    # 13. Modo express: de la planificación al informe, con el guardián real
    rx = correr([PY, "tools/test_express.py"])
    ultima = (rx.stdout.strip().splitlines() or [""])[-1]
    anotar("Modo express: transparente sin activar, exige el flujo completo, solo frena el push, respeta guardián y settings, TDD y cierre de fase comprobados, informe final",
           rx.returncode == 0, ultima if rx.returncode == 0 else "; ".join(l for l in rx.stdout.splitlines() if l.startswith("FALLA"))[:400] or rx.stderr[-300:])

    shutil.rmtree(tmp, ignore_errors=True)
    ancho = max(len(n) for n, _, _ in resultados)
    print(f"\nRevisión automática del paquete · Python {sys.version.split()[0]}\n")
    for nombre, estado_, detalle in resultados:
        print(f"{estado_:8} {nombre:<{ancho}}  {detalle}")
    fallos = sum(1 for _, e, _ in resultados if e == "FALLA")
    print(f"\n{len(resultados)} comprobaciones · {fallos} fallos · "
          f"{sum(1 for _, e, _ in resultados if e == 'OMITIDA')} omitidas")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
