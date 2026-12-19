"""Pruebas del modo express y de la memoria de traspaso. Uso: python pruebas/test_express.py"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_control  # noqa: E402  (solo para reutilizar el generador de análisis)

TEMPLATE = Path(__file__).resolve().parent.parent / "plantilla"
UTF8 = {"PYTHONIOENCODING": "utf-8"}

CABECERA = ("| ID | Pregunta | De | Respuesta propuesta | Si es otra, cambia | Afecta a | Estado | Respuesta del usuario |\n"
            "|---|---|---|---|---|---|---|---|\n")


def preguntas(*filas):
    return ("# Preguntas: a\n\n- **Análisis:** doc/analisis/a.md\n- **Modo:** express\n\n## Preguntas\n\n"
            + CABECERA + "".join(filas))


FILA_OK = "| PE-1 | ¿Decimales? | analista | dos | el RF-1 | RF-1 | propuesta | — |\n"


class ExpressTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        shutil.copytree(TEMPLATE, self.project, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        for command in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base"]):
            subprocess.run(["git", *command], cwd=self.project, check=True, capture_output=True)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, text):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def tool(self, name, *arguments, event=None):
        env = {**os.environ, **UTF8, "CLAUDE_PROJECT_DIR": str(self.project)}
        env.pop("AGENTES_REGISTRO", None)
        result = subprocess.run([sys.executable, str(self.project / name), *arguments], cwd=self.project, env=env,
                                input=json.dumps(event or {}).encode(), capture_output=True)
        return result.returncode, result.stdout.decode("utf-8") + result.stderr.decode("utf-8")

    def remember(self, **extra):
        arguments = {"modo": "express", "agentes": "analista", "hecho": "Análisis de a (doc/analisis/a.md)", "siguiente": "Arquitectura", **extra}
        flat = [x for k, v in arguments.items() for x in (f"--{k}", v)]
        return self.tool("tools/memoria.py", "añadir", *flat)

    def express_analysis(self, supuesto="express PE-1", state="cuestionado", modo=True, questions="Ninguna.\n"):
        text = test_control.ControlTest.analysis(None, state=state, questions=questions)
        if modo:
            text = text.replace("- **Estado:**", "- **Modo:** express\n- **Estado:**", 1)
        return text + f"\n## Supuestos\n\n| ID | Supuesto | Confirmado |\n|---|---|---|\n| SP-1 | dos decimales | {supuesto} |\n"

    # ---- documento de preguntas

    def test_valid_questions_pass_with_a_warning(self):
        self.write("doc/preguntas/a.md", preguntas(FILA_OK))
        code, out = self.tool("tools/check_preguntas.py", "doc/preguntas/a.md")
        self.assertEqual(code, 0, out)
        self.assertIn("sin confirmar", out)

    def test_questions_need_a_proposal_unless_pending(self):
        self.write("doc/preguntas/a.md", preguntas("| PE-1 | ¿Decimales? | analista | — | x | RF-1 | propuesta | — |\n"))
        code, out = self.tool("tools/check_preguntas.py", "doc/preguntas/a.md")
        self.assertEqual(code, 1, out)
        self.assertIn("sin respuesta propuesta", out)
        self.write("doc/preguntas/a.md", preguntas("| PE-1 | ¿Se borra? | analista | — | — | T-2 | pendiente | — |\n"))
        self.assertEqual(self.tool("tools/check_preguntas.py", "doc/preguntas/a.md")[0], 0)

    def test_questions_reject_repeated_ids_and_missing_user_answer(self):
        self.write("doc/preguntas/a.md", preguntas(FILA_OK, FILA_OK.replace("propuesta | —", "confirmada | —")))
        code, out = self.tool("tools/check_preguntas.py", "doc/preguntas/a.md")
        self.assertEqual(code, 1, out)
        self.assertIn("repetido", out)
        self.assertIn("Respuesta del usuario", out)

    def test_questions_need_the_express_header_and_affected_ids(self):
        self.write("doc/preguntas/a.md", preguntas("| PE-1 | ¿X? | analista | dos | y | — | propuesta | — |\n").replace("- **Modo:** express\n", ""))
        code, out = self.tool("tools/check_preguntas.py", "doc/preguntas/a.md")
        self.assertEqual(code, 1, out)
        self.assertIn("Modo: express", out)
        self.assertIn("Afecta a", out)

    # ---- análisis en express

    def test_express_analysis_is_closed_without_being_approved(self):
        self.write("doc/analisis/a.md", self.express_analysis())
        self.write("doc/preguntas/a.md", preguntas(FILA_OK))
        code, out = self.tool("tools/check_analisis.py", "doc/analisis/a.md", "--cerrado")
        self.assertEqual(code, 0, out)
        self.assertIn("Cerrado en express", out)

    def test_express_needs_the_question_to_exist(self):
        self.write("doc/analisis/a.md", self.express_analysis(supuesto="express PE-7"))
        self.write("doc/preguntas/a.md", preguntas(FILA_OK))
        code, out = self.tool("tools/check_analisis.py", "doc/analisis/a.md", "--cerrado")
        self.assertEqual(code, 1, out)
        self.assertIn("express PE-n", out)

    def test_express_does_not_hide_an_unconfirmed_assumption_without_proposal(self):
        self.write("doc/analisis/a.md", self.express_analysis(supuesto="no"))
        self.write("doc/preguntas/a.md", preguntas(FILA_OK))
        self.assertEqual(self.tool("tools/check_analisis.py", "doc/analisis/a.md", "--cerrado")[0], 1)

    def test_express_needs_the_questioned_state(self):
        self.write("doc/analisis/a.md", self.express_analysis(state="borrador"))
        self.write("doc/preguntas/a.md", preguntas(FILA_OK))
        code, out = self.tool("tools/check_analisis.py", "doc/analisis/a.md", "--cerrado")
        self.assertEqual(code, 1, out)
        self.assertIn("cuestionado", out)

    def test_express_references_outside_express_mode_are_rejected(self):
        self.write("doc/analisis/a.md", self.express_analysis(modo=False))
        code, out = self.tool("tools/check_analisis.py", "doc/analisis/a.md")
        self.assertEqual(code, 1, out)
        self.assertIn("Modo: express", out)

    def test_normal_mode_still_needs_approval(self):
        self.write("doc/analisis/a.md", self.express_analysis(supuesto="no", modo=False))
        self.assertEqual(self.tool("tools/check_analisis.py", "doc/analisis/a.md", "--cerrado")[0], 1)

    # ---- memoria de traspaso

    def test_memory_entry_is_written_newest_first(self):
        self.assertEqual(self.remember()[0], 0)
        self.assertEqual(self.remember(hecho="Arquitectura de a", siguiente="Tareas")[0], 0)
        text = (self.project / "doc/MEMORIA.md").read_text(encoding="utf-8")
        self.assertLess(text.index("Arquitectura de a"), text.index("Análisis de a"))
        code, out = self.tool("tools/check_memoria.py", "doc/MEMORIA.md")
        self.assertEqual(code, 0, out)

    def test_memory_lists_what_is_unconfirmed(self):
        self.write("doc/preguntas/a.md", preguntas(FILA_OK, "| PE-2 | ¿Se borra? | analista | — | — | T-2 | pendiente | — |\n"))
        self.assertEqual(self.remember()[0], 0)
        text = (self.project / "doc/MEMORIA.md").read_text(encoding="utf-8")
        self.assertIn("doc/preguntas/a.md", text)
        self.assertIn("PE-1", text)
        self.assertIn("PE-2", text)

    def test_memory_rejects_local_paths_and_long_entries(self):
        for texto in ("Editado en C:\\desarrollo\\a", "Mirar /home/antonio/proyecto", "Ver /Users/ana/x"):
            code, out = self.remember(hecho=texto)
            self.assertEqual(code, 1, texto)
            self.assertIn("ruta de tu ordenador", out)
        code, out = self.remember(hecho="x" * 950)
        self.assertEqual(code, 1, out)
        self.assertFalse((self.project / "doc/MEMORIA.md").exists())

    def test_memory_validator_rejects_local_paths_and_wrong_order(self):
        self.remember()
        path = self.project / "doc/MEMORIA.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nVer C:\\Users\\ana\\x\n", encoding="utf-8")
        code, out = self.tool("tools/check_memoria.py", "doc/MEMORIA.md")
        self.assertEqual(code, 1, out)
        self.assertIn("ruta", out)

    def test_hook_asks_for_the_memory_when_work_changed(self):
        self.write("app.py", '"""Suma importes."""\n')
        self.write("README.md", "# A\n")
        code, out = self.tool(".claude/hooks/verificar.py", event={"hook_event_name": "Stop"})
        self.assertEqual(code, 2, out)
        self.assertIn("memoria.py", out)
        self.assertEqual(self.remember()[0], 0)
        os.utime(self.project / "app.py", (time.time() - 60, time.time() - 60))
        os.utime(self.project / "README.md", (time.time() - 60, time.time() - 60))
        code, out = self.tool(".claude/hooks/verificar.py", "--mostrar")
        self.assertEqual(code, 0, out)
        self.assertIn("Todo en orden", out)

    def test_memory_is_not_requested_for_tooling_changes(self):
        self.write(".claude/rules/x.md", "# x\n")
        self.assertEqual(self.tool(".claude/hooks/verificar.py", "--mostrar")[1].strip(), "Todo en orden.")

    def test_uploaded_check_outside_git(self):
        code, out = self.tool("tools/memoria.py", "subido")
        self.assertEqual(code, 1, out)
        self.assertIn("NO verá", out)

    def test_express_is_a_mode_of_the_other_commands(self):
        for ruta in ("skills/orquestador/SKILL.md", "skills/poc/SKILL.md", "agents/analista.md"):
            texto = (self.project / ".claude" / ruta).read_text(encoding="utf-8").lower()
            self.assertIn("express", texto, ruta)
        self.assertTrue((self.project / ".claude/skills/express/SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
