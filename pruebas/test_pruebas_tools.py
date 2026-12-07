"""Pruebas del generador de pruebas de API y de la puerta de TDD. Uso: python pruebas/test_pruebas_tools.py"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "plantilla" / "tools"
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}

SPEC = {
    "openapi": "3.0.0",
    "info": {"title": "Pedidos"},
    "paths": {
        "/pedidos/{id}": {"get": {
            "parameters": [{"in": "path", "name": "id", "schema": {"type": "integer"}}],
            "responses": {"200": {}, "404": {}}}},
        "/pedidos": {"post": {
            "security": [{"bearer": []}],
            "requestBody": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Pedido"}}}},
            "responses": {"201": {}}}},
    },
    "components": {"schemas": {"Pedido": {"type": "object", "properties": {"cantidad": {"type": "integer", "example": 3}}}}},
}


def run(folder, script, *arguments):
    return subprocess.run([sys.executable, str(TOOLS / script), *arguments], cwd=folder, env=ENV, capture_output=True)


class ToolsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_postman_and_jmeter(self):
        (self.folder / "api.json").write_text(json.dumps(SPEC), encoding="utf-8")
        result = run(self.folder, "generar_pruebas_api.py", "api.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        collection = json.loads((self.folder / "pruebas/api/coleccion.postman.json").read_text(encoding="utf-8"))
        items = {i["request"]["method"]: i for i in collection["item"][0]["item"]}
        self.assertEqual(items["GET"]["request"]["url"], "{{baseUrl}}/pedidos/1")
        self.assertEqual(json.loads(items["POST"]["request"]["body"]["raw"]), {"cantidad": 3})
        self.assertIn("201", "".join(items["POST"]["event"][0]["script"]["exec"]))
        plan = ET.parse(self.folder / "pruebas/api/plan-carga.jmx")
        self.assertEqual(len(plan.findall(".//HTTPSamplerProxy")), 2)
        self.assertEqual(len(plan.findall(".//ResponseAssertion")), 2)

    def test_read_only(self):
        (self.folder / "api.json").write_text(json.dumps(SPEC), encoding="utf-8")
        run(self.folder, "generar_pruebas_api.py", "api.json", "--solo-lectura")
        plan = ET.parse(self.folder / "pruebas/api/plan-carga.jmx")
        self.assertEqual(len(plan.findall(".//HTTPSamplerProxy")), 1)

    def test_tdd_red_then_green_with_same_tests(self):
        document = self.folder / "doc" / "tareas" / "x.md"
        document.parent.mkdir(parents=True)
        document.write_text("# x\n", encoding="utf-8")
        test = self.folder / "test_x.py"
        test.write_text("import code_x\nassert code_x.VALUE == 1\n", encoding="utf-8")
        (self.folder / "code_x.py").write_text("VALUE = 0\n", encoding="utf-8")
        order = ["--", sys.executable, "test_x.py"]
        red = run(self.folder, "tdd.py", "rojo", "doc/tareas/x.md", "T-01", "--pruebas", "test_x.py", *order)
        self.assertEqual(red.returncode, 0, red.stdout)
        (self.folder / "code_x.py").write_text("VALUE = 1\n", encoding="utf-8")
        green = run(self.folder, "tdd.py", "verde", "doc/tareas/x.md", "T-01", *order)
        self.assertEqual(green.returncode, 0, green.stdout)
        test.write_text("pass\n", encoding="utf-8")
        cheat = run(self.folder, "tdd.py", "verde", "doc/tareas/x.md", "T-01", *order)
        self.assertEqual(cheat.returncode, 1, cheat.stdout)


if __name__ == "__main__":
    unittest.main()
