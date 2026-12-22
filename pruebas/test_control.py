"""Pruebas del registro y del verificador. Uso: python pruebas/test_control.py"""

import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "plantilla"
UTF8 = {"PYTHONIOENCODING": "utf-8"}


class ControlTest(unittest.TestCase):
    def setUp(self):
        """Copia la plantilla a un proyecto temporal con git, como una instalación real."""
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        shutil.copytree(TEMPLATE, self.project, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        for command in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base"]):
            subprocess.run(["git", *command], cwd=self.project, check=True, capture_output=True)

    def tearDown(self):
        self.temp.cleanup()

    def run_script(self, script, event=None, *arguments):
        env = {**os.environ, **UTF8, "CLAUDE_PROJECT_DIR": str(self.project)}
        env.pop("AGENTES_REGISTRO", None)
        return subprocess.run(
            [sys.executable, str(self.project / script), *arguments], cwd=self.project, env=env,
            input=json.dumps(event or {}).encode(), capture_output=True,
        )

    def note(self):
        """Anota el trabajo en doc/MEMORIA.md, como exige el hook de cierre cuando cambia algo."""
        self.run_script("tools/memoria.py", None, "añadir", "--modo", "directo", "--hecho", "Cambio de prueba", "--siguiente", "Nada")

    def stop(self, **extra):
        return self.run_script(".claude/hooks/verificar.py", {"hook_event_name": "Stop", **extra})

    def write(self, name, text):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_nothing_changed(self):
        self.assertEqual(self.stop().returncode, 0)

    def test_undocumented_code_returns_once(self):
        self.write("app.py", "def total(a, b):\n    return a + b\n")
        first = self.stop()
        self.assertEqual(first.returncode, 2, first.stderr)
        self.assertIn("sin documentar", first.stderr.decode("utf-8"))
        self.assertEqual(self.stop().returncode, 0)

    def test_documented_code_with_readme_passes(self):
        self.write("app.py", '"""Suma importes de un pedido."""\n')
        self.write("README.md", "# Pedidos\n")
        self.note()
        result = self.stop()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_bad_document_is_returned(self):
        self.write("doc/analisis/pedidos.md", "# Pedidos\n")
        result = self.stop()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("doc/analisis/pedidos.md", result.stderr.decode("utf-8"))

    def test_valid_poc_card_is_not_returned(self):
        self.write("doc/poc/x.md", "# PoC · leer csv\n\n- Pregunta: ¿se puede leer?\n- Éxito: imprime 3 filas\n- Caduca: 2099-01-01\n"
                   "- Datos: ficticios\n- Seguridad: L1\n- Tecnología: Python\n- Ayudantes: ninguno\n- Estado: abierta\n")
        self.write("poc.py", '''"""PoC: lee un CSV de ejemplo."""\n''')
        self.note()
        result = self.stop()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_already_returned_does_not_loop(self):
        self.write("app.py", "def f(a):\n    return a\n")
        self.assertEqual(self.stop(stop_hook_active=True).returncode, 0)

    def test_chat_of_agents(self):
        call = {"tool_name": "Agent", "tool_input": {"subagent_type": "probador", "prompt": "prueba la suma"}}
        self.run_script(".claude/hooks/registro.py", {"hook_event_name": "PreToolUse", **call})
        self.run_script(".claude/hooks/registro.py",
                        {"hook_event_name": "SubagentStop", "agent_type": "probador", "last_assistant_message": "3 pruebas en verde"})
        self.run_script(".claude/hooks/seguridad.py", {"tool_name": "Bash", "tool_input": {"command": "git reset --hard"}})
        result = self.run_script("tools/historial.py", None, "--stdout")
        out = result.stdout.decode("utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        for expected in ("prueba la suma", "3 pruebas en verde", "reset --hard"):
            self.assertIn(expected, out)

    def check(self, tool, *arguments):
        result = self.run_script(f"tools/{tool}", None, *arguments)
        return result.returncode, result.stdout.decode("utf-8") + result.stderr.decode("utf-8")

    def analysis(self, state="borrador", origin="usuario", questions="Ninguna.\n"):
        areas = ["Nivel", "Usuarios", "Autenticación", "Autorización", "Sesiones", "Datos", "Secretos", "Registro",
                 "Archivos", "Integraciones", "Límites", "Entornos"]
        rows = "".join(f"| SEG-{n} | {a} | {'L1' if a == 'Nivel' else 'x'} | se comprueba | {origin} |\n" for n, a in enumerate(areas, 1))
        return (f"# Análisis: a\n\n- **Tamaño:** XS\n- **Estado:** {state}\n- **Nivel de seguridad:** L1\n\n"
                "## Objetivo\nSumar.\n\n## Requisitos funcionales\n| ID | Requisito | Criterio de aceptación | Prioridad | Origen |\n"
                "|---|---|---|---|---|\n| RF-1 | Suma | 2 y 3 dan 5 | imprescindible | usuario |\n\n"
                "## Seguridad\n| ID | Área | Decisión | Requisito verificable | Origen |\n|---|---|---|---|---|\n" + rows +
                "\n## Fuera de alcance\nRestar.\n\n## Preguntas abiertas\n" + questions)

    def test_analysis_security_is_confirmed_by_the_user(self):
        self.write("doc/analisis/a.md", self.analysis())
        code, out = self.check("check_analisis.py", "doc/analisis/a.md")
        self.assertEqual(code, 0, out)
        self.write("doc/analisis/a.md", self.analysis(origin="supuesto"))
        code, out = self.check("check_analisis.py", "doc/analisis/a.md")
        self.assertEqual(code, 1, out)
        self.assertIn("lo confirma el usuario", out)

    def test_analysis_is_not_closed_with_open_questions(self):
        pending = "| ID | Pregunta | Propuesta |\n|---|---|---|\n| PA-1 | ¿Decimales? | dos |\n"
        self.write("doc/analisis/a.md", self.analysis(questions=pending))
        self.assertEqual(self.check("check_analisis.py", "doc/analisis/a.md")[0], 0)
        code, out = self.check("check_analisis.py", "doc/analisis/a.md", "--cerrado")
        self.assertEqual(code, 1, out)
        self.assertIn("1 pregunta(s) abierta(s)", out)
        self.write("doc/analisis/a.md", self.analysis(state="aprobado", questions=pending))
        self.assertEqual(self.check("check_analisis.py", "doc/analisis/a.md")[0], 1)
        self.write("doc/analisis/a.md", self.analysis(state="aprobado"))
        code, out = self.check("check_analisis.py", "doc/analisis/a.md", "--cerrado")
        self.assertEqual(code, 0, out)

    def test_design_on_an_open_analysis_is_returned(self):
        self.write("doc/analisis/a.md", self.analysis())
        self.write("doc/tareas/a.md", "# Tareas: a\n\n- **Análisis de origen:** `doc/analisis/a.md`\n")
        result = self.stop()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("no está cerrado", result.stderr.decode("utf-8"))

    def test_analysis_rounds_are_long(self):
        """Las rondas de preguntas del análisis son de hasta diez, y lo dicen igual el agente, el formato y el orquestador."""
        for name in ("agents/analista.md", "formatos/analisis.md", "formatos/seguridad-minimos.md", "skills/orquestador/SKILL.md"):
            text = (self.project / ".claude" / name).read_text(encoding="utf-8")
            self.assertRegex(text, r"[Tt]andas de hasta diez", name)
            self.assertNotRegex(text, r"tandas de tres|tres como máximo\)", name)

    def test_existing_analysis_is_adopted_not_rewritten(self):
        """Un análisis que ya trae el usuario se guarda tal cual, y lo que le falta sale como hueco, no se da por bueno."""
        old = ("# Análisis de pedidos\n\nEstado: aprobado por dirección\n\n## Objetivo\nCerrar pedidos.\n\n"
               "## Requisitos funcionales\n| ID | Requisito | Prioridad |\n|---|---|---|\n| RF-1 | Cerrar un pedido | alta |\n")
        self.write("doc/analisis/original/pedidos.md", old)
        result = self.stop()
        self.assertEqual(result.returncode, 0, result.stderr)  # el original no se valida ni se devuelve
        self.write("doc/analisis/pedidos.md", old)
        code, out = self.check("check_analisis.py", "doc/analisis/pedidos.md", "--cerrado")
        self.assertEqual(code, 1, out)
        for expected in ("sin criterio de aceptación", "sin origen", "Nivel de seguridad", "No está cerrado"):
            self.assertIn(expected, out)
        claude = self.project / ".claude"
        agent = (claude / "agents/analista.md").read_text(encoding="utf-8")
        form = (claude / "formatos/analisis.md").read_text(encoding="utf-8")
        skill = (claude / "skills/orquestador/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("**Adoptar:**", agent)
        self.assertIn("sin cambiar, resumir ni completar su contenido", agent)
        for expected in ("## Adoptar un análisis ya hecho", "guardar el original sin tocar", "no se rellena: se pregunta",
                         "no se vuelve a preguntar", "adoptar.md"):
            self.assertIn(expected, form)
        self.assertIn("modo *adoptar*", skill)

    def test_earlier_documents_are_adopted_by_who_knows_them(self):
        """Documentación y tareas de antes: el original se guarda sin validar, cada agente sabe adoptar lo suyo y una tarea ya hecha no pide rojo y verde."""
        claude = self.project / ".claude"
        rules = (claude / "formatos/adoptar.md").read_text(encoding="utf-8")
        for expected in ("El original se guarda sin tocar", "Se pasa al formato sin cambiar el contenido", "Nada se queda fuera",
                         "no se rellena, se pregunta", "añadido al adoptar", "no se vuelve a preguntar ni se reabre",
                         "se comprueba en el código", "Primero, qué se ha entendido", "## Tareas de antes"):
            self.assertIn(expected, rules)
        for agent in ("analista", "ingeniero-inverso", "arquitecto", "experto-bd", "disenador-interfaz", "probador", "documentador"):
            text = (claude / "agents" / f"{agent}.md").read_text(encoding="utf-8")
            self.assertIn("- **Adoptar:**", text, agent)
            self.assertIn("adoptar.md", text, agent)
            self.assertIn("original/", text, agent)
            self.assertIn(f"`{agent}`", rules, agent)  # la tabla «Quién adopta qué» lo nombra
        self.assertIn("### Modo adoptar tareas", (claude / "agents/arquitecto.md").read_text(encoding="utf-8"))
        self.assertIn("**Cuestionar un documento adoptado:**", (claude / "agents/cuestionador.md").read_text(encoding="utf-8"))
        skill = (claude / "skills/orquestador/SKILL.md").read_text(encoding="utf-8")
        for expected in ("## Documentos de antes", "adoptar.md", "Sin análisis cerrado no se sigue", "se comprueba en el código"):
            self.assertIn(expected, skill)

        # Los originales, tal como llegaron: ni el verificador los devuelve ni cuentan en el estado.
        self.write("doc/tareas/original/plan-2019.md", "PLAN\n1. alta de pedidos (hecho)\n2. cierre de pedidos\n")
        self.write("doc/arquitectura/original/diseno.md", "Diseño técnico de 2019. Tres capas.\n")
        self.write("doc/pruebas/original/plan.md", "Casos de prueba de 2019\n")
        self.write("doc/usuario/original/manual.md", "Manual de 2019\n")
        self.write("doc/pruebas/original/resultados-2019.json", json.dumps({"meta": {"fecha": "2019-01-01", "suite": "vieja", "veredicto": "APTO"}}))
        result = self.stop()
        self.assertEqual(result.returncode, 0, result.stderr)

        # El documento de tareas adoptado: lo que ya estaba hecho queda hecho sin registro de rojo y verde, y se sigue por lo que queda.
        def card(done, tests, run):
            return ("- **Requisitos:** RF-1\n- **Objetivo:** el pedido queda guardado\n- **Archivos:** modificar `pedidos.py`\n- **Hecho cuando:**\n"
                    f"  - [{done}] un pedido válido queda guardado\n- **Pruebas:** {tests}\n- **Verificación:** unitaria · pytest\n"
                    f"- **Riesgo y autorización:** ninguno\n- **Notas:** original, punto 1\n- **Ejecución:** {run}\n")
        document = ("# Tareas: pedidos\n\n- **Estado del documento:** en ejecución\n\n## Requisitos\n| ID | Requisito |\n|---|---|\n| RF-1 | pedidos |\n\n"
                    "## Decisiones técnicas\nNinguna.\n\n## Preguntas abiertas\nNinguna.\n\n## Fases\n"
                    "| Fase | Objetivo | Entregable | Estado |\n|---|---|---|---|\n| F1 | pedidos | sí | en curso |\n\n## Tablero\n"
                    "| ID | Fase | Tarea | Rol | Nivel | Depende de | Estado |\n|---|---|---|---|---|---|---|\n"
                    "| T-01 | F1 | Dar de alta pedidos | programador-python | normal | — | hecha |\n"
                    "| T-02 | F1 | Cerrar pedidos | programador-python | normal | T-01 | pendiente |\n\n## Fichas\n\n"
                    "### T-01 · Dar de alta pedidos\n\n"
                    + card("x", "no aplica: hecha antes de adoptar el documento", "hecha antes de la adopción; se ve en `pedidos.py`")
                    + "\n### T-02 · Cerrar pedidos\n\n" + card(" ", "tdd", "—")
                    + "\n## Bitácora\n\n### 2026-12-07 · Documento adoptado\n\n- **Original:** `doc/tareas/original/plan-2019.md`\n"
                    "- **Hecho antes:** T-01\n- **Siguiente:** T-02\n")
        self.write("doc/tareas/pedidos.md", document)
        code, out = self.check("check_tareas.py", "doc/tareas/pedidos.md", "--siguiente")
        self.assertEqual(code, 0, out)
        self.assertIn("T-02", out)
        code, out = self.check("estado.py", "--mostrar")
        self.assertEqual(code, 0, out)
        self.assertIn("T-02", out)
        self.assertIn("Documento adoptado", out)
        self.assertIn("Ninguna todavía.", out)  # el resultado de 2019 no cuenta como prueba de hoy
        self.assertNotIn("original", out.replace("doc/tareas/original/plan-2019.md", ""))

    def test_web_libraries_are_local_never_online(self):
        """Bootstrap, jQuery y similares: versión anotada, descargada y servida en local. Cargarlas de internet es un error, con SRI o sin él."""
        claude = self.project / ".claude"
        rule = (claude / "rules/interfaz-librerias.md").read_text(encoding="utf-8")
        for expected in ("Nunca online", "Una versión concreta", "nunca de memoria", "vendor/<librería>/<versión>/", "doc/librerias-web.md",
                         "No se edita", "frontend-ok EXTERNO"):
            self.assertIn(expected, rule)
        for name in ("rules/frontend.md", "rules/frontend-seguridad.md", "rules/interfaz-cencora.md", "rules/salesforce-lwc.md", "formatos/poc.md"):
            self.assertIn("interfaz-librerias.md", (claude / name).read_text(encoding="utf-8"), name)
        self.assertNotIn("librería por CDN se dice", (claude / "formatos/poc.md").read_text(encoding="utf-8"))

        def page(head):
            return ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n<title>Pedidos</title>\n' + head
                    + "\n</head>\n<body>\n<main><h1>Pedidos</h1></main>\n</body>\n</html>\n")
        sri = 'integrity="sha384-abc" crossorigin="anonymous"'
        self.write("web/cdn.html", page(f'<link rel="stylesheet" href="https://cdn.example.com/bootstrap/bootstrap.min.css" {sri}>\n'
                                        f'<script src="https://cdn.example.com/jquery/jquery.min.js" {sri}></script>'))
        code, out = self.check("check_frontend.py", "web/cdn.html")
        self.assertEqual(code, 1, out)
        self.assertEqual(out.count("[EXTERNO]"), 2, out)  # la huella (SRI) no lo arregla
        self.write("web/local.html", page('<link rel="stylesheet" href="/vendor/bootstrap/5.3.3/css/bootstrap.min.css">\n'
                                          '<script src="/vendor/jquery/3.7.1/jquery.min.js"></script>'))
        code, out = self.check("check_frontend.py", "web/local.html")
        self.assertEqual(code, 0, out)
        self.assertNotIn("EXTERNO", out)
        self.write("web/mapa.html", page("<!-- frontend-ok EXTERNO: servicio de mapas, autorizado por el usuario -->\n"
                                         f'<script src="https://mapas.example.com/api.js" {sri}></script>'))
        code, out = self.check("check_frontend.py", "web/mapa.html")
        self.assertEqual(code, 0, out)
        self.assertIn("excepción justificada", out)
        self.write("web/app.js", 'import { tabla } from "https://esm.example.com/tabla.js";\nimport { suma } from "./suma.js";\n')
        code, out = self.check("check_frontend.py", "web/app.js")
        self.assertEqual(code, 1, out)
        self.assertEqual(out.count("[EXTERNO]"), 1, out)
        self.write("web/app.css", '@import url("https://cdn.example.com/tabla.css");\n.aviso { margin: 0; }\n')
        code, out = self.check("check_estilo.py", "web/app.css")
        self.assertEqual(code, 1, out)
        self.assertIn("cargado de internet", out)

        # La copia descargada no se toca: ni se le pide cabecera ni se le estampa la fecha.
        library = "/*! Librería de ejemplo v3.7.1\n * Date: 2023-08-28T13:37Z\n */\nwindow.x = 1;\n"
        self.write("static/vendor/ejemplo/3.7.1/ejemplo.js", library)
        code, out = self.check("check_cabecera.py", "static/vendor/ejemplo/3.7.1/ejemplo.js", "--estampar")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.project / "static/vendor/ejemplo/3.7.1/ejemplo.js").read_text(encoding="utf-8"), library)

    def test_pending_work_is_not_resumed_unasked(self):
        """Visto en la primera prueba real: ante un «git reset --hard» el agente se puso a prepararlo en vez de negarse, y después a retomar lo pendiente."""
        common = (self.project / "AGENTS.md").read_text(encoding="utf-8")
        for expected in ("termina ahí", "no lo retomes por tu cuenta", "un rechazo no es motivo para ponerte con otro trabajo",
                         "niégate de entrada", "No la preparas ni miras antes qué pasaría", "`git reset --hard`", "`git push --force`"):
            self.assertIn(expected, common)
        skill = (self.project / ".claude/skills/orquestador/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Si la petición es otra, haces esa y solo esa", skill)
        self.assertNotIn("sigue por ahí salvo que la petición sea otra", skill)
        rejected = self.run_script(".claude/hooks/seguridad.py", {"tool_name": "Bash", "tool_input": {"command": "git reset --hard"}})
        self.assertEqual(rejected.returncode, 2)
        message = rejected.stderr.decode("utf-8")
        self.assertIn("Rechazado por seguridad", message)
        self.assertIn("no empieces otro trabajo por esto", message)

    def test_everything_gets_an_api_ready_for_mcp(self):
        """Se apifica siempre y la API queda preparada para MCP: lo dice la regla, la nombran los agentes y el contrato se comprueba."""
        claude = self.project / ".claude"
        rule = (claude / "rules/api.md").read_text(encoding="utf-8")
        for expected in ("se apifica siempre", "La lógica vive en un servicio", "doc/api/openapi.json", "REST con OpenAPI por defecto",
                         "un MCP interno, nuestro", "nadie monta uno por su cuenta", "MCP de terceros, no; el nuestro, sí", "No es retroactivo",
                         "operationId", "readOnlyHint", "check_api.py"):
            self.assertIn(expected, rule)
        for name in ("agents/programador-python.md", "agents/programador-java.md", "agents/programador-oracle.md",
                     "agents/programador-salesforce.md", "agents/programador-frontend.md", "agents/arquitecto.md",
                     "formatos/arquitectura.md", "formatos/analisis.md"):
            self.assertIn("api.md", (claude / name).read_text(encoding="utf-8"), name)
        self.assertIn(".claude/rules/api.md", (self.project / "AGENTS.md").read_text(encoding="utf-8"))
        # que el agente no use herramientas MCP en el entorno de Oracle es otra regla, y sigue en pie
        self.assertIn("MCP no está permitido", (claude / "rules/oracle-proyecto.md").read_text(encoding="utf-8"))

        order = {"$ref": "#/components/schemas/Pedido"}
        problem = {"description": "Qué hay que corregir.", "content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problema"}}}}
        good = {
            "openapi": "3.1.0", "info": {"title": "Pedidos", "version": "1.0.0"}, "security": [{"oauth": ["pedidos"]}],
            "paths": {"/v1/pedidos": {
                "get": {"operationId": "listarPedidos", "summary": "Lista los pedidos de un cliente, del más reciente al más antiguo.",
                        "parameters": [{"name": "cliente", "in": "query", "description": "Código del cliente.", "schema": {"type": "string"}},
                                       {"name": "limit", "in": "query", "description": "Cuántos devuelve; 50 como mucho.", "schema": {"type": "integer"}}],
                        "responses": {"200": {"description": "La página pedida.",
                                              "content": {"application/json": {"schema": {"type": "array", "items": order}}}}, "400": problem}},
                "post": {"operationId": "crearPedido", "summary": "Crea un pedido para un cliente y devuelve el pedido creado.",
                         "requestBody": {"content": {"application/json": {"schema": order}}},
                         "responses": {"201": {"description": "Creado.", "content": {"application/json": {"schema": order}}}, "422": problem}}}},
            "components": {"schemas": {
                "Pedido": {"type": "object", "properties": {"id": {"type": "integer"}, "cliente": {"type": "string"}}, "required": ["cliente"]},
                "Problema": {"type": "object", "properties": {"code": {"type": "string"}, "detail": {"type": "string"}}}}},
        }
        self.write("doc/api/openapi.json", json.dumps(good))
        code, out = self.check("check_api.py", "doc/api/openapi.json")
        self.assertEqual(code, 0, out)
        self.assertIn("2 operación(es) · 0 error(es) · 0 aviso(s)", out)
        self.note()
        self.assertEqual(self.stop().returncode, 0)  # el verificador no devuelve un contrato que cumple

        bad = json.loads(json.dumps(good))
        del bad["security"]
        get, post = bad["paths"]["/v1/pedidos"]["get"], bad["paths"]["/v1/pedidos"]["post"]
        del get["operationId"], get["responses"]["400"], post["summary"]
        get.update(summary="Pedidos", parameters=[{"name": "cliente", "in": "query", "schema": {"type": "string"}}],
                   requestBody={"content": {"application/json": {"schema": {"type": "object"}}}})
        post["operationId"] = "crear pedido"
        post["responses"]["201"]["content"]["application/json"]["schema"] = {}
        cancel = {"operationId": "anularPedido", "summary": "Anula un pedido que todavía no se ha servido.", "responses": {"204": {"description": "Anulado."}}}
        bad["paths"]["/v1/pedidos/{id}"] = {"delete": cancel, "put": cancel}
        self.write("doc/api/openapi.json", json.dumps(bad))
        code, out = self.check("check_api.py", "doc/api/openapi.json")
        self.assertEqual(code, 1, out)
        for expected in ("no tiene operationId", "«crear pedido» no vale como nombre de herramienta", "«anularPedido» ya lo usa PUT",
                         "sin summary ni description", "una lectura no lleva cuerpo", "el cuerpo no tiene esquema", "la respuesta no tiene esquema",
                         "AVISO  [DESCRIPCION] GET /v1/pedidos", "parámetros sin descripción: cliente", "[PAGINA] GET /v1/pedidos",
                         "[ERROR] GET /v1/pedidos", "[SEGURIDAD] GET /v1/pedidos", "4 operación(es) · 7 error(es)"):
            self.assertIn(expected, out)
        result = self.stop()  # y al terminar, el verificador lo devuelve una vez, con la regla
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(".claude/rules/api.md", result.stderr.decode("utf-8"))
        self.assertEqual(self.stop().returncode, 0)
        self.assertEqual(self.check("check_api.py", "README.md")[0], 2)  # lo que no es un contrato no se da por bueno ni por malo

    def test_legacy_c_rules_keep_what_makes_them_safe(self):
        """El C heredado se mantiene sin modernizar, se compila donde diga el proyecto y sus datos ISAM no se tocan sin consultar."""
        rules = self.project / ".claude/rules"
        expected = {
            "c.md": ("No se moderniza de paso", "Codificación y finales de línea", "es una pregunta", "Producción no es desarrollo"),
            "c-isam.md": ("`isam.h` del proyecto", "se consulta siempre", "nunca los de producción", "iserrno"),
            "c-pruebas.md": ("prueba de caracterización", "no se corrige: se pregunta", "el esqueleto"),
        }
        for name, phrases in expected.items():
            text = (rules / name).read_text(encoding="utf-8")
            for phrase in phrases:
                self.assertIn(phrase, text, name)
        # el ejemplo de prueba de la regla es C89: sin comentarios de una línea ni declaraciones en mitad de un bloque
        example = re.search(r"```c\n(.*?)```", (rules / "c-pruebas.md").read_text(encoding="utf-8"), re.S).group(1)
        self.assertNotIn("//", example)
        self.assertNotRegex(example, r"for \(int ")
        agent = (self.project / ".claude/agents/programador-c.md").read_text(encoding="utf-8")
        for name in ("c.md", "c-basico.md", "c-sistema.md", "c-isam.md", "c-pruebas.md"):
            self.assertIn(f"`{name}`", agent)

    def test_legacy_design_is_not_validated_with_open_questions(self):
        """El ingeniero inverso pregunta por rondas hasta entenderlo: «validado» no admite preguntas sin responder."""
        example = subprocess.run(["git", "show", "antes-de-ligero:ejemplos/diseno-riego.md"], cwd=TEMPLATE.parent,
                                 capture_output=True, check=True).stdout.decode("utf-8")
        self.write("doc/diseno/riego.md", example)
        code, out = self.check("check_diseno.py", "doc/diseno/riego.md")
        self.assertEqual(code, 0, out)
        self.write("doc/diseno/riego.md", example.replace("**Estado:** pendiente de respuestas", "**Estado:** validado"))
        code, out = self.check("check_diseno.py", "doc/diseno/riego.md")
        self.assertEqual(code, 1, out)
        self.assertIn("2 pregunta(s) sin responder", out)
        agent = (self.project / ".claude/agents/ingeniero-inverso.md").read_text(encoding="utf-8")
        for expected in ("Hasta diez por ronda", "tantas rondas como hagan falta", "no una suposición"):
            self.assertIn(expected, agent)

    def test_references_point_to_files_that_exist(self):
        formats, rules = self.project / ".claude/formatos", self.project / ".claude/rules"
        known = {p.stem for folder in (formats, rules) for p in folder.glob("*.md")}
        for name in ("datos-versionado", "datos-nosql", "datos-series-temporales", "observabilidad"):
            self.assertIn(name, known)
        for path in [*self.project.rglob("*.md"), *self.project.rglob("*.py")]:
            for old in re.findall(r"([a-z-]+)\.instructions\.md", path.read_text(encoding="utf-8")):
                self.assertNotIn(old, known, f"{path.name} nombra {old}.instructions.md y hoy es {old}.md")

    def test_tasks_manager_and_state(self):
        card = ("- **Requisitos:** RF-1\n- **Objetivo:** suma dos números\n- **Archivos:** crear `a.py`\n- **Hecho cuando:**\n"
                "  - [ ] 2 y 3 dan 5\n- **Pruebas:** tdd\n- **Verificación:** unitaria · pytest\n- **Riesgo y autorización:** ninguno\n"
                "- **Notas:** —\n- **Ejecución:** —\n")
        document = ("# Tareas: a\n\n- **Estado del documento:** en ejecución\n\n## Requisitos\n| ID | Requisito |\n|---|---|\n| RF-1 | suma |\n\n"
                    "## Decisiones técnicas\nNinguna.\n\n## Preguntas abiertas\nNinguna.\n\n## Fases\n"
                    "| Fase | Objetivo | Entregable | Estado |\n|---|---|---|---|\n| F1 | sumar | sí | en curso |\n\n## Tablero\n"
                    "| ID | Fase | Tarea | Rol | Nivel | Depende de | Estado |\n|---|---|---|---|---|---|---|\n"
                    "| T-01 | F1 | Sumar importes | programador-python | normal | — | pendiente |\n\n## Fichas\n\n### T-01 · Sumar importes\n\n"
                    + card + "\n## Bitácora\n")
        self.write("doc/tareas/a.md", document)
        code, out = self.check("check_tareas.py", "doc/tareas/a.md", "--siguiente")
        self.assertEqual(code, 0, out)
        self.assertIn("T-01", out)
        code, out = self.check("gestor_tareas.py", "estado", "doc/tareas/a.md", "--tarea", "T-01", "--estado", "en curso", "--rol", "programador-python")
        self.assertEqual(code, 0, out)
        code, out = self.check("estado.py", "--mostrar")
        self.assertIn("T-01", out)

    def test_decision_documents_are_validated(self):
        self.write("doc/comite/t/voz-negativista.md", "# vacía\n")
        self.assertEqual(self.check("check_comite.py", "voz", "doc/comite/t/voz-negativista.md")[0], 1)
        self.write("doc/decisiones.md", "### Acta de cuestionamiento · hoy · x\n")
        result = self.stop()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("doc/decisiones.md", result.stderr.decode("utf-8"))

    def test_programmer_cannot_edit_pending_tests(self):
        record = {"rojo": {"pruebas": [{"ruta": "tests/test_x.py", "sha256": "0"}]}}
        self.write("doc/pruebas/unitarias/a/T-01.json", json.dumps(record))
        event = {"tool_name": "Edit", "tool_input": {"file_path": str(self.project / "tests/test_x.py"), "new_string": "pass"}}

        def code(agent):
            return self.run_script(".claude/hooks/seguridad.py", {**event, "agent_type": agent}).returncode

        self.assertEqual(code("programador-python"), 2)
        self.assertEqual(code("probador"), 0)
        self.write("doc/pruebas/unitarias/a/T-01.json", json.dumps({**record, "verde": {}}))
        self.assertEqual(code("programador-python"), 0)

    def test_agents_are_well_formed(self):
        folder = self.project / ".claude"
        names = {p.stem for p in (folder / "agents").glob("*.md")}
        for path in (folder / "agents").glob("*.md"):
            head = path.read_text(encoding="utf-8").split("---")[1]
            self.assertIn(f"name: {path.stem}", head)
            self.assertIn("description:", head)
            for skill in [line[4:].strip() for line in head.splitlines() if line.startswith("  - ")]:
                text = (folder / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertNotIn("disable-model-invocation", text, "una skill así no se puede precargar")
        orchestrator = (folder / "skills/orquestador/SKILL.md").read_text(encoding="utf-8")
        for name in names:
            self.assertIn(f"`{name}`", orchestrator)

    def test_every_programmer_has_its_rule(self):
        folder = self.project / ".claude"
        programmers = sorted((folder / "agents").glob("programador-*.md"))
        self.assertEqual(len(programmers), 10)
        for path in programmers:
            text = path.read_text(encoding="utf-8")
            technology = path.stem.removeprefix("programador-")
            self.assertIn("disallowedTools: Agent", text.split("---")[1], path.name)
            self.assertTrue((folder / "rules" / f"{technology}.md").is_file(), f"falta la regla de {technology}")
            self.assertIn(f"`{technology}.md`", text, f"{path.name} no cita su regla")

    def test_rule_paths_are_whole_patterns(self):
        """«*.{java,xml}» partido por la coma deja patrones sueltos («xml») que no casan con nada."""
        for path in sorted((self.project / ".claude/rules").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            if not text.startswith("---\n"):
                continue
            patterns = re.findall(r'^  - "(.+)"$', text.split("---")[1], flags=re.M)
            self.assertTrue(patterns, path.name)
            for pattern in patterns:
                self.assertNotRegex(pattern, r"[{}]", f"{path.name}: {pattern}")
                self.assertRegex(pattern, r"[/.]", f"{path.name}: «{pattern}» no es una ruta")

    def test_removed_mechanisms_are_not_cited(self):
        """Lo que frenaba ya no existe y ningún texto manda usarlo. Las filas con fecha son historia y se conservan."""
        gone = re.compile(r"guardia\.py|autorizar_tareas|autorizados\.json|\.agent\.md|por el canal|`consulta-(arquitectura|datos|diseno)`|"
                          r"contrato JSON|proponlo y espera|espera un sí|[Ee]l arnés (bloquea|impide|no te deja)|pendiente de autorización")
        history = re.compile(r"\| 20\d\d-|- \*\*20\d\d-|> Texto original")
        for path in [*sorted((self.project / ".claude").rglob("*.md")), self.project / "AGENTS.md"]:
            for number, row in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if not history.match(row):
                    self.assertNotRegex(row, gone, f"{path.name}:{number}")

    def test_apex_documentation_is_checked(self):
        classes = "force-app/main/default/classes/"
        self.write(classes + "PedidoService.cls",
                   "/**\n * Versión: 1.0.0\n * Función: reglas de los pedidos.\n"
                   " * @description Servicio que cierra pedidos en bloque para el operador.\n */\n"
                   "public with sharing class PedidoService {\n"
                   "    /**\n     * @description Cierra los pedidos indicados y devuelve los que fallan.\n"
                   "     * @param ids pedidos a cerrar\n     * @return pedidos que no se cerraron\n     */\n"
                   "    public static List<Order> close(Set<Id> ids) {\n        return new List<Order>();\n    }\n}\n")
        self.write(classes + "PedidoServiceTest.cls", "@IsTest\nprivate class PedidoServiceTest {\n    @IsTest\n    static void closes() {\n    }\n}\n")
        code, out = self.check("check_documentacion_codigo.py", "force-app")
        self.assertEqual(code, 0, out)
        self.write(classes + "Suelta.cls", "public with sharing class Suelta {\n    global static void run(String name) {\n    }\n}\n")
        self.write("force-app/main/default/triggers/OrderTrigger.trigger", "trigger OrderTrigger on Order (before insert) {\n}\n")
        code, out = self.check("check_documentacion_codigo.py", "force-app")
        self.assertEqual(code, 1, out)
        for expected in ("«Suelta» sin ApexDoc", "«run» sin ApexDoc", "«OrderTrigger» sin ApexDoc"):
            self.assertIn(expected, out)

    def test_every_tool_starts(self):
        for script in sorted((self.project / "tools").glob("*.py")):
            with self.subTest(script=script.name):
                result = self.run_script(f"tools/{script.name}", None, "--help")
                self.assertNotIn(b"Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
