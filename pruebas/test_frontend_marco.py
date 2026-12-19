"""Pruebas de las reglas de marco de frontend (Angular y React). Uso: python pruebas/test_frontend_marco.py"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
TEMPLATE = PACKAGE / "plantilla" / ".claude"
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}


def read(name):
    return (TEMPLATE / name).read_text(encoding="utf-8")


class MarcoTest(unittest.TestCase):
    def test_the_framework_is_asked_not_assumed(self):
        self.assertIn("El marco se pregunta; no se supone", read("rules/frontend-marco.md"))
        self.assertIn("lo devuelves como pregunta", read("agents/programador-frontend.md"))
        self.assertIn("preguntas qué marco se usa", read("agents/disenador-interfaz.md"))
        self.assertIn("marco de frontend", read("formatos/arquitectura.md"))

    def test_company_components_come_first(self):
        rule = read("rules/frontend-marco.md")
        for expected in ("doc/interfaz/componentes.md", "tal cual", "sin copiarla"):
            self.assertIn(expected, rule)
        self.assertIn("catálogo", read("agents/programador-frontend.md"))
        self.assertIn("CC-1", read("formatos/catalogo-componentes.md"))

    def test_external_skills_are_named_and_never_override_the_rules(self):
        self.assertIn("angular/skills", read("rules/frontend-angular.md"))
        self.assertIn("angular-developer", read("rules/frontend-angular.md"))
        react = read("rules/frontend-react.md")
        for expected in ("vercel-labs/agent-skills", "react-best-practices", "composition-patterns", "vercel-optimize"):
            self.assertIn(expected, react)
        self.assertIn("gana la regla", read("rules/frontend-marco.md"))

    def test_the_old_rules_no_longer_forbid_angular_and_react(self):
        text = read("rules/frontend.md")
        self.assertIn("Angular o React solo si la arquitectura lo decidió", text)
        self.assertNotIn("React o Vue solo si", text)

    def test_frontend_install_brings_the_rules_and_the_skill_hint(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            result = subprocess.run([sys.executable, str(PACKAGE / "instalar.py"), str(project), "--frontend", "--sin-venv", "--sin-grafo"],
                                    capture_output=True, env=ENV)
            out = result.stdout.decode("utf-8") + result.stderr.decode("utf-8")
            self.assertEqual(result.returncode, 0, out)
            for name in ("frontend-marco", "frontend-angular", "frontend-react"):
                self.assertTrue((project / ".claude/rules" / f"{name}.md").is_file(), name)
            self.assertTrue((project / ".claude/formatos/catalogo-componentes.md").is_file())
            for skill in ("angular-developer", "angular-new-app", "react-best-practices", "composition-patterns", "web-design-guidelines"):
                self.assertTrue((project / ".claude/skills" / skill / "SKILL.md").is_file(), skill)
            self.assertIn("actualizar_skills.py", out)

    def test_a_python_only_install_does_not_bring_the_frontend_rules(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            subprocess.run([sys.executable, str(PACKAGE / "instalar.py"), str(project), "--python", "--sin-venv", "--sin-grafo"],
                           capture_output=True, env=ENV, check=True)
            self.assertFalse((project / ".claude/rules/frontend-react.md").exists())


if __name__ == "__main__":
    unittest.main()
