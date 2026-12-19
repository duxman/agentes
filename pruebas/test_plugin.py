"""Pruebas del plugin generado. Uso: python pruebas/test_plugin.py"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}


class PluginTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        result = subprocess.run([sys.executable, str(PACKAGE / "crear_plugin.py"), "--todo", "--salida", cls.temp.name],
                                env=ENV, capture_output=True, text=True, encoding="utf-8")
        assert result.returncode == 0, result.stdout + result.stderr
        cls.market = Path(cls.temp.name) / "agentes-marketplace"

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        # «instalado» por Claude Code: una copia del plugin en otra carpeta (con un espacio, como en Windows)
        self.work = tempfile.TemporaryDirectory()
        self.plugin = Path(self.work.name) / "cache dir" / "agentes"
        shutil.copytree(self.market / "agentes", self.plugin)
        self.project = Path(self.work.name) / "proyecto"
        self.project.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)

    def tearDown(self):
        self.work.cleanup()

    def prepare(self):
        return subprocess.run([sys.executable, str(self.plugin / "soporte/hooks/preparar.py")],
                              env={**ENV, "CLAUDE_PLUGIN_ROOT": str(self.plugin)}, capture_output=True, text=True, encoding="utf-8")

    def activate(self, *arguments):
        return subprocess.run([sys.executable, str(self.plugin / "soporte/activar.py"), str(self.project), *arguments],
                              env=ENV, capture_output=True, text=True, encoding="utf-8")

    def test_manifests_are_valid_and_hooks_use_the_plugin_root(self):
        market = json.loads((self.market / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(market["plugins"][0]["source"], "./agentes")
        plugin = json.loads((self.plugin / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "agentes")
        hooks = json.loads((self.plugin / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(sorted(hooks), ["PostToolUse", "PreToolUse", "SessionStart", "Stop", "SubagentStop"])
        for groups in hooks.values():
            for group in groups:
                for hook in group["hooks"]:
                    self.assertIn("${CLAUDE_PLUGIN_ROOT}/soporte/hooks/", hook["command"])

    def test_the_layout_has_agents_skills_and_support(self):
        for name in ("agents/analista.md", "skills/orquestador/SKILL.md", "skills/activar/SKILL.md", "soporte/tools/tdd.py",
                     "soporte/formatos/poc.md", "soporte/rules/api.md", "soporte/estilo/cencora-theme.css", "soporte/hooks/seguridad.py"):
            self.assertTrue((self.plugin / name).is_file(), name)

    def test_prepare_writes_the_real_path_once_and_is_silent_afterwards(self):
        self.assertIn("@@AGENTES@@", (self.plugin / "agents/analista.md").read_text(encoding="utf-8"))
        first = self.prepare()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("preparados", first.stdout)
        left = [p.name for p in self.plugin.rglob("*.md") if "@@AGENTES@@" in p.read_text(encoding="utf-8", errors="replace")]
        self.assertEqual(left, [])
        self.assertIn(self.plugin.resolve().as_posix() + "/soporte/formatos/", (self.plugin / "agents/analista.md").read_text(encoding="utf-8"))
        self.assertEqual(self.prepare().stdout, "")

    def test_prepare_follows_the_plugin_when_it_moves(self):
        self.prepare()
        moved = self.plugin.with_name("agentes-2")
        shutil.move(str(self.plugin), str(moved))
        self.plugin = moved
        self.assertIn("preparados", self.prepare().stdout)
        text = (moved / "agents/analista.md").read_text(encoding="utf-8")
        self.assertIn(moved.resolve().as_posix() + "/soporte/", text)
        self.assertNotIn("agentes/soporte", text.replace("agentes-2/soporte", ""))

    def test_activate_then_hook_rejects_here_and_not_elsewhere(self):
        self.prepare()
        out = self.activate()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(json.loads((self.project / ".agentes/instalado.json").read_text(encoding="utf-8"))["modo"], "plugin")
        self.assertEqual(sorted(json.loads((self.project / ".claude/settings.json").read_text(encoding="utf-8"))), ["permissions"])
        gate = self.plugin / "soporte/hooks/puerta.py"
        event = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git reset --hard"}}).encode()
        other = Path(self.work.name) / "otro"
        other.mkdir()
        for folder, expected in ((self.project, 2), (other, 0)):
            code = subprocess.run([sys.executable, str(gate), "seguridad"], input=event, cwd=folder, capture_output=True,
                                  env={**ENV, "CLAUDE_PROJECT_DIR": str(folder), "AGENTES_REGISTRO": str(folder / ".agentes" / "comprobacion")}).returncode
            self.assertEqual(code, expected, folder)

    def test_activate_does_not_overwrite_and_quit_removes_only_ours(self):
        (self.project / "AGENTS.md").write_text("el mío\n", encoding="utf-8")
        self.prepare()
        out = self.activate()
        self.assertIn("sin tocar", out.stdout)
        self.assertEqual((self.project / "AGENTS.md").read_text(encoding="utf-8"), "el mío\n")
        self.activate("--quitar")
        self.assertEqual(sorted(p.name for p in self.project.iterdir() if p.name != ".git"), ["AGENTS.md"])

    def test_the_package_uninstaller_also_cleans_a_plugin_activation(self):
        self.prepare()
        self.activate()
        subprocess.run([sys.executable, str(PACKAGE / "desinstalar.py"), str(self.project)], env=ENV, check=True, capture_output=True)
        left = [p.name for p in self.project.iterdir() if p.name not in (".git",) and not p.name.startswith(".agentes-copia")]
        self.assertEqual(left, [])


if __name__ == "__main__":
    unittest.main()
