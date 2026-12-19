"""Pruebas de la instalación global y su desinstalador. Uso: python pruebas/test_global.py"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
FAST = ("--sin-venv", "--sin-grafo")
SUPPORT = ".claude/agentes"


class GlobalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.base.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=self.base.name)
        self.home = Path(self.temp.name) / "home"
        self.home.mkdir()
        self.project = self.new_project("proyecto")

    def tearDown(self):
        self.temp.cleanup()

    def new_project(self, name):
        project = Path(self.temp.name) / name
        project.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=project, check=True)
        (project / "app.py").write_text("x = 1\n", encoding="utf-8")
        return project

    def run_script(self, script, *arguments, code=0):
        result = subprocess.run([sys.executable, str(PACKAGE / script), "--home", str(self.home), *arguments],
                                env=ENV, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def install(self, *arguments, code=0):
        return self.run_script("instalar_global.py", *arguments, code=code)

    def files(self, folder):
        return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and ".git" not in p.parts)

    def settings(self):
        return json.loads((self.home / ".claude" / "settings.json").read_text(encoding="utf-8"))

    def hook(self, folder, command="git reset --hard"):
        """Ejecuta el hook de seguridad del settings del usuario, como lo hace Claude Code."""
        found = self.settings()["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        event = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}).encode()
        env = {**ENV, "CLAUDE_PROJECT_DIR": str(folder), "AGENTES_REGISTRO": str(folder / ".agentes" / "comprobacion")}
        return subprocess.run(["sh", "-c", found], input=event, cwd=folder, env=env, capture_output=True).returncode

    def test_dry_run_changes_nothing(self):
        self.install("--todo", "--simular")
        self.assertEqual(self.files(self.home), [])

    def test_install_leaves_agents_skills_and_support_in_the_user_folder(self):
        self.install("--python")
        names = self.files(self.home)
        for expected in (".claude/agents/analista.md", ".claude/agents/programador-python.md", ".claude/skills/orquestador/SKILL.md",
                         ".claude/skills/poc/SKILL.md", f"{SUPPORT}/tools/tdd.py", f"{SUPPORT}/hooks/puerta.py",
                         f"{SUPPORT}/hooks/seguridad.py", f"{SUPPORT}/formatos/poc.md", f"{SUPPORT}/rules/api.md",
                         f"{SUPPORT}/estilo/cencora-theme.css", f"{SUPPORT}/proyecto/AGENTS.md", f"{SUPPORT}/instalado-global.json"):
            self.assertIn(expected, names)
        self.assertNotIn(".claude/agents/programador-java.md", names)  # solo las tecnologías pedidas
        # nada que Claude Code cargue solo en todos los proyectos: ni reglas, ni AGENTS, ni CLAUDE.md del usuario
        self.assertFalse([n for n in names if n.startswith(".claude/rules/") or n in ("CLAUDE.md", ".claude/CLAUDE.md")])

    def test_only_the_hooks_go_to_user_settings_and_the_rest_is_kept(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude" / "settings.json").write_text(json.dumps({
            "model": "opus", "permissions": {"allow": ["Read"]},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo suyo"}]}]}}), encoding="utf-8")
        self.install("--python")
        data = self.settings()
        self.assertEqual(data["model"], "opus")
        self.assertEqual(data["permissions"], {"allow": ["Read"]})  # los permisos del usuario no se tocan
        commands = [h["command"] for g in data["hooks"]["PreToolUse"] for h in g["hooks"]]
        self.assertIn("echo suyo", commands)
        self.assertEqual(len([c for c in commands if "puerta.py" in c]), 2)
        self.assertTrue((self.home / ".claude" / "settings.json.antes-agentes").is_file())

    def test_reinstalling_does_not_duplicate_hooks(self):
        self.install("--python")
        first = self.settings()
        self.install("--python")
        self.assertEqual(self.settings(), first)

    def test_no_relative_project_paths_are_left_in_the_texts(self):
        self.install("--todo")
        bad = []
        for kind in ("agents", "skills"):
            for path in (self.home / ".claude" / kind).rglob("*.md"):
                if kind == "skills" and path.parts[-3:-1] != (kind, path.parent.name):
                    continue
                text = path.read_text(encoding="utf-8", errors="replace")
                bad += [f"{path.name}: {m}" for m in re.findall(r"(?<![\w/.-])(?:\.claude/(?:rules|formatos|ejemplos|hooks)/|tools/\w+\.py)", text)]
        for path in (self.home / SUPPORT / "rules").glob("*.md"):
            bad += re.findall(r"(?<![\w/.-])\.claude/(?:formatos|rules)/", path.read_text(encoding="utf-8", errors="replace"))
        self.assertEqual(bad[:5], [])
        self.assertIn(self.home.as_posix() + "/" + SUPPORT + "/formatos/", (self.home / ".claude/agents/analista.md").read_text(encoding="utf-8"))

    def test_every_path_the_agents_cite_exists(self):
        self.install("--todo")
        missing = set()
        for path in (self.home / ".claude" / "agents").glob("*.md"):
            for cited in re.findall(re.escape(self.home.as_posix()) + r"/\.claude/agentes/[\w./-]+?\.(?:md|py|css|json)", path.read_text(encoding="utf-8")):
                if not Path(cited).is_file():
                    missing.add(f"{path.name}: {cited}")
        self.assertEqual(sorted(missing)[:5], [])

    def test_activate_writes_only_the_project_part(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        names = self.files(self.project)
        self.assertEqual(names, [".agentes/instalado.json", ".claude/settings.json", ".gitignore", "AGENTS.md", "CLAUDE.md", "app.py"])
        project_settings = json.loads((self.project / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(list(project_settings), ["permissions"])  # los hooks son del usuario, no del proyecto
        self.assertEqual(json.loads((self.project / ".agentes/instalado.json").read_text(encoding="utf-8"))["modo"], "global")
        self.assertIn("/.claude/agentes/rules/", (self.project / "AGENTS.md").read_text(encoding="utf-8").replace("\\", "/"))
        status = subprocess.run(["git", "status", "--porcelain"], cwd=self.project, capture_output=True, text=True).stdout
        self.assertNotIn("AGENTS.md", status)  # no sube a git

    def test_the_hook_rejects_in_an_activated_project_and_does_nothing_elsewhere(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        other = self.new_project("otro")
        self.assertEqual(self.hook(self.project), 2)
        self.assertEqual(self.hook(self.project, "git status"), 0)
        self.assertEqual(self.hook(other), 0)

    def test_the_gate_looks_up_the_folders_above(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        sub = self.project / "src" / "dentro"
        sub.mkdir(parents=True)
        self.assertEqual(self.hook(sub), 2)

    def test_the_registry_hook_writes_in_the_project_only(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        other = self.new_project("otro")
        gate = self.home / SUPPORT / "hooks" / "puerta.py"
        event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Agent",
                            "tool_input": {"subagent_type": "analista", "prompt": "haz algo"}}).encode()
        for folder in (self.project, other):
            subprocess.run([sys.executable, str(gate), "registro"], input=event, cwd=folder, env={**ENV, "CLAUDE_PROJECT_DIR": str(folder)}, check=True)
        self.assertTrue((self.project / ".agentes" / "registro" / "conversaciones.jsonl").is_file())
        self.assertFalse((other / ".agentes").exists())

    def test_tools_work_from_the_project_without_touching_the_user_folder(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        before = self.files(self.home)
        (self.project / "x.css").write_text("a{color:red}\n", encoding="utf-8")
        tools = self.home / SUPPORT / "tools"
        style = subprocess.run([sys.executable, str(tools / "check_estilo.py"), "x.css"], cwd=self.project, env=ENV, capture_output=True, text=True, encoding="utf-8")
        self.assertIn("fuera de los tokens", style.stdout)  # encontró el tema en la carpeta del equipo
        subprocess.run([sys.executable, str(tools / "historial.py"), "--sin-html"], cwd=self.project, env=ENV, capture_output=True, check=True)
        self.assertTrue(list((self.project / "doc" / "revision").glob("historial-*.md")))  # escribe en el proyecto
        self.assertEqual(self.files(self.home), before)  # y no en la carpeta del usuario

    def test_activation_refuses_a_project_with_a_local_install_unless_migrating(self):
        local = subprocess.run([sys.executable, str(PACKAGE / "instalar.py"), str(self.project), *FAST],
                               env=ENV, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(local.returncode, 0, local.stdout + local.stderr)
        self.install("--python")
        out = self.install("--activar", str(self.project), *FAST, code=1)
        self.assertIn("EN LOCAL", out)
        self.install("--activar", str(self.project), "--migrar", *FAST)
        self.assertFalse((self.project / "tools").exists())
        self.assertFalse((self.project / ".claude" / "hooks").exists())
        self.assertEqual(json.loads((self.project / ".agentes/instalado.json").read_text(encoding="utf-8"))["modo"], "global")

    def test_the_project_uninstaller_works_on_an_activated_project(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        subprocess.run([sys.executable, str(PACKAGE / "desinstalar.py"), str(self.project)], env=ENV, check=True, capture_output=True)
        self.assertEqual(self.files(self.project) and [n for n in self.files(self.project) if not n.startswith(".agentes-copia")], ["app.py"])

    def test_deactivate_one_project(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        self.install("--desactivar", str(self.project))
        self.assertFalse((self.project / "AGENTS.md").exists())
        self.assertTrue((self.home / ".claude" / "agents" / "analista.md").is_file())  # el usuario sigue instalado

    def test_uninstall_leaves_the_user_as_it_was(self):
        (self.home / ".claude" / "agents").mkdir(parents=True)
        (self.home / ".claude" / "agents" / "mio.md").write_text("mi agente\n", encoding="utf-8")
        (self.home / ".claude" / "settings.json").write_text(json.dumps({"model": "opus"}), encoding="utf-8")
        self.install("--todo", "--activar", str(self.project), *FAST)
        out = self.run_script("desinstalar_global.py", "--proyectos")
        self.assertIn("hooks del equipo quitados", out)
        left = [n for n in self.files(self.home) if not n.startswith(".claude/agentes-copia") and n != ".claude/settings.json.antes-agentes"]
        self.assertEqual(left, [".claude/agents/mio.md", ".claude/settings.json"])
        self.assertEqual(json.loads((self.home / ".claude" / "settings.json").read_text(encoding="utf-8")), {"model": "opus"})
        self.assertFalse((self.project / "AGENTS.md").exists())
        self.assertTrue(list((self.home / ".claude").glob("agentes-copia-*")))  # nada se pierde

    def test_uninstall_deletes_the_settings_file_it_created(self):
        self.install("--python")
        self.run_script("desinstalar_global.py")
        self.assertFalse((self.home / ".claude" / "settings.json").exists())

    def test_uninstall_keeps_a_file_you_changed_and_says_which_projects_remain(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        mine = self.home / ".claude" / "agents" / "analista.md"
        mine.write_text(mine.read_text(encoding="utf-8") + "\nmi cambio\n", encoding="utf-8")
        out = self.run_script("desinstalar_global.py")
        self.assertTrue(mine.is_file())
        self.assertIn("sin tocar (lo has cambiado tú): .claude/agents/analista.md", out)
        self.assertIn(str(self.project), out)  # avisa de que sigue activado
        self.assertTrue((self.project / "AGENTS.md").is_file())

    def test_uninstall_without_installation_says_so(self):
        self.assertIn("No hay instalación global", self.run_script("desinstalar_global.py"))

    def test_uninstall_dry_run_changes_nothing(self):
        self.install("--python", "--activar", str(self.project), *FAST)
        before, project_before = self.files(self.home), self.files(self.project)
        self.run_script("desinstalar_global.py", "--simular", "--proyectos")
        self.assertEqual(self.files(self.home), before)
        self.assertEqual(self.files(self.project), project_before)

    def test_bad_user_settings_are_not_touched(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude" / "settings.json").write_text("{ esto no es json", encoding="utf-8")
        out = self.install("--python")
        self.assertIn("no es JSON estricto", out)
        self.assertEqual((self.home / ".claude" / "settings.json").read_text(encoding="utf-8"), "{ esto no es json")


if __name__ == "__main__":
    unittest.main()
