"""Pruebas de la tecnología PHP y MySQL (LAMP) y de las skills de terceros. Uso: python pruebas/test_php.py"""

import json
import tempfile
import unittest
from pathlib import Path

from test_perl import CLAUDE, PACKAGE, install

EXTERNAL = PACKAGE / "skills" / "externas"


class PhpTest(unittest.TestCase):
    def test_php_install_brings_agent_rules_and_skills(self):
        with tempfile.TemporaryDirectory() as temp:
            code, out = install(Path(temp), "--php")
            self.assertEqual(code, 0, out)
            project = Path(temp) / ".claude"
            for name in ("agents/programador-php.md", "rules/php.md", "rules/php-seguridad.md", "rules/php-mysql.md",
                         "skills/php-best-practices/SKILL.md", "skills/mysql/SKILL.md", "skills/mysql/LICENSE"):
                self.assertTrue((project / name).is_file(), name)
            self.assertFalse((project / "agents/programador-perl.md").exists())

    def test_the_rules_keep_the_team_first_and_the_database_safe(self):
        php = (CLAUDE / "rules/php.md").read_text(encoding="utf-8")
        for expected in ("Manda el proyecto", "Precedencia", "No hay una skill oficial de PHP", "las aplica el usuario" if False else "El **despliegue a producción lo hace el usuario**"):
            self.assertIn(expected, php)
        security = (CLAUDE / "rules/php-seguridad.md").read_text(encoding="utf-8")
        for expected in ("consultas preparadas", "password_hash", "CSRF", "no lee `composer.lock`"):
            self.assertIn(expected, security)
        mysql = (CLAUDE / "rules/php-mysql.md").read_text(encoding="utf-8")
        for expected in ("ATTR_EMULATE_PREPARES", "utf8mb4", "no se aplica a producción", "recomendaciones de alojamiento"):
            self.assertIn(expected, mysql)

    def test_every_external_group_is_complete_and_says_where_it_came_from(self):
        sources = {k: v for k, v in json.loads((EXTERNAL / "FUENTES.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
        self.assertEqual(sorted(sources), ["angular", "mysql", "perl", "php", "react", "salesforce"])
        for group, source in sources.items():
            origin = (EXTERNAL / group / "ORIGEN.md").read_text(encoding="utf-8")
            self.assertIn(source["repo"], origin, group)
            self.assertRegex(origin, r"\| Commit \| `[0-9a-f]{40}` \|", group)
            skills = [d for d in (EXTERNAL / group).iterdir() if d.is_dir()]
            self.assertTrue(skills, group)
            for skill in skills:
                self.assertTrue((skill / "SKILL.md").is_file(), f"{group}/{skill.name}")
            if source.get("licencia_archivo"):
                self.assertTrue((EXTERNAL / group / "LICENSE").is_file(), group)
        self.assertEqual(len([d for d in (EXTERNAL / "salesforce").iterdir() if d.is_dir()]), 275)
        core = sources["salesforce"]["nucleo"]
        self.assertEqual(len(core), 23)
        for name in core:
            self.assertTrue((EXTERNAL / "salesforce" / name / "SKILL.md").is_file(), name)

    def test_the_update_script_is_documented_and_never_runs_what_it_downloads(self):
        text = (PACKAGE / "actualizar_skills.py").read_text(encoding="utf-8")
        self.assertIn("nunca ejecuta nada de lo descargado", text)
        self.assertNotIn("subprocess.run([str", text)
        self.assertTrue((EXTERNAL / "ACTUALIZAR.md").is_file())

    def test_the_hook_treats_php_as_code(self):
        self.assertIn('".php"', (CLAUDE / "hooks/verificar.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
