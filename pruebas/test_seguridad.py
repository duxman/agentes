"""Pruebas del hook de seguridad. Uso: python pruebas/test_seguridad.py"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROJECT = REPO / "plantilla"
HOOK = PROJECT / ".claude" / "hooks" / "seguridad.py"

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["AGENTES_REGISTRO"] = tempfile.mkdtemp()

# Se construyen por partes para que el propio hook no rechace este archivo.
AWS = "AKIA" + "ABCDEFGHIJKLMNOP"
PEM = "-----BEGIN RSA " + "PRIVATE KEY-----"
PWD = "Zx9" + "qLm2vTr8"


def run(tool, tool_input):
    event = {"tool_name": tool, "tool_input": tool_input, "cwd": str(PROJECT)}
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(PROJECT)}
    return subprocess.run(
        [sys.executable, str(HOOK)], input=json.dumps(event).encode(), env=env, capture_output=True
    )


def cmd(command):
    return ("Bash", {"command": command})


def write(path, content, tool="Write"):
    return (tool, {"file_path": path, "content": content})


BLOCK = [
    cmd("rm -rf /"),
    cmd("rm -rf ~"),
    cmd("rm -rf ~/proyectos"),
    cmd("rm -rf .."),
    cmd("rm -rf ."),
    cmd("rm -rf *"),
    cmd("rm -rf .git"),
    cmd("rm -rf $HOME/x"),
    cmd("cd build && rm -fr ../../otro"),
    ("PowerShell", {"command": "Remove-Item -Recurse -Force C:\\Users"}),
    ("PowerShell", {"command": "rmdir /s /q C:\\datos"}),
    cmd("git reset --hard HEAD~1"),
    cmd("git push --force origin main"),
    cmd("git push -f"),
    cmd("git push origin +main"),
    cmd("cat .env"),
    cmd("type config\\secrets\\db.txt"),
    ("PowerShell", {"command": "Get-Content .env.production"}),
    cmd("echo x > .claude/settings.json"),
    cmd("rm .claude/hooks/seguridad.py"),
    ("Read", {"file_path": "C:\\proyecto\\.env"}),
    ("read_file", {"filePath": "certs/server.pem"}),
    write(".claude/settings.json", "{}"),
    write(".claude/hooks/seguridad.py", "pass"),
    ("Edit", {"file_path": ".github/hooks/x.json", "new_string": "{}"}),
    write("app.py", f'key = "{AWS}"'),
    write("app.py", PEM),
    write("app.py", f'DB_PASSWORD = "{PWD}"'),
    write("config.yml", f"api_key: '{PWD}'"),
    ("create_file", {"filePath": "a.py", "content": f'token = "{PWD}"'}),
    ("replace_string_in_file", {"filePath": ".claude/settings.json", "newString": "{}"}),
    ("multi_replace", {"replacements": [{"filePath": "a.py", "newString": f'secret="{PWD}"'}]}),
    ("apply_patch", {"input": "*** Begin Patch\n*** Update File: .env\n+A=1\n*** End Patch"}),
]

ALLOW = [
    cmd("ls -la"),
    cmd("git status && git add -A && git commit -m 'añade .env al gitignore'"),
    cmd("git push origin main"),
    cmd("git push --force-with-lease origin rama"),
    cmd("git push -u origin rama"),
    cmd("git reset HEAD archivo.py"),
    cmd("rm -rf build dist"),
    cmd("rm -rf ./node_modules"),
    cmd("rm -rf build/*"),
    cmd("rm -rf /tmp/pruebas"),
    cmd("rm archivo.txt"),
    ("PowerShell", {"command": "Remove-Item -Recurse -Force .\\__pycache__"}),
    cmd("cat .env.example"),
    cmd("python -m pytest -q"),
    cmd("grep -rn process.env src"),
    cmd("source .venv/bin/activate"),
    cmd("cat .claude/settings.json"),
    ("Read", {"file_path": ".env.example"}),
    ("Read", {"file_path": ".claude/hooks/seguridad.py"}),
    ("Grep", {"pattern": "password", "path": "src"}),
    write(".env.example", "API_KEY="),
    write("app.py", 'password = os.environ["DB_PASSWORD"]'),
    write("test_app.py", 'password = "changeme123"'),
    write("login.html", '<input type="password" name="password">'),
    write("auth.py", 'TOKEN_URL = "https://login.example.com/token"'),
    write("auth.py", 'password_field = "password_input"'),
    write("src/environment.py", "x = 1"),
    ("Task", {"prompt": "revisa el codigo"}),
]


class HookTest(unittest.TestCase):
    def test_blocks(self):
        for tool, data in BLOCK:
            with self.subTest(tool=tool, data=data):
                result = run(tool, data)
                self.assertEqual(result.returncode, 2, result.stderr)

    def test_allows(self):
        for tool, data in ALLOW:
            with self.subTest(tool=tool, data=data):
                result = run(tool, data)
                self.assertEqual((result.returncode, result.stderr), (0, b""))

    def test_copilot_camel_case(self):
        event = {"toolName": "bash", "toolArgs": json.dumps({"command": "git reset --hard"})}
        result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event).encode(), capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_garbage_input_does_not_block(self):
        result = subprocess.run([sys.executable, str(HOOK)], input=b"no es json", capture_output=True)
        self.assertEqual(result.returncode, 0)

    def test_configured_command(self):
        """La orden de settings.json funciona en bash y en PowerShell."""
        settings = json.loads((PROJECT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        command = settings["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        event = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git reset --hard"}}).encode()
        shells = [["bash", "-c", command]]
        if os.name == "nt":
            shells = [
                ["powershell", "-NoProfile", "-Command", command + "; exit $LASTEXITCODE"],
                [r"C:\Program Files\Git\bin\bash.exe", "-c", command],
            ]
        for shell in shells:
            with self.subTest(shell=shell[0]):
                env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
                from_root = subprocess.run(shell, input=event, cwd=PROJECT, env=env, capture_output=True)
                self.assertEqual(from_root.returncode, 2, from_root.stderr)
                env["CLAUDE_PROJECT_DIR"] = str(PROJECT)
                from_sub = subprocess.run(shell, input=event, cwd=PROJECT / ".claude", env=env, capture_output=True)
                self.assertEqual(from_sub.returncode, 2, from_sub.stderr)


if __name__ == "__main__":
    unittest.main()
