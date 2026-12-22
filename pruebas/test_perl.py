"""Pruebas de la tecnología Perl. Uso: python pruebas/test_perl.py"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
CLAUDE = PACKAGE / "plantilla" / ".claude"
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}


def install(project, *flags):
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    result = subprocess.run([sys.executable, str(PACKAGE / "instalar.py"), str(project), *flags, "--sin-venv", "--sin-grafo"], capture_output=True, env=ENV)
    return result.returncode, result.stdout.decode("utf-8") + result.stderr.decode("utf-8")


class PerlTest(unittest.TestCase):
    def test_perl_install_brings_agent_and_rules(self):
        with tempfile.TemporaryDirectory() as temp:
            code, out = install(Path(temp), "--perl")
            self.assertEqual(code, 0, out)
            for name in ("agents/programador-perl.md", "rules/perl.md", "rules/perl-seguridad.md"):
                self.assertTrue((Path(temp) / ".claude" / name).is_file(), name)

    def test_other_installs_do_not_bring_perl(self):
        with tempfile.TemporaryDirectory() as temp:
            code, out = install(Path(temp), "--python")
            self.assertEqual(code, 0, out)
            self.assertFalse((Path(temp) / ".claude/agents/programador-perl.md").exists())
            self.assertFalse((Path(temp) / ".claude/rules/perl.md").exists())

    def test_the_orchestrator_and_the_task_tool_know_the_perl_programmer(self):
        self.assertIn("`programador-perl`", (CLAUDE / "skills/orquestador/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("programador-perl", (PACKAGE / "plantilla/tools/gestor_tareas.py").read_text(encoding="utf-8"))
        self.assertIn("programador-perl", (PACKAGE / "plantilla/tools/historial.py").read_text(encoding="utf-8"))

    def test_the_rules_keep_security_and_the_external_skills_below_the_team_rules(self):
        rule = (CLAUDE / "rules/perl.md").read_text(encoding="utf-8")
        for expected in ("perl-patterns", "perl-testing", "perl-security", "gana la regla", "No hay una skill de Perl oficial", "Manda el proyecto"):
            self.assertIn(expected, rule)
        security = (CLAUDE / "rules/perl-seguridad.md").read_text(encoding="utf-8")
        for expected in ("lista", "DBI", "tres argumentos", "no lee el `cpanfile`"):
            self.assertIn(expected, security)

    def test_salesforce_points_to_the_official_skill_and_keeps_team_rules_first(self):
        rule = (CLAUDE / "rules/salesforce.md").read_text(encoding="utf-8")
        for expected in ("forcedotcom/sf-skills", "salesforce-development@claude-plugins-official", "gana la regla", "Precedencia"):
            self.assertIn(expected, rule)

    def test_perl_brings_its_bundled_skills(self):
        with tempfile.TemporaryDirectory() as temp:
            code, out = install(Path(temp), "--perl")
            self.assertEqual(code, 0, out)
            for skill in ("perl-patterns", "perl-testing", "perl-security"):
                self.assertTrue((Path(temp) / ".claude/skills" / skill / "SKILL.md").is_file(), skill)
                self.assertTrue((Path(temp) / ".claude/skills" / skill / "LICENSE").is_file(), skill)

    def test_the_hook_asks_for_documentation_when_perl_code_changes(self):
        self.assertIn('".pl", ".pm"', (CLAUDE / "hooks/verificar.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
