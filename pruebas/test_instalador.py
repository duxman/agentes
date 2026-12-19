"""Pruebas del instalador y el desinstalador. Uso: python pruebas/test_instalador.py"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
FAST = ("--sin-venv", "--sin-grafo")


class InstallerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name) / "proyecto"
        self.project.mkdir()
        self.git("init", "-q")
        self.write("app.py", "x = 1\n")
        self.write(".gitignore", "*.log\n")

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *arguments):
        return subprocess.run(["git", *arguments], cwd=self.project, check=True, capture_output=True, text=True).stdout

    def write(self, name, text):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_script(self, script, *arguments, code=0):
        result = subprocess.run([sys.executable, str(PACKAGE / script), str(self.project), *arguments],
                                env=ENV, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def files(self):
        return sorted(p.relative_to(self.project).as_posix() for p in self.project.rglob("*")
                      if p.is_file() and ".git" not in p.parts and not any(x.startswith(".agentes-copia") for x in p.parts))

    def untracked(self):
        return sorted(line[3:] for line in self.git("status", "--porcelain", "--untracked-files=all").splitlines())

    def test_dry_run_changes_nothing(self):
        before = self.files()
        self.run_script("instalar.py", "--simular")
        self.assertEqual(self.files(), before)

    def test_install_says_and_records_the_version(self):
        version = (PACKAGE / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertIn(f"Equipo de agentes {version}", self.run_script("instalar.py", *FAST))
        manifest = json.loads((self.project / ".agentes/instalado.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], version)

    def test_install_keeps_agents_out_of_git(self):
        self.run_script("instalar.py", *FAST)
        self.assertTrue((self.project / ".claude/hooks/seguridad.py").is_file())
        self.assertEqual(self.untracked(), [".gitignore", ".vscode/settings.json", "app.py"])
        self.run_script("instalar.py", *FAST)
        self.assertEqual((self.project / ".gitignore").read_text(encoding="utf-8").count(">>> equipo"), 1)

    def test_style_and_examples_are_installed(self):
        self.run_script("instalar.py", *FAST)
        for name in (".agentes/estilo/CENCORA-STYLE-GUIDE.md", ".agentes/estilo/cencora-theme.css",
                     ".agentes/estilo/TEMAS.md", ".agentes/estilo/tema-base.css", ".agentes/estilo/tema-grafito.css",
                     ".agentes/estilo/muestra-temas.html",
                     ".claude/ejemplos/plantilla-peticion.md", ".claude/ejemplos/version.json"):
            self.assertTrue((self.project / name).is_file(), name)
        result = subprocess.run([sys.executable, "tools/check_estilo.py", "--instalar", "static", "--tema", "grafito"], cwd=self.project,
                                env=ENV, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.project / "static/tema-grafito.css").is_file())
        result = subprocess.run([sys.executable, "tools/check_estilo.py", "--instalar", "static"], cwd=self.project,
                                env=ENV, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.project / "static/cencora-theme.css").is_file())

    def test_project_version_file_is_shared_and_kept(self):
        """.agentes/version.json lo escribe el proyecto: git lo ve y desinstalar no se lo lleva."""
        self.run_script("instalar.py", *FAST)
        self.write(".agentes/version.json", '{"sitios": []}\n')
        self.assertIn(".agentes/version.json", self.untracked())
        self.run_script("desinstalar.py")
        self.assertTrue((self.project / ".agentes/version.json").is_file())

    def technologies(self):
        """Tecnologías con programador y con reglas instalados en el proyecto."""
        claude = self.project / ".claude"
        agents = sorted(p.stem.removeprefix("programador-") for p in (claude / "agents").glob("programador-*.md"))
        rules = sorted({p.stem.split("-")[0] for p in (claude / "rules").glob("*.md")} - {"proceso", "interfaz", "observabilidad", "api"})
        return agents, rules

    def test_only_the_asked_technologies_are_installed(self):
        before = self.files()
        out = self.run_script("instalar.py", *FAST)
        self.assertIn("solo lo común", out)
        self.assertEqual(self.technologies(), ([], []))
        self.assertTrue((self.project / ".claude/agents/analista.md").is_file())
        self.assertTrue((self.project / ".claude/rules/proceso-comun.md").is_file())
        self.assertTrue((self.project / ".claude/rules/api.md").is_file())  # la regla de las API es común: va con cualquier tecnología

        self.run_script("instalar.py", "--java", *FAST)
        self.assertEqual(self.technologies(), (["java"], ["java"]))
        self.assertTrue((self.project / ".claude/rules/java-spring.md").is_file())

        self.run_script("instalar.py", "--arduino", *FAST)  # se suma: no quita Java
        self.assertEqual(self.technologies(), (["arduino", "java"], ["arduino", "java"]))
        out = self.run_script("instalar.py", *FAST)  # actualizar sin opciones conserva las dos
        self.assertIn("Tecnologías: java, arduino", out)
        self.assertEqual(self.technologies(), (["arduino", "java"], ["arduino", "java"]))
        self.assertEqual(self.untracked(), [".gitignore", ".vscode/settings.json", "app.py"])

        self.run_script("desinstalar.py")
        self.assertEqual([f for f in self.files() if f != ".vscode/settings.json"], before)

    def test_all_technologies(self):
        self.run_script("instalar.py", "--todo", *FAST)
        agents, rules = self.technologies()
        self.assertEqual(agents, ["arduino", "c", "frontend", "java", "oracle", "perl", "php", "power-automate", "python", "salesforce"])
        self.assertEqual(rules, ["arduino", "c", "frontend", "java", "oracle", "perl", "php", "power", "python", "salesforce"])
        self.assertTrue((self.project / ".claude/skills/apex/SKILL.md").is_file())
        self.assertTrue((self.project / ".claude/skills/platform-apex-generate/SKILL.md").is_file())

    def test_salesforce_brings_its_skills_and_the_rules_it_cites(self):
        skills = self.project / ".claude/skills"
        self.run_script("instalar.py", "--salesforce", *FAST)
        self.assertEqual(self.technologies(), (["salesforce"], ["frontend", "salesforce"]))  # reglas web sí, su programador no
        for skill in ("platform-apex-generate", "platform-apex-test-generate", "experience-lwc-generate"):
            for name in ("SKILL.md", "LICENSE"):
                self.assertTrue((skills / skill / name).is_file(), f"{skill}/{name}")
        bundled = {d.name for d in (PACKAGE / "skills/externas/salesforce").iterdir() if d.is_dir()}
        self.assertEqual(len({d.name for d in skills.iterdir() if d.is_dir()} & bundled), 23)  # el núcleo, no las 275
        self.assertFalse((skills / "service-omni-queue-deploy").exists())
        self.assertFalse((skills / "apex").exists())
        self.run_script("desinstalar.py")
        self.assertFalse((skills / "experience-lwc-generate").exists())

    def test_all_skills_flag_brings_every_salesforce_skill(self):
        self.run_script("instalar.py", "--salesforce", "--skills-todas", *FAST)
        skills = self.project / ".claude/skills"
        self.assertGreater(len([d for d in skills.iterdir() if d.is_dir()]), 275)
        self.assertTrue((skills / "service-omni-queue-deploy/SKILL.md").is_file())

    def test_legacy_c_is_one_letter_and_takes_only_its_own(self):
        """«c» es una sola letra: no debe arrastrar las reglas de otra tecnología ni las comunes que empiezan por c."""
        self.run_script("instalar.py", "--c", *FAST)
        self.assertEqual(self.technologies(), (["c"], ["c"]))
        rules = sorted(p.name for p in (self.project / ".claude/rules").glob("c*.md"))
        self.assertEqual(rules, ["c-basico.md", "c-isam.md", "c-pruebas.md", "c-sistema.md", "c.md"])
        self.assertTrue((self.project / ".claude/agents/cuestionador.md").is_file())  # común: sigue estando
        out = self.run_script("instalar.py", *FAST)
        self.assertIn("Tecnologías: c", out)

    def test_oracle_brings_its_skills_on_windows_too(self):
        """Son más de mil archivos: sus nombres no caben en una sola orden de git en Windows."""
        self.run_script("instalar.py", "--oracle", *FAST)
        self.assertEqual(self.technologies(), (["oracle"], ["oracle"]))
        self.assertTrue((self.project / ".claude/skills/apex/SKILL.md").is_file())
        self.assertEqual(self.untracked(), [".gitignore", ".vscode/settings.json", "app.py"])

    def test_user_files_are_respected(self):
        self.write("tools/estado.py", "# mio\n")
        self.write("CLAUDE.md", "# mio\n")
        out = self.run_script("instalar.py", *FAST)
        self.assertIn("CLAUDE.md", out)
        ignore = (self.project / ".gitignore").read_text(encoding="utf-8")
        self.assertNotIn("/CLAUDE.md", ignore)
        self.run_script("desinstalar.py")
        self.assertEqual((self.project / "tools/estado.py").read_text(encoding="utf-8"), "# mio\n")
        self.assertEqual((self.project / "CLAUDE.md").read_text(encoding="utf-8"), "# mio\n")

    def test_uninstall_leaves_project_as_before(self):
        self.write("doc/analisis/a.md", "# a\n")
        before = self.files()
        self.run_script("instalar.py", *FAST)
        self.run_script("desinstalar.py")
        self.assertEqual([f for f in self.files() if f != ".vscode/settings.json"], before)
        self.assertEqual((self.project / ".gitignore").read_text(encoding="utf-8"), "*.log\n")

    def test_old_package_is_detected_and_removed(self):
        def old(source, target):
            data = subprocess.run(["git", "show", f"antes-de-ligero:{source}"], cwd=PACKAGE, capture_output=True, check=True).stdout
            path = self.project / target
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        old("tools/guardia.py", "tools/guardia.py")
        old("raiz/.agentes/politica.json", ".agentes/politica.json")
        old("claude-code/.claude/settings.json", ".claude/settings.json")
        old("claude-code/CLAUDE.md", "CLAUDE.md")
        old("copilot/agents/orquestador.agent.md", ".github/agents/orquestador.agent.md")
        self.write(".github/workflows/ci.yml", "on: push\n")
        self.write("tools/ahora.py", "# mio, mismo nombre que uno viejo\n")
        self.write(".vscode/settings.json", json.dumps({"chat.defaultToCopilotHarness": False, "editor.tabSize": 2}))

        self.run_script("instalar.py", *FAST, code=1)
        self.run_script("instalar.py", *FAST, "--limpiar-viejo")
        for gone in ("tools/guardia.py", ".agentes/politica.json", ".github/agents/orquestador.agent.md"):
            self.assertFalse((self.project / gone).exists(), gone)
        self.assertEqual((self.project / "CLAUDE.md").read_text(encoding="utf-8").strip(), "@AGENTS.md")
        self.assertIn("seguridad", (self.project / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertTrue((self.project / "tools/ahora.py").is_file())
        self.assertTrue((self.project / ".github/workflows/ci.yml").is_file())
        settings = json.loads((self.project / ".vscode/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings, {"editor.tabSize": 2, "chat.useHooks": True})
        self.assertTrue(list(self.project.glob(".agentes-copia-*/tools/guardia.py")))

    def test_manual_copy_is_adopted_and_removed(self):
        shutil.copytree(PACKAGE / "plantilla", self.project, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        self.run_script("instalar.py", *FAST)
        self.assertNotIn("AGENTS.md", self.untracked())
        out = self.run_script("desinstalar.py")
        self.assertNotIn("Sin tocar", out)
        self.assertFalse((self.project / "tools").exists())

    def hooks(self):
        settings = json.loads((self.project / ".claude/settings.json").read_text(encoding="utf-8"))
        return [h for groups in settings["hooks"].values() for g in groups for h in g["hooks"]]

    def test_python_full_path(self):
        out = self.run_script("instalar.py", *FAST, "--orden-python", sys.executable)
        self.assertIn("comprobado: rechaza", out)
        self.assertTrue(all("python.exe -c" in h["command"] or "/python" in h["command"] for h in self.hooks()))
        self.run_script("instalar.py", *FAST)
        self.assertIn("/python", self.hooks()[0]["command"].lower())
        self.assertNotIn("sin tocar", self.run_script("instalar.py", *FAST))
        self.run_script("desinstalar.py")
        self.assertFalse((self.project / ".claude").exists())

    def test_python_launcher(self):
        if not shutil.which("py"):
            self.skipTest("no hay lanzador py")
        self.run_script("instalar.py", *FAST, "--orden-python", "py -3")
        self.assertTrue(all(h["command"].startswith("py -3 -c") for h in self.hooks()))
        self.assertIn("`py -3`", (self.project / "AGENTS.md").read_text(encoding="utf-8"))

    def test_bad_python_installs_nothing(self):
        self.run_script("instalar.py", *FAST, "--orden-python", "no-existe", code=1)
        self.assertFalse((self.project / ".claude").exists())

    def test_python_path_with_spaces(self):
        sys.path.insert(0, str(PACKAGE))
        import pythonorden

        data = (PACKAGE / "plantilla/.claude/settings.json").read_bytes()
        hook = json.loads(pythonorden.render(".claude/settings.json", data, '"C:/Mis Programas/python.exe"'))["hooks"]["Stop"][0]["hooks"][0]
        self.assertTrue(hook["command"].startswith('"C:/Mis Programas/python.exe" -c'))
        self.assertTrue(hook["windows"].startswith('& "C:/Mis Programas/python.exe" -c'))

    def test_update_retires_files_that_left_the_package(self):
        self.run_script("instalar.py", *FAST)
        sys.path.insert(0, str(PACKAGE))
        import instalar

        manifest = self.project / instalar.MANIFEST
        data = json.loads(manifest.read_text(encoding="utf-8"))
        for name in ("tools/retirado.py", "tools/tocado.py"):
            self.write(name, "x = 1\n")
            data["archivos"][name] = instalar.digest(self.project / name)
        self.write("tools/tocado.py", "x = 2\n")
        manifest.write_text(json.dumps(data), encoding="utf-8")
        self.run_script("instalar.py", *FAST)
        self.assertFalse((self.project / "tools/retirado.py").exists())
        self.assertTrue((self.project / "tools/tocado.py").exists())

    def test_own_agent_with_same_name_survives_uninstall(self):
        self.write(".claude/agents/programador-python.md", "# mio\n")
        self.run_script("instalar.py", *FAST)
        self.run_script("desinstalar.py")
        self.assertEqual((self.project / ".claude/agents/programador-python.md").read_text(encoding="utf-8"), "# mio\n")

    def test_tracked_files_are_reported(self):
        self.write("AGENTS.md", (PACKAGE / "plantilla/AGENTS.md").read_text(encoding="utf-8"))
        self.git("add", "AGENTS.md")
        self.run_script("instalar.py", *FAST)
        self.write(".claude/x", "x")
        self.git("add", "-f", ".claude/settings.json")
        self.assertIn("git rm --cached", self.run_script("instalar.py", *FAST))


if __name__ == "__main__":
    unittest.main()
