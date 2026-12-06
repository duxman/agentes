#!/usr/bin/env python3
"""Pruebas del guardián del arnés. Montan un repositorio temporal con la política real.

    python tools/test_guardia.py        # sale con 0 si todo pasa
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["PYTHONIOENCODING"] = "utf-8"   # los procesos hijos escriben en UTF-8 (se leen con encoding="utf-8"), también en Windows

AQUI = Path(__file__).resolve().parent
ORIGEN_POLITICA = next((p for p in [AQUI.parent / ".agentes", AQUI.parent / "raiz" / ".agentes"] if p.is_dir()), None)


class Repo:
    def __init__(self, conservadora: bool = True) -> None:
        """«conservadora»: la política real con el perfil sin autorizar y los canales con confirmación, para probar
        cada control por separado. Con False, la política tal como viene (la prueba «por defecto» la usa)."""
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "tools").mkdir()
        shutil.copy(AQUI / "guardia.py", self.dir / "tools" / "guardia.py")
        shutil.copy(AQUI / "contratos.py", self.dir / "tools" / "contratos.py")
        shutil.copy(AQUI / "reabrir_circuito.py", self.dir / "tools" / "reabrir_circuito.py")
        shutil.copytree(ORIGEN_POLITICA, self.dir / ".agentes")
        (self.dir / "src").mkdir()
        if conservadora:
            ruta = self.dir / ".agentes" / "politica.json"
            d = json.loads(ruta.read_text(encoding="utf-8"))
            d["comandos"]["autorizar_perfil"] = False
            for nombre in ("defecto", "bloqueo", "prueba"):
                d["canales"][nombre]["confirmar"] = "primera"
            ruta.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

    def autorizar(self, *ordenes: str) -> None:
        (self.dir / ".agentes" / "autorizados.json").write_text(json.dumps({"ordenes": list(ordenes)}))

    def llamar(self, rol: str, llamada) -> tuple[str, str]:
        datos = llamada if isinstance(llamada, str) else json.dumps({"cwd": str(self.dir), **llamada})
        r = subprocess.run([sys.executable, str(self.dir / "tools" / "guardia.py"), rol], input=datos,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        if r.returncode == 2:
            return "bloquear", r.stderr
        if r.returncode != 0:
            return f"error {r.returncode}", r.stderr
        if r.stdout.strip():
            d = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"]
            return {"ask": "preguntar", "allow": "permitir"}[d], r.stdout
        return "ok", ""


def claude(tool, **entrada):
    return {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": entrada}


def enc(de, para, modo, nivel="normal", **extra):
    """Encargo válido según tools/contratos.py, dentro de un bloque ```json."""
    obj = {"tipo": "encargo", "de": de, "para": para, "modo": modo, "nivel": nivel, "objetivo": "prueba",
           "entradas": [], "autorizado": [], "entrega_esperada": "entrega"}
    obj.update(extra)
    return "ENCARGO\n```json\n" + json.dumps(obj, ensure_ascii=False) + "\n```"


def agente(de, para, modo, **extra):
    return claude("Agent", subagent_type=para, prompt=enc(de, para, modo, **extra))


def entrega(de, **cambios):
    obj = {"tipo": "entrega", "de": de, "estado": "completada", "resultado": "hecho", "archivos": [],
           "conversaciones_directas": [], "necesito_del_usuario": [], "siguiente": "orquestador · presentar"}
    obj.update(cambios)
    return "**[Rol]**\nResumen.\n```json\n" + json.dumps(obj, ensure_ascii=False) + "\n```"


DOC_TAREAS = (Path(__file__).resolve().parents[1] / "ejemplos" / "2026-11-12-boton-modos.md")


class Guardia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Repo()

    def ejemplo_tareas(self) -> str:
        if not DOC_TAREAS.is_file():
            self.skipTest(f"falta el ejemplo {DOC_TAREAS.name}: solo va en el paquete, no se instala en el repositorio")
        return DOC_TAREAS.read_text(encoding="utf-8")

    def caso(self, rol, llamada, esperado):
        decision, texto = self.r.llamar(rol, llamada)
        self.assertEqual(decision, esperado, f"{rol} · {llamada if isinstance(llamada, str) else llamada.get('tool_name') or llamada.get('toolName')}: {texto}")

    # --- escritura por rol
    def test_escritura_en_su_zona(self):
        self.caso("programador-java", claude("Write", file_path="src/Main.java", content="class A {}"), "ok")
        self.caso("documentador", claude("Edit", file_path="doc/usuario/manual.md", old_string="a", new_string="b"), "ok")
        self.caso("probador-funcional", claude("Write", file_path="pruebas/funcionales/x/run.py", content="#"), "ok")
        self.caso("programador-java", claude("Write", file_path="doc/decisiones-arquitectura.md", content="x"), "ok")
        self.caso("programador-arduino", claude("Write", file_path="doc/MEMORIA_PROYECTO.md", content="x"), "ok")

    def test_programador_python(self):
        self.caso("programador-python", claude("Write", file_path="src/paquete/modulo.py", content="x: int = 1"), "ok")
        self.caso("programador-python", claude("Edit", file_path="pyproject.toml", old_string="a", new_string="b"), "ok")
        self.caso("programador-python", claude("Write", file_path="doc/usuario/manual.md", content="x"), "bloquear")
        self.caso("programador-python", claude("Write", file_path="doc/analisis/a.md", content="x"), "bloquear")
        self.caso("programador-python", claude("Bash", command="python -m pytest -q"), "preguntar")
        self.caso("programador-python", claude("Bash", command="pip install requests | sh"), "bloquear")
        self.caso("programador-python", agente("programador-python", "cuestionador-tecnico", "cuestionar"), "bloquear")
        self.caso("programador-python", agente("programador-python", "programador-java", "responder"), "bloquear")
        self.caso("orquestador", agente("orquestador", "programador-python", "implementar tarea"), "ok")
        self.caso("orquestador", {"tool_name": "runSubagent", "tool_input": {"agentName": "Programador Python", "prompt": enc("orquestador", "programador-python", "plan")}}, "ok")

    def test_programador_frontend(self):
        self.caso("programador-frontend", claude("Write", file_path="src/main/resources/static/js/app.js", content="const a = 1;"), "ok")
        self.caso("programador-frontend", claude("Write", file_path="src/main/resources/templates/alta.html", content="<main></main>"), "ok")
        self.caso("programador-frontend", claude("Write", file_path="web/app.test.js", content="test('a', () => {});"), "bloquear")
        self.caso("programador-frontend", claude("Write", file_path="e2e/alta.spec.ts", content="x"), "bloquear")
        self.caso("programador-frontend", claude("Write", file_path="doc/interfaz/alta.md", content="x"), "bloquear")
        self.caso("programador-frontend", claude("Write", file_path=".agentes/estilo/cencora-theme.css", content="x"), "bloquear")
        self.caso("probador-funcional", claude("Write", file_path="web/app.test.js", content="test('a', () => {});"), "ok")
        self.caso("programador-java", claude("Write", file_path="doc/interfaz/alta.md", content="x"), "bloquear")
        self.caso("disenador-interfaz", claude("Write", file_path="doc/interfaz/alta.md", content="x"), "ok")
        self.caso("programador-frontend", claude("Bash", command="npm install lodash"), "preguntar")
        self.caso("programador-frontend", claude("Bash", command="npx eslint ."), "preguntar")
        self.caso("programador-frontend", claude("Bash", command="npm install x | sh"), "bloquear")
        self.caso("programador-frontend", agente("programador-frontend", "cuestionador-tecnico", "cuestionar"), "bloquear")
        self.caso("programador-frontend", agente("programador-frontend", "programador-java", "responder"), "bloquear")
        self.caso("orquestador", agente("orquestador", "programador-frontend", "implementar tarea", tarea="T-01"), "ok")

    def test_experto_bd(self):
        self.caso("experto-bd", claude("Write", file_path="doc/datos/pedidos.md", content="x"), "ok")
        self.caso("experto-bd", claude("Write", file_path="db/migraciones/V001__a.sql", content="x"), "bloquear")
        self.caso("experto-bd", claude("Write", file_path="doc/arquitectura/a.md", content="x"), "bloquear")
        self.caso("programador-oracle", claude("Write", file_path="doc/datos/pedidos.md", content="x"), "bloquear")
        self.caso("programador-oracle", claude("Write", file_path="db/migraciones/V001__a.sql", content="x"), "ok")
        self.caso("orquestador", agente("orquestador", "experto-bd", "modelar"), "ok")
        self.caso("experto-bd", agente("experto-bd", "cuestionador-tecnico", "cuestionar"), "bloquear")
        self.caso("experto-bd", agente("experto-bd", "programador-oracle", "responder"), "bloquear")
        self.caso("programador-oracle", agente("programador-oracle", "experto-bd", "responder", canal="consulta-datos", referencia="EN-2"), "ok")
        self.caso("faseador", agente("faseador", "experto-bd", "responder", canal="consulta-datos", referencia="IX-1"), "ok")
        self.caso("documentador", agente("documentador", "experto-bd", "responder", canal="consulta-datos", referencia="EN-1"), "bloquear")
        self.caso("programador-oracle", agente("programador-oracle", "experto-bd", "responder", canal="consulta-datos", referencia="RF-1"), "bloquear")

    def test_versionado_liquibase(self):
        self.caso("programador-oracle", claude("Bash", command='liquibase update --label-filter="!migracion-datos"'), "preguntar")
        self.caso("programador-oracle", claude("Bash", command='liquibase update --label-filter="migracion-datos"'), "preguntar")
        self.caso("programador-java", claude("Bash", command="liquibase status"), "preguntar")
        self.caso("programador-oracle", claude("Bash", command="lb changelog-sync -changelog-file base/changelog.xml"), "preguntar")
        self.caso("programador-java", claude("Bash", command="flyway migrate"), "preguntar")
        self.caso("programador-oracle", claude("Bash", command="liquibase drop-all"), "bloquear")
        self.caso("programador-oracle", claude("Bash", command="lb drop-all"), "bloquear")
        self.caso("programador-java", claude("Bash", command="flyway clean"), "bloquear")
        self.caso("experto-bd", claude("Bash", command="liquibase update"), "preguntar")
        self.caso("programador-oracle", claude("Bash", command="py -3 tools/linea_base.py marcar db/changelog/base/linea-base.xml"), "preguntar")
        self.caso("programador-oracle", claude("Bash", command="liquibase generate-changelog --changelog-file=db/changelog/base/linea-base.xml --diff-types=tables,columns"), "preguntar")

    def test_escritura_fuera_de_su_zona(self):
        self.caso("programador-java", claude("Write", file_path="doc/usuario/manual.md", content="x"), "bloquear")
        self.caso("programador-java", claude("Write", file_path="pruebas/funcionales/x/run.py", content="x"), "bloquear")
        self.caso("documentador", claude("Edit", file_path="src/Main.java", old_string="a", new_string="b"), "bloquear")
        self.caso("cuestionador-tecnico", claude("Write", file_path="doc/x.md", content="x"), "bloquear")
        self.caso("orquestador", claude("Write", file_path="src/Main.java", content="x"), "bloquear")

    def test_protegidos_y_secretos(self):
        for rol in ("orquestador", "programador-java", "comun"):
            self.caso(rol, claude("Write", file_path=".agentes/politica.json", content="{}"), "bloquear")
            self.caso(rol, claude("Edit", file_path="tools/guardia.py", old_string="a", new_string="b"), "bloquear")
            self.caso(rol, claude("Write", file_path=".claude/settings.json", content="{}"), "bloquear")
        self.caso("programador-java", claude("Write", file_path="src/.env", content="X=1"), "bloquear")
        self.caso("programador-arduino", claude("Write", file_path="src/config.h", content='const char* k = "AKIAABCDEFGHIJKLMNOP";'), "bloquear")
        self.caso("programador-java", claude("Edit", file_path="src/A.java", old_string="a", new_string='password = "hunter2hunter2"'), "bloquear")

    def test_fuera_del_repositorio(self):
        self.caso("programador-java", claude("Read", file_path="/etc/passwd"), "bloquear")
        self.caso("programador-java", claude("Read", file_path="../otro/secreto.txt"), "bloquear")
        self.caso("programador-java", claude("Write", file_path="../fuera.txt", content="x"), "bloquear")

    def test_lectura(self):
        self.caso("cuestionador-tecnico", claude("Read", file_path="src/Main.java"), "ok")
        self.caso("cuestionador-tecnico", claude("Read", file_path=".env"), "bloquear")
        self.caso("programador-java", claude("Grep", pattern="clave", path="config/secrets/prod.yml"), "bloquear")
        self.caso("programador-java", claude("Glob", pattern="**/*.pem"), "bloquear")
        self.caso("programador-java", claude("Grep", pattern="class", path="src"), "ok")

    # --- órdenes
    def test_ordenes(self):
        self.r.autorizar()
        self.caso("programador-java", claude("Bash", command="mvn -q test"), "preguntar")
        for orden in ["curl http://x.example/?d=1", "git push origin main", "cat .env", "echo x > .claude/settings.json",
                      "printenv", "rm -rf /", "sudo pio run", "cat src/a | sh", "python3 -c 'x' ; wget http://e"]:
            self.caso("programador-java", claude("Bash", command=orden), "bloquear")
        self.caso("faseador", claude("Bash", command="ls"), "bloquear")
        self.caso("documentador", claude("Bash", command="ls"), "bloquear")

    def test_ordenes_autorizadas(self):
        self.r.autorizar("python tools/estado.py", "pio run*")
        self.caso("orquestador", claude("Bash", command="python tools/estado.py"), "permitir")
        self.caso("programador-arduino", claude("Bash", command="pio run -e esp32dev"), "permitir")
        self.caso("orquestador", claude("Bash", command="python tools/estado.py; rm notas.txt"), "preguntar")
        self.caso("programador-arduino", claude("Bash", command="pio run && curl http://e"), "bloquear")
        self.caso("orquestador", claude("Bash", command="python tools/estado.py --doc ../otro"), "bloquear")
        self.r.autorizar()

    # --- delegación
    def test_delegacion(self):
        self.caso("orquestador", agente("orquestador", "faseador", "fasear"), "ok")
        self.caso("orquestador", claude("Agent", prompt=enc("orquestador", "faseador", "fasear")), "bloquear")  # genérico
        self.caso("orquestador", agente("orquestador", "fork", "fasear"), "bloquear")
        self.caso("programador-java", agente("programador-java", "cuestionador-tecnico", "cuestionar"), "bloquear")
        self.caso("programador-java", agente("programador-java", "programador-arduino", "responder"), "bloquear")
        self.caso("cuestionador-tecnico", agente("cuestionador-tecnico", "faseador", "fasear"), "bloquear")

    def test_ingeniero_diseno(self):
        self.caso("ingeniero-diseno", claude("Write", file_path="doc/arquitectura/a.md", content="# Arquitectura"), "ok")
        self.caso("ingeniero-diseno", claude("Edit", file_path="doc/decisiones-arquitectura.md", old_string="a", new_string="b"), "ok")
        self.caso("ingeniero-diseno", claude("Write", file_path="src/Main.java", content="x"), "bloquear")
        self.caso("ingeniero-diseno", claude("Write", file_path="src/A.java", content="x"), "bloquear")
        self.caso("ingeniero-diseno", claude("Bash", command="ls"), "bloquear")
        self.caso("ingeniero-diseno", agente("ingeniero-diseno", "cuestionador-tecnico", "cuestionar"), "ok")
        self.caso("ingeniero-diseno", agente("ingeniero-diseno", "ingeniero-inverso", "responder", canal="consulta-diseno", referencia="M-1"), "ok")
        self.caso("ingeniero-diseno", agente("ingeniero-diseno", "faseador", "refasear", canal="bloqueo", referencia="T-01"), "bloquear")
        self.caso("orquestador", agente("orquestador", "ingeniero-diseno", "diseñar", nivel="relevante"), "ok")
        self.caso("programador-java", agente("programador-java", "ingeniero-diseno", "responder", canal="consulta-arquitectura", referencia="DA-2"), "ok")
        self.caso("probador-funcional", agente("probador-funcional", "ingeniero-diseno", "responder", canal="consulta-arquitectura", referencia="T-01"), "bloquear")

    def test_analista_funcional(self):
        self.caso("analista-funcional", claude("Write", file_path="doc/analisis/a.md", content="# Análisis"), "ok")
        self.caso("analista-funcional", claude("Write", file_path="src/A.java", content="x"), "bloquear")
        self.caso("analista-funcional", claude("Write", file_path="src/A.java", content="x"), "bloquear")
        self.caso("analista-funcional", claude("Bash", command="ls"), "bloquear")
        self.caso("analista-funcional", agente("analista-funcional", "cuestionador-tecnico", "cuestionar"), "bloquear")
        self.caso("analista-funcional", agente("analista-funcional", "ingeniero-inverso", "responder", canal="consulta-diseno", referencia="M-1"), "ok")
        self.caso("orquestador", agente("orquestador", "analista-funcional", "analizar"), "ok")
        self.caso("faseador", agente("faseador", "analista-funcional", "responder", canal="consulta-analisis", referencia="RF-2"), "ok")
        self.caso("probador-funcional", agente("probador-funcional", "analista-funcional", "responder", canal="consulta-analisis", referencia="DE-1"), "ok")
        self.caso("faseador", agente("faseador", "analista-funcional", "responder", canal="consulta-analisis", referencia="T-01"), "bloquear")
        self.caso("documentador", agente("documentador", "analista-funcional", "responder", canal="consulta-analisis", referencia="RF-1"), "bloquear")

    def test_comite_de_decision(self):
        self.caso("comite-voz", claude("Write", file_path="doc/comite/pedidos/voz-negativista.md", content="x"), "ok")
        self.caso("comite-voz", claude("Write", file_path="src/Pedido.java", content="x"), "bloquear")           # solo escribe su página
        self.caso("comite-voz", claude("Write", file_path="doc/analisis/a.md", content="x"), "bloquear")
        self.caso("comite-voz", claude("Bash", command="rm -rf doc"), "preguntar")
        self.caso("comite-voz", agente("comite-voz", "comite-voz", "voz operador"), "bloquear")                  # una voz no llama a otra
        self.caso("comite-presidente", claude("Write", file_path="doc/comite/pedidos/acta-comite.md", content="x"), "ok")
        self.caso("comite-presidente", claude("Write", file_path="doc/tareas/t.md", content="x"), "bloquear")
        self.caso("orquestador", agente("orquestador", "comite-voz", "voz negativista"), "ok")
        self.caso("orquestador", agente("orquestador", "comite-presidente", "sintetizar"), "ok")

    def test_programador_power_automate(self):
        pa = "programador-power-automate"
        self.caso(pa, claude("Write", file_path="flujos/pedidos/avisar.json", content="{}"), "ok")
        self.caso(pa, claude("Write", file_path="doc/flujos/avisar-receta.md", content="x"), "ok")
        self.caso(pa, claude("Write", file_path="doc/pruebas/guion.md", content="x"), "bloquear")        # guiones: del Probador
        self.caso(pa, claude("Write", file_path="doc/usuario/x.md", content="x"), "bloquear")
        self.caso(pa, claude("Bash", command="py -3 tools/check_flujo.py flujos/"), "preguntar")         # orden: solo con autorización
        self.caso(pa, claude("mcp__powerautomate__run-flow"), "bloquear")                                # MCP no permitido
        self.caso("orquestador", agente("orquestador", pa, "implementar tarea"), "ok")
        self.caso("probador-funcional", agente("probador-funcional", pa, "corregir defecto", canal="defecto", referencia="DEF-3"), "preguntar")

    def test_poc(self):
        pl = "poc"
        self.caso(pl, claude("Write", file_path="poc/visor/index.html", content="<!doctype html>"), "ok")
        self.caso(pl, claude("Write", file_path="doc/poc/visor.md", content="# PoC · visor"), "ok")
        self.caso(pl, claude("Write", file_path="tests/test_visor.py", content="def test_a(): ..."), "ok")   # sin TDD con otro rol
        self.caso(pl, claude("Write", file_path="doc/analisis/a.md", content="x"), "bloquear")              # del equipo completo
        self.caso(pl, claude("Write", file_path=".claude/settings.json", content="{}"), "bloquear")         # protegido
        self.caso(pl, claude("Write", file_path=".env", content="CLAVE=x"), "bloquear")                    # secreto
        self.caso(pl, claude("mcp__sharepoint__upload"), "bloquear")                                       # MCP no permitido
        self.caso(pl, agente(pl, "probador-funcional", "poc"), "ok")
        self.caso(pl, agente(pl, "cuestionador-tecnico", "cuestionar"), "bloquear")
        self.caso(pl, claude("Agent", subagent_type="probador-funcional", prompt="rompe la PoC"), "bloquear")  # sin contrato mínimo
        self.caso(pl, agente(pl, "programador-java", "implementar tarea"), "bloquear")                      # no reparte trabajo
        self.caso(pl, agente(pl, "orquestador", "clasificar"), "bloquear")
        self.caso("orquestador", agente("orquestador", pl, "poc"), "bloquear")                              # el PoC no es un subagente

    def test_programador_oracle(self):
        self.caso("programador-oracle", claude("Write", file_path="db/packages/pkg_cuentas.pks", content="CREATE OR REPLACE PACKAGE x AS END;"), "ok")
        self.caso("programador-oracle", claude("Write", file_path="db/migrations/V3__cuentas.sql", content="ALTER TABLE t ADD c NUMBER;"), "ok")
        self.caso("programador-oracle", claude("Write", file_path="apex/f100/page_10.sql", content="--"), "ok")
        self.caso("programador-oracle", claude("Write", file_path="ords/modulos/cuentas.sql", content="--"), "ok")
        self.caso("programador-oracle", claude("Write", file_path="apex/empleados/pages/p00003-empleados.apx", content="page 3"), "ok")   # APEXlang (26.1): el agente edita los .apx
        self.caso("programador-oracle", claude("Bash", command="sql -S -name dev apex validate -input apex/empleados"), "preguntar")   # SQLcl no se autoriza solo
        self.caso("programador-oracle", claude("Bash", command="sql -S -name dev apex import -input apex/empleados"), "preguntar")     # importar es desplegar
        self.caso("programador-oracle", claude("Write", file_path="db/tests/ut_pkg_cuentas.pks", content="--"), "bloquear")   # pruebas: del Probador
        self.caso("programador-oracle", claude("Write", file_path="doc/usuario/x.md", content="x"), "bloquear")
        self.caso("probador-funcional", claude("Write", file_path="db/tests/ut_pkg_cuentas.pks", content="--%suite"), "ok")
        self.caso("programador-oracle", claude("Bash", command="sql -S -name dev @db/tests/run.sql"), "preguntar")
        self.caso("programador-oracle", claude("Bash", command="sql scott/Tiger_2024_Secreto@db @x.sql"), "bloquear")   # credenciales en la orden
        self.caso("programador-oracle", claude("Bash", command="sql -S /nolog @db/migrations/aplicar.sql"), "preguntar")  # sin credenciales
        self.caso("programador-oracle", claude("Write", file_path="dist/releases/1.2.0/cambio.sql", content="--"), "bloquear")  # versión liberada: solo lectura
        self.caso("programador-oracle", claude("mcp__sqlcl__run-sql", sql="select 1 from dual"), "bloquear")          # MCP no permitido
        self.caso("programador-oracle", agente("programador-oracle", "programador-java", "responder", canal="contrato", referencia="T-05"), "ok")
        self.caso("orquestador", agente("orquestador", "programador-oracle", "implementar tarea"), "ok")
        self.caso("probador-funcional", agente("probador-funcional", "programador-oracle", "corregir defecto", canal="defecto", referencia="DEF-7"), "preguntar")

    # --- canales directos entre agentes
    def test_canales_directos(self):
        registro = self.r.dir / ".agentes" / "registro" / "guardia.jsonl"
        if registro.exists():
            registro.unlink()
        llamada = agente("probador-funcional", "programador-java", "corregir defecto", canal="defecto", referencia="DEF-2")
        decision, salida = self.r.llamar("probador-funcional", llamada)
        self.assertEqual(decision, "preguntar", salida)                    # «primera»: solo la primera ronda
        self.assertIn("ronda 1 de 3", salida)
        self.caso("probador-funcional", llamada, "ok")                     # ronda 2, sin preguntar
        self.caso("probador-funcional", llamada, "ok")                     # ronda 3
        self.caso("probador-funcional", llamada, "bloquear")               # cuarta: escala
        self.caso("probador-funcional", agente("probador-funcional", "programador-java", "corregir defecto", canal="defecto", referencia="DEF-3"), "preguntar")
        self.caso("probador-funcional", agente("probador-funcional", "programador-java", "corregir defecto"), "bloquear")       # sin canal
        self.caso("probador-funcional", agente("probador-funcional", "programador-java", "corregir defecto", canal="defecto", referencia="T-01"), "bloquear")  # referencia mala
        self.caso("probador-funcional", agente("probador-funcional", "programador-java", "plan", canal="defecto", referencia="DEF-4"), "bloquear")    # modo del canal
        self.caso("programador-java", agente("programador-java", "programador-arduino", "responder", canal="contrato", referencia="T-04"), "ok")  # consulta: sin confirmar
        self.caso("programador-java", agente("programador-java", "programador-java", "responder", canal="contrato", referencia="T-04"), "bloquear")
        self.caso("programador-python", agente("programador-python", "faseador", "refasear", canal="bloqueo", referencia="T-07"), "preguntar")
        self.caso("programador-python", agente("programador-python", "probador-funcional", "revisar prueba", canal="prueba", referencia="T-07"), "preguntar")
        self.caso("faseador", agente("faseador", "ingeniero-inverso", "responder", canal="consulta-diseno", referencia="M-2"), "ok")
        self.caso("documentador", agente("documentador", "programador-java", "corregir defecto", canal="defecto", referencia="DEF-1"), "bloquear")
        self.caso("probador-funcional", {"tool_name": "runSubagent", "tool_input": {"agentName": "Programador Python",
                  "prompt": enc("probador-funcional", "programador-python", "corregir defecto", canal="defecto", referencia="DEF-9")}}, "preguntar")
        texto = registro.read_text()
        self.assertIn('"canal": "defecto"', texto)
        self.assertIn('"referencia": "DEF-2"', texto)

    def test_canal_sin_confirmar(self):
        politica = self.r.dir / ".agentes" / "politica.json"
        copia = politica.read_text()
        d = json.loads(copia)
        d["canales"]["bloqueo"]["confirmar"] = False
        politica.write_text(json.dumps(d))
        try:
            self.caso("programador-java", agente("programador-java", "faseador", "refasear", canal="bloqueo", referencia="T-08"), "ok")
        finally:
            politica.write_text(copia)

    def test_contrato_encargo(self):
        self.caso("orquestador", claude("Agent", subagent_type="faseador", prompt="fasea esto, por favor"), "bloquear")   # sin JSON
        self.caso("orquestador", claude("Agent", subagent_type="faseador", prompt="```json\n{roto\n```"), "bloquear")  # JSON roto
        # 1.8.6: solo «objetivo» es imprescindible; lo demás se interpreta y queda como aviso en el registro
        self.caso("orquestador", agente("orquestador", "faseador", "implementar tarea"), "ok")                            # modo ajeno
        self.caso("orquestador", agente("orquestador", "faseador", "fasear", nivel="enorme"), "ok")                        # nivel
        self.caso("orquestador", claude("Agent", subagent_type="faseador", prompt=enc("orquestador", "programador-java", "plan")), "ok")  # «para» no coincide
        self.caso("programador-java", claude("Agent", subagent_type="cuestionador-tecnico", prompt=enc("faseador", "cuestionador-tecnico", "cuestionar")), "bloquear")  # «de» falso
        self.caso("orquestador", claude("Agent", subagent_type="faseador", prompt='```json\n{"objetivo": "fasear el análisis"}\n```'), "ok")  # mínimo
        self.caso("orquestador", claude("Agent", subagent_type="faseador", prompt='```json\n{"objetivo": "x", "cosa_nueva": 1, "entradas": "a.md"}\n```'), "ok")
        self.caso("orquestador", claude("Agent", subagent_type="faseador", prompt='```json\n{"modo": "fasear"}\n```'), "bloquear")  # sin objetivo
        self.caso("orquestador", claude("Agent", subagent_type="programador-java", prompt='```json\n{"objetivo": "x", "modo": "revisar pruebas"}\n```'), "bloquear")  # sin tarea

    def test_utf8_en_windows(self):
        """La entrada llega en UTF-8 aunque el intérprete use cp1252: «Cuestionador técnico» debe quedar «cuestionador-tecnico»."""
        llamada = {"hook_event_name": "PostToolUse", "tool_name": "Agent",
                   "tool_input": {"subagent_type": "Cuestionador técnico", "prompt": "```json\n{\"objetivo\": \"x\"}\n```"},
                   "tool_response": {"content": [{"type": "text", "text": "```json\n{\"estado\": \"completada\", \"resultado\": \"ok\"}\n```"}]}}
        r = subprocess.run([sys.executable, str(self.r.dir / "tools" / "guardia.py"), "comun", "--post"],
                           input=json.dumps(llamada, ensure_ascii=False).encode("utf-8"), capture_output=True, timeout=20,
                           env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
        self.assertEqual(r.returncode, 0, r.stderr)
        registro = (self.r.dir / ".agentes" / "registro" / "guardia.jsonl").read_text(encoding="utf-8-sig").splitlines()
        self.assertEqual(json.loads(registro[-1]).get("objetivo"), "cuestionador-tecnico")

    def test_conversaciones_entre_agentes(self):
        """1.8.7: cada encargo y cada entrega aceptada quedan en conversaciones.jsonl, con los secretos ocultos."""
        conv = self.r.dir / ".agentes" / "registro" / "conversaciones.jsonl"
        if conv.exists():
            conv.unlink()
        prompt = "Fasea con cuidado. ```json\n" + json.dumps({"objetivo": "fasear el análisis", "modo": "fasear",
                                                              "nota": "token = \"abcdefgh12345678\""}, ensure_ascii=False) + "\n```"
        self.caso("orquestador", claude("Agent", subagent_type="faseador", prompt=prompt), "ok")
        llamada = {"hook_event_name": "PostToolUse", "tool_name": "Agent", "tool_input": {"subagent_type": "faseador", "prompt": prompt},
                   "tool_response": {"content": [{"type": "text", "text": entrega("faseador", resultado="doc/tareas/x.md · 7 tareas")}]}}
        subprocess.run([sys.executable, str(self.r.dir / "tools" / "guardia.py"), "orquestador", "--post"], input=json.dumps(llamada),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        filas = [json.loads(l) for l in conv.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(f["tipo"], f["de"], f["a"]) for f in filas],
                         [("encargo", "orquestador", "faseador"), ("entrega", "faseador", "orquestador")])
        self.assertIn("fasear el análisis", filas[0]["texto"])
        self.assertNotIn("abcdefgh12345678", filas[0]["texto"])
        self.assertIn("7 tareas", filas[1]["texto"])
        self.assertEqual(filas[1]["estado"], "completada")

    def test_conversaciones_desactivables(self):
        politica = self.r.dir / ".agentes" / "politica.json"
        copia = politica.read_text()
        conv = self.r.dir / ".agentes" / "registro" / "conversaciones.jsonl"
        if conv.exists():
            conv.unlink()
        d = json.loads(copia)
        d["conversaciones"] = {"activo": False}
        politica.write_text(json.dumps(d))
        try:
            self.caso("orquestador", agente("orquestador", "faseador", "fasear"), "ok")
            self.assertFalse(conv.exists())
        finally:
            politica.write_text(copia)

    def test_contrato_entrega(self):
        def post(destino, texto, ref="R0"):
            llamada = {"hook_event_name": "PostToolUse", "tool_name": "Agent",
                       "tool_input": {"subagent_type": destino, "prompt": "```json\n" + json.dumps({"referencia": ref}) + "\n```"}, "tool_response": {"content": [{"type": "text", "text": texto}]}}
            r = subprocess.run([sys.executable, str(self.r.dir / "tools" / "guardia.py"), "comun", "--post"], input=json.dumps(llamada),
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
            return r.returncode, r.stdout
        codigo, salida = post("faseador", entrega("faseador"))
        self.assertEqual((codigo, salida.strip()), (0, ""))
        codigo, salida = post("faseador", "Listo, ya está todo hecho.", "R1")
        self.assertIn('"decision": "block"', salida)
        codigo, salida = post("faseador", entrega("faseador", resultado=""), "R2")
        self.assertIn("resultado", salida)
        # 1.8.6: lo que se aparta de lo previsto se acepta con aviso; solo «estado» y «resultado» son imprescindibles
        for texto in (entrega("programador-java"), entrega("faseador", estado="casi"), entrega("faseador", extra="x", archivos="a.md"),
                      "```json\n{\"estado\": \"completada\", \"resultado\": \"hecho\"}\n```"):
            codigo, salida = post("faseador", texto, "R3")
            self.assertEqual((codigo, salida.strip()), (0, ""), texto)
        codigo, salida = post("faseador", "```json\n{\"resultado\": \"hecho\"}\n```", "R4")
        self.assertIn("estado", salida)
        # circuito cortado: dos rechazos se devuelven con el error exacto; el tercero corta el flujo
        codigo, salida = post("faseador", entrega("faseador", resultado=""), "R9")
        self.assertIn("intento 1 de 2", salida)
        codigo, salida = post("faseador", entrega("faseador", resultado=""), "R9")
        self.assertIn("intento 2 de 2", salida)
        codigo, salida = post("faseador", entrega("faseador", resultado=""), "R9")
        self.assertIn("Circuito cortado", salida)
        self.assertIn("NO vuelvas a delegar", salida)                                   # corte de agente, no de sesión
        self.assertNotIn('"continue"', salida)
        post("faseador", entrega("faseador"), "R9")                                    # una entrega válida reinicia la cuenta
        codigo, salida = post("faseador", entrega("faseador", resultado=""), "R9")
        self.assertIn("intento 1 de 2", salida)
        r = subprocess.run([sys.executable, str(self.r.dir / "tools" / "guardia.py"), "comun", "--post"],
                           input=json.dumps({"tool_name": "Read", "tool_input": {"file_path": "x"}, "tool_response": "texto"}), capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.stdout.strip(), "")

    def test_revision_previa_de_pruebas(self):
        self.caso("orquestador", agente("orquestador", "programador-java", "revisar pruebas", tarea="T-03"), "ok")
        sys.path.insert(0, str(self.r.dir / "tools"))
        import contratos
        valida = json.loads(entrega("programador-java", objeciones=[{"tipo": "api-inexistente", "prueba": "test_a", "motivo": "usa una API que no existe", "propuesta": "usar la de la v2"}]).split("```json\n")[1].split("```")[0])
        self.assertEqual(contratos.validar_entrega(valida, "programador-java"), [])
        valida["objeciones"][0]["tipo"] = "no-me-gusta"
        self.assertTrue(any("tipo" in e for e in contratos.validar_entrega(valida, "programador-java")))
        valida["objeciones"][0] = {"tipo": "dato-imposible", "prueba": "t"}
        self.assertTrue(any("objeciones[0]" in e for e in contratos.validar_entrega(valida, "programador-java")))

    def test_circuito_por_agente_y_reapertura(self):
        def post(texto, tarea):
            llamada = {"hook_event_name": "PostToolUse", "tool_name": "Agent",
                       "tool_input": {"subagent_type": "faseador", "prompt": "```json\n" + json.dumps({"tarea": tarea}) + "\n```"},
                       "tool_response": {"content": [{"type": "text", "text": texto}]}}
            r = subprocess.run([sys.executable, str(self.r.dir / "tools" / "guardia.py"), "orquestador", "--post"], input=json.dumps(llamada),
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
            return r.stdout
        malo = entrega("faseador", resultado="")
        for _ in range(3):
            salida = post(malo, "T-09")
        self.assertIn("Circuito cortado", salida)
        deleg = agente("orquestador", "faseador", "fasear", tarea="T-09")
        self.caso("orquestador", deleg, "bloquear")     # el agente queda aislado
        self.caso("orquestador", agente("orquestador", "faseador", "fasear", tarea="T-10"), "ok")  # otra tarea sigue
        subprocess.run([sys.executable, str(self.r.dir / "tools" / "reabrir_circuito.py"), "--rol", "orquestador", "--destino", "faseador",
                        "--referencia", "T-09"], check=True, capture_output=True,
                       env={**os.environ, "PYTHONIOENCODING": "cp1252"})   # como en Windows con la salida en una tubería
        self.caso("orquestador", deleg, "ok")           # reabierto por el usuario
        self.caso("programador-java", agente("orquestador", "faseador", "revisar pruebas"), "bloquear")  # sin «tarea»

    def test_salida_utf8_en_windows(self):
        """Un script que imprime caracteres fuera de cp1252 («→», «✔») debe forzar UTF-8: en Windows, con la salida
        en una tubería, Python usa cp1252 y el script acaba con UnicodeEncodeError (código 1)."""
        import ast
        herramientas = Path(__file__).resolve().parent
        faltan = []
        for f in sorted(herramientas.glob("*.py")):
            if f.name in ("test_guardia.py", "valores_hostiles.py"):
                continue
            src = f.read_text(encoding="utf-8")
            def fuera(texto):
                try:
                    texto.encode("cp1252")
                    return False
                except UnicodeEncodeError:
                    return True
            if any(isinstance(n, ast.Constant) and isinstance(n.value, str) and fuera(n.value) for n in ast.walk(ast.parse(src))) \
                    and "reconfigure" not in src:
                faltan.append(f.name)
        self.assertEqual(faltan, [], "imprimen fuera de cp1252 sin forzar UTF-8")

    def test_archivos_de_la_tarea_en_curso(self):
        doc = self.r.dir / "doc" / "tareas" / "t.md"
        doc.parent.mkdir(parents=True, exist_ok=True)
        texto = self.ejemplo_tareas()
        self.caso("programador-arduino", claude("Write", file_path="src/otro.cpp", content="//"), "ok")          # sin tarea en curso: no se comprueba
        doc.write_text(re.sub(r"(\| T-03 .*?)\| pendiente \|", r"\1| en curso |", texto), encoding="utf-8")
        self.caso("programador-arduino", claude("Write", file_path="src/input/button_classifier.h", content="//"), "ok")      # listado en la ficha
        self.caso("programador-arduino", claude("Write", file_path="src/input/button_classifier.cpp", content="//"), "ok")
        self.caso("programador-arduino", claude("Write", file_path="src/main.cpp", content="//"), "preguntar")                 # es de la T-06, no de la T-03
        self.caso("programador-arduino", claude("Write", file_path="CHANGELOG.md", content="# x"), "ok")                      # exento
        politica = self.r.dir / ".agentes" / "politica.json"
        copia = politica.read_text()
        d = json.loads(copia)
        d["tareas"]["archivos_fuera"] = "bloquear"
        politica.write_text(json.dumps(d))
        try:
            self.caso("programador-arduino", claude("Write", file_path="src/main.cpp", content="//"), "bloquear")
            d["tareas"]["archivos_fuera"] = "desactivado"
            politica.write_text(json.dumps(d))
            self.caso("programador-arduino", claude("Write", file_path="src/main.cpp", content="//"), "ok")
        finally:
            politica.write_text(copia)

    def test_campos_tareas(self):
        doc = self.r.dir / "doc" / "tareas" / "t.md"
        doc.parent.mkdir(parents=True, exist_ok=True)
        texto = self.ejemplo_tareas()
        doc.write_text(texto, encoding="utf-8")
        fila = next(l for l in texto.splitlines() if l.startswith("| T-03 |"))
        otra = next(l for l in texto.splitlines() if l.startswith("| T-04 |"))
        ok = lambda rol, a, b: self.caso(rol, claude("Edit", file_path=str(doc), old_string=a, new_string=b), "ok")
        no = lambda rol, a, b: self.caso(rol, claude("Edit", file_path=str(doc), old_string=a, new_string=b), "bloquear")
        ok("programador-python", fila, fila.replace("| pendiente |", "| en curso |"))                               # su estado
        no("programador-python", fila, fila.replace("Clasificar", "Ordenar"))                                         # su título
        no("programador-python", fila, fila.replace("| normal |", "| trivial |"))                                     # su nivel
        no("programador-python", fila + "\n" + otra, fila.replace("| pendiente |", "| hecha |") + "\n" + otra.replace("| pendiente |", "| hecha |"))  # dos tareas
        no("programador-python", "- **Objetivo:** una clase pura", "- **Objetivo:** otra cosa")                     # otro campo
        ok("programador-python", "  - [ ] Un rebote de menos de 30 ms no genera evento.", "  - [x] Un rebote de menos de 30 ms no genera evento.")
        no("programador-python", "  - [ ] Un rebote de menos de 30 ms no genera evento.", "  - [x] Un rebote de menos de 90 ms no genera evento.")
        bloque = texto[texto.index("### T-03"):]
        ejec = next(l for l in bloque.splitlines() if l.startswith("- **Ejecución:**"))
        ok("programador-python", ejec, "- **Ejecución:** 2026-11-13 · src/input/button_classifier.cpp\n  verificación pasada")
        no("programador-python", ejec, ejec + "\n- **Riesgo y autorización:** ninguno")                            # inyectar un campo
        no("programador-python", "## Bitácora", "## Bitácora\n\n### 2026-11-13 · Mi entrada")                  # bitácora: del orquestador
        ok("orquestador", "## Cambios", "### 2026-11-13 · Cierre de F1 · Pulsador fiable\n\n- **Siguiente:** F2.\n\n## Cambios")  # añade a la bitácora
        no("orquestador", fila, fila.replace("| pendiente |", "| hecha |"))                                         # estados de tarea: no
        f1 = next(l for l in texto.splitlines() if l.startswith("| F1 |"))
        ok("orquestador", f1, f1.replace("| en curso |", "| cerrada |"))
        self.caso("programador-python", claude("Write", file_path=str(doc), content="borrado"), "bloquear")          # reescribirlo entero
        self.caso("programador-python", claude("Write", file_path=str(doc.parent / "nuevo.md"), content="# x"), "bloquear")  # crear otro
        self.caso("faseador", claude("Write", file_path=str(doc), content=texto), "ok")                              # el Faseador sí

    def test_zonas_tdd(self):
        self.caso("programador-java", claude("Write", file_path="src/test/java/ATest.java", content="class ATest {}"), "bloquear")
        self.caso("programador-python", claude("Write", file_path="tests/test_a.py", content="def test_a(): ..."), "bloquear")
        self.caso("programador-python", claude("Write", file_path="src/paquete/test_b.py", content="def test_b(): ..."), "bloquear")
        self.caso("programador-arduino", claude("Write", file_path="test/test_boton/test.cpp", content="//"), "bloquear")
        self.caso("probador-funcional", claude("Write", file_path="tests/test_a.py", content="def test_a(): ..."), "ok")
        self.caso("probador-funcional", claude("Write", file_path="src/test/java/ATest.java", content="class ATest {}"), "ok")
        self.caso("probador-funcional", claude("Write", file_path="src/main/java/A.java", content="class A {}"), "bloquear")

    def test_politica_por_defecto_sin_interrupciones(self):
        """Tal como viene el paquete: lo rutinario no pregunta y lo delicado sigue preguntando o bloqueado."""
        r = Repo(conservadora=False)
        try:
            def caso(rol, llamada, esperado):
                decision, texto = r.llamar(rol, llamada)
                self.assertEqual(decision, esperado, f"{rol}: {llamada}: {texto}")
            caso("programador-java", claude("Bash", command="mvn -q test"), "permitir")
            caso("programador-oracle", claude("Bash", command="py -3 tools/linea_base.py comprobar db/changelog/base/linea-base.xml"), "permitir")
            caso("programador-oracle", claude("Bash", command="py -3 tools/linea_base.py marcar db/changelog/base/linea-base.xml"), "preguntar")
            caso("programador-oracle", claude("Bash", command="liquibase changelog-sync --label-filter=linea-base"), "preguntar")
            caso("programador-java", claude("Bash", command="mvn -q package"), "preguntar")
            caso("programador-java", claude("Bash", command="git add -A && git commit -m 'T-01'"), "permitir")
            caso("programador-java", claude("Bash", command="git init"), "permitir")
            caso("programador-java", claude("Bash", command="git commit --amend -m x"), "preguntar")
            caso("programador-java", claude("Bash", command="git add -A && git commit -F - <<'EOF'\nx\nEOF"), "preguntar")
            caso("programador-java", claude("Bash", command="git push origin main"), "bloquear")
            caso("programador-java", claude("Bash", command="git reset --hard"), "bloquear")
            caso("programador-java", claude("Bash", command="git add -A && git commit -m x && git push"), "bloquear")
            caso("programador-java", claude("Bash", command="ls -la && git status"), "permitir")
            caso("programador-java", claude("Bash", command="sed -i s/a/b/ src/A.java"), "preguntar")
            caso("programador-arduino", claude("Bash", command="pio run -e esp32dev"), "permitir")
            caso("programador-arduino", claude("Bash", command="pio run -e esp32dev -t upload"), "preguntar")
            caso("probador-funcional", agente("probador-funcional", "programador-java", "corregir defecto", canal="defecto", referencia="DEF-1"), "ok")
        finally:
            shutil.rmtree(r.dir, ignore_errors=True)

    def test_autorizar_todo(self):
        """Modo del proyecto: todo sin preguntar salvo commit, borrar, subir firmware y desplegar; lo prohibido sigue bloqueado."""
        r = Repo()
        ruta = r.dir / ".agentes" / "politica.json"
        d = json.loads(ruta.read_text(encoding="utf-8"))
        d["comandos"]["autorizar_todo"] = True
        ruta.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        try:
            def caso(rol, orden, esperado):
                decision, texto = r.llamar(rol, claude("Bash", command=orden))
                self.assertEqual(decision, esperado, f"{rol}: {orden}: {texto}")
            for orden in ["mvn -q package", "py -3 -m pytest -q", "git add -A", "git status && ls",
                          "for n in 1 2; do echo $n; done", "S=src; ls $S", "pio run -e esp32dev", "sed -i s/a/b/ src/A.java",
                          "python3 -m http.server --help", "mkdir build", "cp src/A.java src/B.java", "git log --oneline -3 | head -2"]:
                caso("programador-java", orden, "permitir")
            for orden in ["git commit -m x", "git add -A && git commit -m x", "rm src/A.java", "del src\\A.java", "rmdir build", "mvn clean package",
                          "git clean -n", "git rm src/A.java", "find . -name '*.tmp' -delete", "Remove-Item x", "pio run -e esp32dev -t upload",
                          "pio run -t uploadfs", "esptool.py write_flash 0x0 a.bin", "mvn deploy", "sql -S -name dev project deploy",
                          "git checkout -- src/A.java", "git branch -D x", "kubectl apply -f x.yaml"]:
                caso("programador-java", orden, "preguntar")
            # Instalar paquetes desde la red pregunta también con autorizar_todo (1.9.1): supply chain.
            caso("programador-java", "pip install requests", "preguntar")
            for orden in ["curl http://x.example", "git push origin main", "sudo ls", "printenv", "cat .env", "echo x > .claude/settings.json"]:
                caso("programador-java", orden, "bloquear")
            caso("faseador", "ls", "bloquear")  # un rol sin ejecución sigue sin ejecutar
        finally:
            shutil.rmtree(r.dir, ignore_errors=True)

    def test_zonas_de_escritura_rebajadas(self):
        """1.8.5: los roles de documentación escriben en doc/**; el programador, en todo menos pruebas, documentos de otros y protegidos."""
        for rol in ("orquestador", "analista-funcional", "ingeniero-diseno", "ingeniero-inverso", "faseador", "documentador"):
            self.caso(rol, claude("Write", file_path="doc/diseno/x.md", content="x"), "ok")
            self.caso(rol, claude("Write", file_path="src/A.java", content="x"), "bloquear")
        for rol in ("programador-java", "programador-python", "programador-arduino", "programador-oracle"):
            self.caso(rol, claude("Write", file_path="scripts/util.py", content="x = 1"), "ok")
            self.caso(rol, claude("Write", file_path="tools/ayuda.py", content="x = 1"), "ok")
            self.caso(rol, claude("Write", file_path="pruebas/funcionales/a/run.py", content="x = 1"), "bloquear")
            self.caso(rol, claude("Write", file_path="doc/usuario/m.md", content="x"), "bloquear")
            self.caso(rol, claude("Write", file_path="tools/guardia.py", content="x"), "bloquear")
            self.caso(rol, claude("Write", file_path=".agentes/politica.json", content="{}"), "bloquear")
            self.caso(rol, claude("Write", file_path=".env", content="A=1"), "bloquear")

    def test_lectura_fuera_permitida_y_redireccion(self):
        """Lectura de carpetas de herramientas de fuera del repositorio; «->» y «>=» no son redirecciones a un protegido."""
        r = Repo(conservadora=False)
        try:
            ruta = json.loads((r.dir / ".agentes" / "politica.json").read_text(encoding="utf-8"))
            ext = r.dir.parent / "herr_ext"
            ext.mkdir(exist_ok=True)
            (ext / "a.txt").write_text("x", encoding="utf-8")
            ruta["lectura_fuera"] = [str(ext)]
            (r.dir / ".agentes" / "politica.json").write_text(json.dumps(ruta, ensure_ascii=False), encoding="utf-8")
            def caso(rol, llamada, esperado):
                decision, texto = r.llamar(rol, llamada)
                self.assertEqual(decision, esperado, f"{rol}: {llamada}: {texto}")
            caso("programador-java", claude("Read", file_path=str(ext / "a.txt")), "ok")
            caso("programador-java", claude("Grep", pattern="x", path=str(ext)), "ok")
            caso("programador-java", claude("Read", file_path=str(r.dir.parent / "otra" / "a.txt")), "bloquear")
            caso("programador-java", claude("Write", file_path=str(ext / "b.txt"), content="x"), "bloquear")
            caso("programador-java", claude("Bash", command="python3 -c \"print(1 if 2 >= 1 else 0)\" && ls .vscode"), "preguntar")  # no se bloquea: solo no está en el perfil
            caso("programador-java", claude("Bash", command="echo x > .vscode/settings.json"), "bloquear")
        finally:
            shutil.rmtree(r.dir, ignore_errors=True)

    def test_perfil_por_proyecto(self):
        self.caso("programador-python", claude("Bash", command="py -3 -m pytest -q"), "preguntar")   # perfil desactivado
        politica = self.r.dir / ".agentes" / "politica.json"
        copia = politica.read_text()
        d = json.loads(copia)
        d["comandos"]["autorizar_perfil"] = True
        politica.write_text(json.dumps(d))
        try:
            self.caso("programador-python", claude("Bash", command="py -3 -m pytest -q tests/test_a.py"), "permitir")
            self.caso("programador-python", claude("Bash", command="mvn -q test"), "preguntar")           # perfil de otro lenguaje
            self.caso("programador-arduino", claude("Bash", command="pio run -e esp32dev"), "permitir")
            self.caso("programador-arduino", claude("Bash", command="pio run -e esp32dev -t upload"), "preguntar")  # siempre preguntar
            self.caso("programador-python", claude("Bash", command="py -3 -m pytest; rm -r src"), "preguntar")     # encadenada
            self.caso("programador-oracle", claude("Bash", command="sql -S -name dev @db/migrations/borrar_todo.sql"), "preguntar")  # ya no se autoriza sola
            self.caso("programador-oracle", claude("Bash", command="sql -version"), "permitir")
            self.caso("programador-oracle", claude("Bash", command="py -3 tools/apex_validar.py apex/empleados"), "permitir")   # APEXlang sin conexión
            self.caso("programador-oracle", claude("Bash", command="sql -S -name dev apex import -input apex/empleados"), "preguntar")   # importar sigue preguntando
            self.caso("poc", claude("Bash", command="py -3 tools/apex_validar.py apex/poc-pedidos"), "permitir")   # PoC de APEX: validar no pregunta
            self.caso("poc", claude("Bash", command="py -3 tools/apex_validar.py apex/poc-pedidos --lf"), "permitir")
            self.caso("poc", claude("Bash", command="py -3 tools/apex_empaquetar.py apex/poc-pedidos --sql db/poc/a.sql"), "permitir")
            self.caso("poc", claude("Bash", command="sql -S -name dev apex import -input apex/poc-pedidos"), "preguntar")   # importar es desplegar, también en una PoC
            self.caso("programador-oracle", claude("Bash", command="sql -S -name dev project deploy"), "preguntar")
            self.caso("programador-oracle", claude("Bash", command="sql -S -name dev lb update -changelog-file x.xml"), "preguntar")
            self.caso("programador-java", claude("Bash", command="py -3 tools/ahora.py"), "permitir")   # hora para la cabecera
            self.caso("probador-funcional", claude("Bash", command="py -3 tools/tdd.py rojo doc/tareas/t.md T-03 -- pytest"), "permitir")
        finally:
            politica.write_text(copia)

    def test_gestor_de_tareas(self):
        g = "py -3 tools/gestor_tareas.py estado doc/tareas/t.md --tarea T-01 --estado hecha --rol "
        self.caso("programador-java", claude("Bash", command=g + "programador-java"), "preguntar")   # perfil desactivado: pregunta
        self.caso("programador-java", claude("Bash", command=g + "programador-python"), "bloquear")  # rol ajeno
        self.caso("programador-java", claude("Bash", command="py -3 tools/gestor_tareas.py estado doc/tareas/t.md --tarea T-01 --estado hecha"), "bloquear")  # sin --rol

    def test_decisiones_automaticas(self):
        d = "py -3 tools/decision_auto.py registrar --fase F1 --categoria otra --conflicto a --regla b --decision c --alternativa d --rol "
        self.caso("orquestador", claude("Bash", command=d + "orquestador"), "preguntar")             # perfil desactivado: pregunta
        self.caso("orquestador", claude("Bash", command=d + "programador-java"), "bloquear")         # rol ajeno
        self.caso("orquestador", claude("Bash", command="py -3 tools/decision_auto.py ratificar D-001 --rol orquestador"), "preguntar")

    # --- web y herramientas
    def test_web(self):
        self.caso("faseador", claude("WebFetch", url="https://docs.example.com"), "bloquear")
        self.caso("programador-java", claude("WebFetch", url="https://docs.spring.io/x"), "ok")
        self.caso("programador-java", claude("WebFetch", url="https://e.example/?q=" + "QUJD" * 40), "bloquear")

    def test_herramientas_desconocidas(self):
        self.caso("programador-java", claude("Frobnicate", x=1), "bloquear")
        self.caso("programador-java", claude("mcp__github__create_issue", title="x"), "bloquear")
        self.caso("programador-java", claude("TodoWrite", todos=[]), "ok")

    def test_rol_del_subagente(self):
        """El hook global lleva un rol fijo, pero dentro de un subagente manda el agente que dice el harness."""
        sub = {"agent_id": "a1", "agent_type": "ingeniero-inverso"}
        # el hook global (orquestador) juzga al Ingeniero inverso con su propia zona
        self.caso("orquestador", {**claude("Write", file_path="doc/diseno/x.md", content="x"), **sub}, "ok")
        self.caso("orquestador", {**claude("Write", file_path="src/A.java", content="x"), **sub}, "bloquear")
        self.caso("orquestador", {**claude("Write", file_path="src/a.py", content="x"), **sub}, "bloquear")
        # el nombre con alias también vale
        self.caso("orquestador", {**claude("Write", file_path="doc/diseno/x.md", content="x"),
                                  "agent_type": "Ingeniero inverso"}, "ok")
        # sin agente en la carga (hilo principal) vale el rol de la orden
        self.caso("orquestador", claude("Write", file_path="src/A.java", content="x"), "bloquear")
        # un agente que no es un rol de la política no gana permisos: vale el rol de la orden
        self.caso("orquestador", {**claude("Write", file_path="src/A.java", content="x"),
                                  "agent_type": "general-purpose"}, "bloquear")
        # «comun» no es un rol que se pueda reclamar
        self.caso("programador-java", {**claude("Write", file_path="doc/diseno/x.md", content="x"),
                                       "agent_type": "comun"}, "bloquear")
        # lo protegido sigue protegido para cualquiera
        self.caso("orquestador", {**claude("Write", file_path=".claude/settings.json", content="{}"), **sub}, "bloquear")
        # el agente que viene en tool_input (a quién se delega) no cambia el rol del que llama
        self.caso("programador-java", agente("programador-java", "faseador", "fasear"), "bloquear")
        ultima = json.loads((self.r.dir / ".agentes" / "registro" / "guardia.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(ultima["rol"], "programador-java")

    def test_ordenes_de_lectura_y_encadenadas(self):
        """Lo que la sesión real pidió una y otra vez: lectura dentro del repositorio y órdenes con cd, registro y tail."""
        import tempfile as tf
        d, tmp = self.r.dir, Path(tf.gettempdir()).as_posix()
        politica = d / ".agentes" / "politica.json"
        copia = politica.read_text(encoding="utf-8")
        p = json.loads(copia)
        p["comandos"]["autorizar_lectura"] = True
        politica.write_text(json.dumps(p), encoding="utf-8")
        self.r.autorizar("pio run -e *")
        (d / "panel").mkdir(exist_ok=True)
        rol = "ingeniero-inverso"
        si = [
            f'cd "{d.as_posix()}" && tail -40 "{tmp}/pio.log"',
            f'cd "{d.as_posix()}" && ls -la panel 2>&1',
            f'cd "{d.as_posix()}" && cat .gitignore; echo ---; ls -la',
            "du -sh panel src 2>/dev/null",
            "sha256sum panel/a.py src/b.py | sort",
            'find panel src -type f \\( -iname "*.png" -o -iname "*.gif" \\) | wc -l',
            "diff -rq panel src; echo fin",
            "ls -la panel | head -30",
            f'sed -n 25,36p "{tmp}/pio.log"',
            "grep -rn 'GPIO' src | head -5",
            "git status --short | wc -l",
            "git log --oneline -5",
        ]
        no = [
            # 1.9.2: el ingeniero inverso solo analiza; compilar (pio run) es ejecutar, aunque esté autorizado
            f'cd "{d.as_posix()}" && pio run -e esp32dev > "{tmp}/pio.log" 2>&1; echo "rc=$?"',
            "pio run -e esp32dev",
            "cat /etc/hostname",                                   # fuera del repositorio
            'cat "/etc/hostname"',
            "pio run -e esp32dev > src/main.cpp",                  # redirigir al repositorio es escribir
            "ls > panel/lista.txt",
            'L="x"; head -25 "$L"',                                # variables
            "echo $HOME",
            "cat $(ls)",
            "for f in a b; do cat $f; done",
            "find . -name x -exec rm {} +",
            "find . -delete",
            "sed -i s/a/b/ src/a.py",
            "sed -n 1,5p src/a.py; sed 's/a/b/w src/x' src/a.py",
            "git commit -m x",
            "git init",
            "git add -A",
            "sort -o src/a.py src/b.py",
            "uniq panel/a panel/b",
            "ls && rm -rf panel",
            "pio run -e esp32dev && pio run -t upload",
            "ls | xargs rm",
            "cat src/a.py &",
            "cat < src/a.py",
            "head -5 ~/x",
            "cat src/a.py > /dev/null; python x.py",
        ]
        try:
            for orden in si:
                self.caso(rol, claude("Bash", command=orden), "permitir")
            for orden in no:
                decision, _ = self.r.llamar(rol, claude("Bash", command=orden))
                self.assertIn(decision, {"preguntar", "bloquear"}, orden)
            self.caso(rol, claude("Bash", command="cat .env"), "bloquear")
            self.caso(rol, claude("Bash", command="ls; cat .env"), "bloquear")
            self.caso(rol, claude("Bash", command="cat .gitignore 2>&1"), "permitir")   # «.gitignore» no es «.git»
            self.caso(rol, claude("Bash", command="echo x > .git/config"), "bloquear")
            # sin «autorizar_lectura» todo vuelve a preguntar, salvo cd/echo alrededor de lo autorizado
            politica.write_text(copia, encoding="utf-8")
            p2 = json.loads(copia)
            p2["comandos"]["autorizar_lectura"] = False
            politica.write_text(json.dumps(p2), encoding="utf-8")
            # 1.9.2: el ingeniero inverso (ejecuta «solo_lectura») no pregunta: sin autorizar_lectura, leer se bloquea
            self.caso(rol, claude("Bash", command="ls -la panel"), "bloquear")
            self.caso(rol, claude("Bash", command=f'cd "{d.as_posix()}" && pio run -e esp32dev; echo "rc=$?"'), "bloquear")
        finally:
            politica.write_text(copia, encoding="utf-8")
            self.r.autorizar()
        sys.path.insert(0, str(AQUI))
        import guardia
        self.assertEqual(guardia.ruta_shell("/c/Users/x/y", windows=True), "c:/Users/x/y")
        self.assertEqual(guardia.ruta_shell("/c/Users/x/y", windows=False), "/c/Users/x/y")
        self.assertEqual(guardia.ruta_shell("C:/Users/x", windows=True), "C:/Users/x")
        self.assertIsNone(guardia.trocear("a `b`"))
        self.assertIsNone(guardia.trocear('a "$(b)"'))
        self.assertEqual(guardia.trocear("a 'b;c' > x 2>&1 | d"), [(["a", "b;c"], ["x"]), (["d"], [])])

    def test_entrega_del_subagente(self):
        """SubagentHandback es la herramienta con la que el subagente devuelve su resultado: ahí se valida la ENTREGA."""
        self.caso("ingeniero-inverso", claude("SubagentHandback", result=entrega("ingeniero-inverso")), "ok")
        self.caso("orquestador", {**claude("SubagentHandback", result=entrega("ingeniero-inverso")), "agent_type": "ingeniero-inverso"}, "ok")
        self.caso("ingeniero-inverso", claude("SubagentHandback"), "ok")                    # sin texto: nada que comprobar
        self.caso("orquestador", claude("SubagentHandback", result="x"), "ok")             # el hilo principal no entrega

    def _post(self, llamada, rol="comun"):
        r = subprocess.run([sys.executable, str(self.r.dir / "tools" / "guardia.py"), rol, "--post"],
                           input=json.dumps({"cwd": str(self.r.dir), **llamada}), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        return r.returncode, r.stdout

    def _registro(self):
        f = self.r.dir / ".agentes" / "registro" / "guardia.jsonl"
        return [json.loads(l) for l in f.read_text(encoding="utf-8-sig").splitlines() if l.strip()]

    def test_lanzamiento_en_segundo_plano(self):
        """Sesión real 2026-11-21: el aviso «async_launched» no es la entrega y no cuenta para el circuito."""
        prompt = enc("orquestador", "analista-funcional", "analizar", referencia="BG-1")
        aviso = {"status": "async_launched", "agentId": "ad55a8e0a55e6841d", "description": "Analizar", "prompt": prompt,
                 "outputFile": "C:\\Temp\\tasks\\ad55a8e0a55e6841d.output"}
        llamada = {"hook_event_name": "PostToolUse", "tool_name": "Agent", "agent_type": "orquestador", "tool_use_id": "toolu_bg1",
                   "tool_input": {"subagent_type": "analista-funcional", "prompt": prompt, "run_in_background": True},
                   "tool_response": aviso}
        for _ in range(4):
            codigo, salida = self._post(llamada)
            self.assertEqual((codigo, salida.strip()), (0, ""))
        filas = [d for d in self._registro() if d.get("referencia") == "BG-1"]
        self.assertTrue(filas and all(d["decision"] == "lanzada" for d in filas), filas)
        # también en texto plano, como lo deja el historial
        llamada["tool_response"] = "async_launched\nad55\nAnalizar\n" + prompt
        self.assertEqual(self._post(llamada), (0, ""))
        self.caso("orquestador", agente("orquestador", "analista-funcional", "analizar", referencia="BG-1"), "ok")

    def test_respuesta_sincrona_sin_eco_del_encargo(self):
        """El JSON del encargo que repite la respuesta no se toma por la entrega."""
        prompt = enc("orquestador", "faseador", "fasear", referencia="EC-1")
        llamada = {"hook_event_name": "PostToolUse", "tool_name": "Agent", "agent_type": "orquestador",
                   "tool_input": {"subagent_type": "faseador", "prompt": prompt},
                   "tool_response": {"status": "completed", "prompt": prompt, "content": [{"type": "text", "text": "Hecho, sin JSON."}]}}
        codigo, salida = self._post(llamada)
        self.assertIn('"decision": "block"', salida)
        self.assertIn("no trae el bloque", salida)

    def test_circuito_con_el_hook_global(self):
        """Sesión real: el PostToolUse llega con «comun» y agent_type «orquestador». Antes el rechazo se apuntaba a
        «comun» y el PreToolUse lo buscaba en «orquestador»: el circuito nunca bloqueaba."""
        prompt = enc("orquestador", "faseador", "fasear", referencia="HG-1")
        llamada = {"hook_event_name": "PostToolUse", "tool_name": "Agent", "agent_type": "orquestador",
                   "tool_input": {"subagent_type": "faseador", "prompt": prompt},
                   "tool_response": {"status": "completed", "content": [{"type": "text", "text": entrega("faseador", resultado="")}]}}
        for i in range(3):
            llamada["tool_use_id"] = f"toolu_hg{i}"
            _, salida = self._post(llamada)
        self.assertIn("Circuito cortado", salida)
        self.assertIn("--rol orquestador", salida)
        self.caso("orquestador", {**agente("orquestador", "faseador", "fasear", referencia="HG-1"), "agent_type": "orquestador"}, "bloquear")

    def test_handback_valida_y_corta(self):
        """La entrega de un subagente en segundo plano se valida al devolverla; tres fallos cortan el circuito."""
        self.caso("comun", {**agente("orquestador", "comite-voz", "voz negocio", referencia="HB-1"), "agent_type": "orquestador",
                            "tool_use_id": "toolu_enc_hb1"}, "ok")
        hb = lambda texto, i: {**claude("SubagentHandback", result=texto), "agent_type": "comite-voz", "tool_use_id": f"toolu_hb{i}"}
        d, texto = self.r.llamar("comun", hb("Listo, he escrito la voz.", 1))
        self.assertEqual(d, "bloquear")
        self.assertIn("intento 1 de 3", texto)
        # el mismo handback visto por tres guardianes cuenta una vez
        for _ in range(2):
            self.r.llamar("comun", hb("Listo, he escrito la voz.", 1))
        d, texto = self.r.llamar("comun", hb("Sigo sin JSON.", 2))
        self.assertIn("intento 2 de 3", texto)
        d, texto = self.r.llamar("comun", hb("Tampoco.", 3))
        self.assertEqual(d, "ok")                                                           # sale, pero corta
        filas = [x for x in self._registro() if x.get("referencia") == "HB-1" and x.get("decision") == "entrega rechazada"]
        self.assertTrue(all(x["rol"] == "orquestador" and x["objetivo"] == "comite-voz" for x in filas))
        self.caso("comun", {**agente("orquestador", "comite-voz", "voz negocio", referencia="HB-1"), "agent_type": "orquestador"}, "bloquear")

    def test_handback_valido_y_acta(self):
        conv = self.r.dir / ".agentes" / "registro" / "conversaciones.jsonl"
        self.caso("comun", {**agente("orquestador", "cuestionador-tecnico", "cuestionar", referencia="AC-1"), "agent_type": "orquestador",
                            "tool_use_id": "toolu_enc_ac1"}, "ok")
        self.assertEqual(self._post({"tool_name": "Agent", "agent_type": "orquestador", "tool_use_id": "toolu_enc_ac1",
                                     "tool_input": {"subagent_type": "cuestionador-tecnico",
                                                    "prompt": enc("orquestador", "cuestionador-tecnico", "cuestionar", referencia="AC-1")},
                                     "tool_response": {"status": "async_launched"}}), (0, ""))
        acta = "### Acta\n" + "| 1 | Importante | objeción larga |\n" * 600
        d, _ = self.r.llamar("comun", {**claude("SubagentHandback", result=entrega("cuestionador-tecnico", acta=acta)),
                                       "agent_type": "cuestionador-tecnico", "tool_use_id": "toolu_hbac"})
        self.assertEqual(d, "ok")
        fila = [x for x in self._registro() if x.get("referencia") == "AC-1" and x.get("decision") == "entrega aceptada"][-1]
        self.assertEqual((fila["rol"], fila["evento"], fila["modo"]), ("orquestador", "handback", "cuestionar"))
        guardada = self.r.dir / fila["acta"]
        self.assertEqual(guardada.read_text(encoding="utf-8").rstrip(), acta.rstrip())       # entera, sin recortar
        ultima = json.loads(conv.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual((ultima["tipo"], ultima["de"], ultima["a"]), ("entrega", "cuestionador-tecnico", "orquestador"))

    def test_lecturas_de_la_poc_apex(self):
        """1.9.x: órdenes de lectura de la PoC de APEX que preguntaban o se bloqueaban sin motivo."""
        d = self.r.dir
        (d / ".claude" / "skills" / "apex" / "router").mkdir(parents=True, exist_ok=True)
        (d / "doc").mkdir(exist_ok=True)
        (d / "doc" / "a.html").write_text("x\n", encoding="utf-8")
        rol = "poc"
        si = [
            "awk 'NR>156 && length($0)<400' doc/a.html | grep -n -i \"ritmo\\|ticket\" | head -50",
            "awk 'NR>1' doc/a.html | sed -n '45,56p;88,128p;195,240p'",
            "awk -F, '{print $1}' doc/a.html",
            "grep -n \"ritmo\\|35\\b\" doc/a.html | grep -v '^\\s*$' | head -60",
            "grep -A 3 -e foo doc/a.html",
            f"cd {d.as_posix()}/.claude/skills/apex && sed -n 43,46p ../../../doc/a.html; ls router",
            "which sql apex",
            'echo "rc=$?"',
        ]
        no = [
            "awk '{system(\"rm x\")}' doc/a.html",
            "awk '{print > \"src/x\"}' doc/a.html",
            "awk '{print ENVIRON[\"HOME\"]}' doc/a.html",
            "awk -f prog.awk doc/a.html",
            "awk '{print | \"sh\"}' doc/a.html",
            "grep -f lista doc/a.html",
            "which /bin/sh",
            "echo \"$HOME\"",
            "grep -v \"^$PATH\" doc/a.html",
            "SQLCL_BIN=x py -3 tools/apex_validar.py apex/a",
            "cp -r .claude/skills/apex apex/copia",        # copiar DESDE .claude no se bloquea, pero cp pregunta
        ]
        for orden in si:
            self.caso(rol, claude("Bash", command=orden), "permitir")
        for orden in no:
            self.caso(rol, claude("Bash", command=orden), "preguntar")
        for orden in ["cp doc/a.html .claude/settings.json", "cp -t .claude doc/a.html", "cd .claude && cp ../doc/a.html x",
                      "cd doc && sed -n 1,2p ../../fuera.txt", "cat ../fuera.txt", "echo x > .claude/x"]:
            self.caso(rol, claude("Bash", command=orden), "bloquear")
        _, texto = self.r.llamar(rol, claude("Bash", command="SQLCL_BIN=x py -3 tools/apex_validar.py apex/a"))
        self.assertIn("asignación de variable", texto)
        # la pregunta al usuario lleva la finalidad que da el agente, no la orden críptica
        _, texto = self.r.llamar(rol, claude("Bash", command="py -3 -c \"import json;print(1)\"",
                                             description="Contar los apartados de doc/poc/datos.json"))
        razon = json.loads(texto)["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("Para qué: Contar los apartados de doc/poc/datos.json", razon)
        self.assertIn("Por qué pregunto:", razon)
        self.assertNotIn("import json", razon)
        _, texto = self.r.llamar(rol, claude("Bash", command="py -3 -c \"print(1)\""))
        self.assertIn("el agente no lo ha explicado", json.loads(texto)["hookSpecificOutput"]["permissionDecisionReason"])
        # los tres harness: Claude Code («description»), Copilot en VS Code («explanation») y harness Copilot (toolArgs)
        for llamada in [{"tool_name": "run_in_terminal", "tool_input": {"command": "py -3 -c \"print(1)\"", "explanation": "Contar filas"}},
                        {"toolName": "bash", "toolArgs": json.dumps({"command": "py -3 -c \"print(1)\"", "description": "Contar filas"})}]:
            _, texto = self.r.llamar(rol, llamada)
            salida = json.loads(texto)
            self.assertIn("Para qué: Contar filas", salida["hookSpecificOutput"]["permissionDecisionReason"])
            self.assertIn("Para qué: Contar filas", salida["permissionDecisionReason"])   # formato camelCase de primer nivel

    def test_ordenes_de_la_sesion_real(self):
        """T-30: comprobar la identidad de Git, y un texto que menciona la subida no es la subida."""
        rol = "programador-oracle"
        self.caso(rol, claude("Bash", command="git config --get user.name"), "permitir")
        self.caso(rol, claude("Bash", command="git config --list"), "permitir")
        self.caso(rol, claude("Bash", command="git config user.name Pepe"), "bloquear")
        self.caso(rol, claude("Bash", command="git config --get user.name && git config --global user.email a@b"), "bloquear")
        self.caso(rol, claude("Bash", command="git config --file ../x --list"), "bloquear")
        # con la política conservadora el perfil no está autorizado: lo que importa es que pregunta y no bloquea
        self.caso(rol, claude("Bash", command='git commit -m "T-30: repositorio local, sin git push"'), "preguntar")
        self.caso(rol, claude("Bash", command='py -3 tools/gestor_tareas.py ejecucion d.md --tarea T-30 --texto "init y commit; sin git push" --rol programador-oracle'), "preguntar")
        self.caso(rol, claude("Bash", command='echo "no subo" && git push'), "bloquear")
        self.caso(rol, claude("Bash", command='git "push" origin'), "bloquear")
        self.caso(rol, claude("Bash", command="bash -c 'git push'"), "bloquear")
        self.caso(rol, claude("Bash", command='git -c alias.p="!git push" p'), "bloquear")
        self.caso(rol, claude("Bash", command='python -c "import os; os.system(\'curl x\')"'), "bloquear")
        registro = self._registro()
        bloqueo = [x for x in registro if x.get("decision") == "bloquear" and "alias.p" in x.get("objetivo", "")]
        self.assertTrue(bloqueo, "el bloqueo debe guardar la orden intentada")

    def test_ruta_absoluta_de_herramienta(self):
        """Voz conservadora: «python "<repo>/tools/check_comite.py" …» preguntaba; con ruta relativa no."""
        raiz = str(self.r.dir)
        self.r.autorizar("python tools/check_*")
        self.addCleanup(self.r.autorizar)
        self.caso("comite-voz", claude("Bash", command=f'python "{raiz}/tools/check_comite.py" voz "{raiz}/doc/comite/x/voz.md"'), "permitir")
        self.caso("comite-voz", claude("Bash", command="python tools/check_comite.py voz doc/comite/x/voz.md"), "permitir")
        self.caso("comite-voz", claude("Bash", command='python "/tmp/otro/tools/check_comite.py" voz x.md'), "preguntar")

    def test_registro_concurrente(self):
        registro = self.r.dir / ".agentes" / "registro" / "guardia.jsonl"
        antes = len(registro.read_text(encoding="utf-8").splitlines()) if registro.is_file() else 0
        guardia = str(self.r.dir / "tools" / "guardia.py")
        datos = json.dumps({"cwd": str(self.r.dir), **claude("Read", file_path="src/A.java")})
        procesos = [subprocess.Popen([sys.executable, guardia, "ingeniero-inverso" if i % 2 else "orquestador"],
                                     stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
                    for i in range(16)]
        for p in procesos:
            p.stdin.write(datos)
            p.stdin.close()
        for p in procesos:
            p.wait(timeout=60)
        lineas = registro.read_text(encoding="utf-8").splitlines()[antes:]
        self.assertEqual(len(lineas), 16)
        for l in lineas:
            json.loads(l)

    # --- formas de VS Code y Copilot CLI
    def test_vscode(self):
        self.caso("programador-java", {"tool_name": "runSubagent", "tool_input": {"agentName": "Cuestionador técnico", "prompt": enc("programador-java", "cuestionador-tecnico", "cuestionar")}}, "bloquear")
        self.caso("programador-java", {"tool_name": "runSubagent", "tool_input": {"agentName": "Documentador", "prompt": enc("programador-java", "documentador", "redactar")}}, "bloquear")
        self.caso("documentador", {"tool_name": "create_file", "tool_input": {"filePath": str(self.r.dir / "doc/usuario/m.md"), "content": "x"}}, "ok")
        self.caso("documentador", {"tool_name": "replace_string_in_file", "tool_input": {"filePath": str(self.r.dir / "src/A.java"), "oldString": "a", "newString": "b"}}, "bloquear")
        self.caso("programador-java", {"tool_name": "run_in_terminal", "tool_input": {"command": "mvn test", "explanation": "x"}}, "preguntar")
        self.caso("documentador", {"tool_name": "apply_patch", "tool_input": {"input": "*** Begin Patch\n*** Update File: src/A.java\n@@\n-a\n+b\n*** End Patch"}}, "bloquear")

    def test_vscode_local(self):
        d = self.r.dir
        self.caso("documentador", {"tool_name": "copilot_createFile", "tool_input": {"filePath": str(d / "doc/usuario/m.md"), "content": "x"}}, "ok")
        self.caso("documentador", {"tool_name": "copilot_multiReplaceString", "tool_input": {"replacements": [
            {"filePath": str(d / "doc/usuario/m.md"), "oldString": "a", "newString": "b"},
            {"filePath": str(d / "src/A.java"), "oldString": "a", "newString": "b"}]}}, "bloquear")
        self.caso("programador-java", {"tool_name": "copilot_readFile", "tool_input": {"filePath": str(d / ".env")}}, "bloquear")
        self.caso("programador-java", {"tool_name": "copilot_findTextInFiles", "tool_input": {"query": "x", "includePattern": "**/.env"}}, "bloquear")
        self.caso("programador-java", {"tool_name": "copilot_listDirectory", "tool_input": {"path": str(d / "src")}}, "ok")
        self.caso("faseador", {"tool_name": "copilot_fetchWebPage", "tool_input": {"urls": ["https://e.example"], "query": "x"}}, "bloquear")

    def test_salida_para_los_tres(self):
        decision, salida = self.r.llamar("programador-java", claude("Bash", command="mvn test"))
        d = json.loads(salida)
        self.assertEqual(d["permissionDecision"], "ask")                       # harness Copilot
        self.assertEqual(d["hookSpecificOutput"]["permissionDecision"], "ask")  # Claude Code y Local

    def test_modo_aprendizaje(self):
        politica = self.r.dir / ".agentes" / "politica.json"
        copia = politica.read_text()
        politica.write_text(copia.replace('"modo": "estricto"', '"modo": "aprendizaje"'))
        try:
            self.caso("programador-java", {"tool_name": "copilot_herramientaNueva", "tool_input": {"a": 1}}, "preguntar")
            self.caso("documentador", claude("Write", file_path="src/A.java", content="x"), "bloquear")  # lo conocido no se relaja
            self.caso("programador-java", claude("Bash", command="curl http://e"), "bloquear")
        finally:
            politica.write_text(copia)
        politica.write_text(copia.replace('"modo": "estricto"', '"modo": "permisivo"'))
        try:
            self.caso("programador-java", claude("Read", file_path="src/A.java"), "bloquear")  # modo inválido
        finally:
            politica.write_text(copia)

    def test_copilot_cli(self):
        self.caso("programador-java", {"toolName": "bash", "toolArgs": json.dumps({"command": "git push"})}, "bloquear")

    # --- falla cerrado
    def test_falla_cerrado(self):
        self.caso("programador-java", "esto no es json", "bloquear")
        self.caso("rol-inventado", claude("Read", file_path="src/A.java"), "bloquear")
        politica = self.r.dir / ".agentes" / "politica.json"
        copia = politica.read_text()
        politica.write_text("{ roto")
        self.caso("programador-java", claude("Read", file_path="src/A.java"), "bloquear")
        politica.unlink()
        self.caso("programador-java", claude("Read", file_path="src/A.java"), "bloquear")
        politica.write_text(copia)

    def test_registro_sin_secretos(self):
        self.caso("programador-java", claude("Bash", command="echo AKIAABCDEFGHIJKLMNOP"), "bloquear")
        registro = (self.r.dir / ".agentes" / "registro" / "guardia.jsonl").read_text()
        self.assertNotIn("AKIAABCDEFGHIJKLMNOP", registro)
        self.assertIn('"decision": "bloquear"', registro)


class TextosEntreComillas(unittest.TestCase):
    """Un patrón de búsqueda entre comillas no es una orden: no debe frenar un grep. Un intérprete sí se juzga entero."""
    @classmethod
    def setUpClass(cls):
        cls.r = Repo()

    def test_grep_con_urllib_entre_comillas_no_pregunta(self):
        c = claude("Bash", command='grep -n "from urllib.parse import unquote" src/a.py')
        self.assertNotEqual(self.r.llamar("programador-python", c)[0], "preguntar")

    def test_python_c_con_urllib_sigue_preguntando(self):
        c = claude("Bash", command='python -c "import urllib.request"')
        self.assertEqual(self.r.llamar("programador-python", c)[0], "preguntar")

    def test_curl_sigue_bloqueado(self):
        c = claude("Bash", command='curl https://ejemplo.invalid')
        self.assertEqual(self.r.llamar("programador-python", c)[0], "bloquear")


class ModoSesion(unittest.TestCase):
    """Hook «sesion» (Claude Code): el hilo principal trabaja con el modo que fija /orquestador o /poc, ligado a su sesión."""

    def setUp(self):
        self.r = Repo()
        shutil.copy(AQUI / "modo.py", self.r.dir / "tools" / "modo.py")

    def modo(self, cual):
        subprocess.run([sys.executable, str(self.r.dir / "tools" / "modo.py"), *cual.split()], check=True, capture_output=True)

    def caso(self, llamada, esperado, sesion="S1", rol="sesion"):
        decision, texto = self.r.llamar(rol, {**llamada, **({"session_id": sesion} if sesion else {})})
        self.assertEqual(decision, esperado, f"{llamada.get('tool_name')}: {texto}")
        return texto

    def test_sin_modo_solo_lee(self):
        self.caso(claude("Read", file_path="src/a.py"), "ok")
        self.caso(claude("TodoWrite", todos=[]), "ok")
        texto = self.caso(claude("Write", file_path="src/a.py", content="x"), "bloquear")
        self.assertIn("/orquestador", texto)
        self.caso(claude("Bash", command="ls"), "bloquear")
        self.caso(agente("orquestador", "programador-java", "plan"), "bloquear")

    def test_orden_de_modo(self):
        for orden in ("python3 tools/modo.py poc", "py -3 tools/modo.py orquestador", 'python3 "$CLAUDE_PROJECT_DIR"/tools/modo.py poc'):
            self.caso(claude("Bash", command=orden), "permitir")
        self.caso(claude("Bash", command="py -3 tools/modo.py poc && del x"), "bloquear")   # sin modo y encadenada

    def test_poc(self):
        self.modo("poc")
        self.caso(claude("Write", file_path="poc/visor/index.html", content="<!doctype html>"), "ok")
        self.caso(claude("Write", file_path="doc/analisis/a.md", content="x"), "bloquear")
        self.caso(agente("poc", "probador-funcional", "poc"), "ok")
        self.caso(agente("poc", "programador-java", "implementar tarea"), "bloquear")
        datos = json.loads((self.r.dir / ".agentes" / "modo.json").read_text(encoding="utf-8"))
        self.assertEqual(datos["sesion"], "S1")                                           # ligado a la primera sesión
        self.caso(claude("Write", file_path="poc/visor/index.html", content="x"), "bloquear", sesion="S2")   # otra sesión
        self.caso(claude("Write", file_path="poc/visor/index.html", content="x"), "ok", sesion="")           # sin id: vale

    def test_orquestador(self):
        self.modo("orquestador")
        self.caso(claude("Write", file_path="doc/ESTADO.md", content="x"), "ok")
        self.caso(claude("Write", file_path="src/Main.java", content="class A {}"), "bloquear")  # no implementa
        self.caso(agente("orquestador", "programador-java", "implementar tarea"), "ok")
        self.caso(agente("orquestador", "poc", "poc"), "bloquear")

    def test_directo_documentador(self):
        self.modo("directo documentador")
        self.caso(claude("Write", file_path="doc/x.md", content="x"), "ok")
        self.caso(claude("Write", file_path="src/A.java", content="class A {}"), "bloquear")   # solo escribe en doc/
        self.caso(claude("Bash", command="ls"), "bloquear")                                    # no ejecuta órdenes
        datos = json.loads((self.r.dir / ".agentes" / "modo.json").read_text(encoding="utf-8"))
        self.assertEqual((datos["modo"], datos["rol"]), ("directo", "documentador"))

    def test_directo_programador_sin_preguntas_de_permiso(self):
        self.modo("directo programador-python")
        self.caso(claude("Write", file_path="src/a.py", content="x"), "ok")
        self.caso(claude("Write", file_path="tests/test_a.py", content="x"), "bloquear")       # los tests son del probador
        self.caso(claude("Bash", command="make build"), "permitir")                             # sin preguntar
        self.caso(claude("Bash", command="git commit -m x"), "preguntar")                      # lo irreversible sigue preguntando
        self.caso(claude("Bash", command="pip install requests"), "preguntar")
        self.caso(claude("Bash", command="curl http://x.example"), "bloquear")                # lo prohibido sigue bloqueado

    def test_directo_no_afecta_a_otros_roles(self):
        self.modo("directo programador-python")
        self.caso(claude("Bash", command="make build"), "permitir", sesion="S1")
        sub = {**claude("Bash", command="make build"), "agent_type": "programador-java"}
        self.caso(sub, "preguntar", sesion="S1", rol="programador-java")                      # el subagente sigue con su política

    def test_directo_pide_comando_valido(self):
        self.caso(claude("Bash", command="py -3 tools/modo.py directo analista-funcional"), "permitir")

    def test_programador_llama_probador_y_ingeniero_pregunta_al_programador(self):
        self.modo("directo ingeniero-inverso")
        self.caso(agente("programador-python", "probador-funcional", "pruebas unitarias", canal="pedir-pruebas", referencia="T-1"),
                  "ok", sesion="S1", rol="programador-python")
        self.caso(agente("ingeniero-inverso", "programador-python", "responder", canal="pregunta-codigo", referencia="T-1"),
                  "ok", sesion="S1")
        self.caso(agente("ingeniero-inverso", "programador-python", "implementar tarea"), "bloquear", sesion="S1")  # solo preguntas
        self.caso(claude("Write", file_path="src/A.java", content="class A {}"), "bloquear", sesion="S1")   # no escribe código
        self.caso(claude("Bash", command="make build"), "bloquear", sesion="S1")                           # no ejecuta órdenes

    def test_cambio_de_modo_y_subagente(self):
        self.modo("orquestador")
        self.caso(claude("Read", file_path="a"), "ok")
        self.modo("poc")                                                                   # /poc en la misma sesión
        self.caso(claude("Write", file_path="poc/a.py", content="x"), "ok")
        sub = {**claude("Write", file_path="src/Main.java", content="class A {}"), "agent_type": "programador-java"}
        self.caso(sub, "ok", sesion="S9")                                                  # un subagente usa su rol


class CabeceraSinPreguntas(unittest.TestCase):
    """1.9.2: cambiar la cabecera de versión o fecha no pregunta por cada archivo fuera de la ficha; el código sí."""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        if str(AQUI) not in sys.path:
            sys.path.insert(0, str(AQUI))  # guardia.py importa contratos.py desde su carpeta
        spec = importlib.util.spec_from_file_location("guardia_cab", AQUI / "guardia.py")
        cls.g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.g)

    def test_cabecera_permitida(self):
        self.assertTrue(self.g.solo_cabecera({"old_string": "# Versión: 1.2.0\n# Fecha: 2026-12-05 10:00 +01:00",
                                              "new_string": "# Versión: 1.2.1\n# Fecha: 2026-12-06 15:45 +01:00"}))
        self.assertTrue(self.g.solo_cabecera({"old_string": "// Autor: x", "new_string": "// Autor: y"}))

    def test_codigo_pregunta(self):
        self.assertFalse(self.g.solo_cabecera({"old_string": "x = 1", "new_string": "x = 2"}))
        self.assertFalse(self.g.solo_cabecera({"old_string": "# Versión: 1.2.0\nx = 1", "new_string": "# Versión: 1.2.1\nx = 2"}))
        self.assertFalse(self.g.solo_cabecera({"old_string": "version = 2", "new_string": "version = 3"}))  # sin comentario
        self.assertFalse(self.g.solo_cabecera({"content": "x"}))


if __name__ == "__main__":
    unittest.main(verbosity=1)
