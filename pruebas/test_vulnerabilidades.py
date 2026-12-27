"""Pruebas de la revisión de vulnerabilidades, con servidores falsos de OSV, KEV y EPSS. Uso: python pruebas/test_vulnerabilidades.py"""

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
TOOL = PACKAGE / "plantilla" / "tools" / "check_vulnerabilidades.py"
AGENT = PACKAGE / "plantilla" / ".claude" / "agents" / "revisor.md"

DETALLES = {
    "GHSA-kev": {"id": "GHSA-kev", "aliases": ["CVE-2020-0001"], "summary": "Ejecución remota", "database_specific": {"severity": "MODERATE"},
                 "affected": [{"ranges": [{"events": [{"introduced": "0"}, {"fixed": "2.5.0"}]}]}]},
    "GHSA-alta": {"id": "GHSA-alta", "aliases": ["CVE-2020-0002"], "summary": "Inyección", "database_specific": {"severity": "HIGH"},
                  "affected": [{"ranges": [{"events": [{"fixed": "2.6.0"}]}]}]},
    "GHSA-baja": {"id": "GHSA-baja", "aliases": ["CVE-2020-0003"], "summary": "Fuga menor", "database_specific": {"severity": "LOW"}, "affected": []},
}


class Falso(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def responder(self, datos):
        cuerpo = json.dumps(datos).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_POST(self):
        consulta = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        salida = []
        for q in consulta["queries"]:
            hay = q["package"]["name"] == "jinja2" and q["version"] == "2.4.1"
            salida.append({"vulns": [{"id": i} for i in ("GHSA-kev", "GHSA-alta", "GHSA-baja")] if hay else []})
        self.responder({"results": salida})

    def do_GET(self):
        if self.path.startswith("/v1/vulns/"):
            self.responder(DETALLES[self.path.rsplit("/", 1)[1]])
        elif self.path.startswith("/kev"):
            self.responder({"vulnerabilities": [{"cveID": "CVE-2020-0001", "dueDate": "2020-02-01", "requiredAction": "Actualizar"}]})
        elif self.path.startswith("/epss"):
            self.responder({"data": [{"cve": "CVE-2020-0003", "epss": "0.5"}]})
        else:
            self.send_error(404)


class VulnerabilidadesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = HTTPServer(("127.0.0.1", 0), Falso)
        cls.url = f"http://127.0.0.1:{cls.servidor.server_port}"
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.proyecto = Path(self.temp.name)
        (self.proyecto / "requirements.txt").write_text("jinja2==2.4.1\nrequests>=2.0\n# comentario\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_tool(self, *args, osv=None):
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "AGENTES_OSV_URL": osv or self.url,
               "AGENTES_KEV_URL": self.url + "/kev", "AGENTES_EPSS_URL": self.url + "/epss"}
        r = subprocess.run([sys.executable, str(TOOL), str(self.proyecto), *args], capture_output=True, env=env)
        return r.returncode, r.stdout.decode("utf-8") + r.stderr.decode("utf-8")

    def test_priorities_follow_kev_severity_and_epss(self):
        code, out = self.run_tool()
        self.assertEqual(code, 1, out)
        lineas = {l.split(":")[1].split()[0]: l for l in out.splitlines() if "GHSA" in l and ":" in l}
        self.assertTrue(lineas["GHSA-kev"].startswith("AHORA"), out)
        self.assertIn("EN KEV", lineas["GHSA-kev"])
        self.assertIn("corrige en 2.5.0", lineas["GHSA-kev"])
        self.assertTrue(lineas["GHSA-alta"].startswith("ANTES DE LIBERAR"), out)
        self.assertTrue(lineas["GHSA-baja"].startswith("ANTES DE LIBERAR"), "EPSS alto sube un aviso de gravedad baja")
        self.assertLess(out.index("GHSA-kev"), out.index("GHSA-alta"))

    def test_unpinned_dependencies_are_not_called_clean(self):
        code, out = self.run_tool()
        self.assertIn("NO COMPROBABLE", out)
        self.assertIn("requests", out)

    def test_clean_project_exits_zero(self):
        (self.proyecto / "requirements.txt").write_text("flask==3.0.0\n", encoding="utf-8")
        code, out = self.run_tool()
        self.assertEqual(code, 0, out)
        self.assertIn("0 aviso(s)", out)

    def test_unreachable_source_is_never_reported_as_clean(self):
        code, out = self.run_tool(osv="http://127.0.0.1:9")
        self.assertEqual(code, 3, out)
        self.assertIn("NO CONSULTADO", out)
        self.assertNotIn("sin vulnerabilidades", out.lower())

    def test_inventory_reads_npm_maven_and_gradle(self):
        (self.proyecto / "package-lock.json").write_text(json.dumps({"packages": {"": {}, "node_modules/lodash": {"version": "4.17.15"}}}), encoding="utf-8")
        (self.proyecto / "pom.xml").write_text("<project><properties><v>1.2.3</v></properties><dependencies>"
                                               "<dependency><groupId>g</groupId><artifactId>a</artifactId><version>${v}</version></dependency>"
                                               "<dependency><groupId>g</groupId><artifactId>b</artifactId></dependency></dependencies></project>", encoding="utf-8")
        (self.proyecto / "build.gradle").write_text("implementation 'org.x:y:9.9.9'\n", encoding="utf-8")
        code, out = self.run_tool("--solo-inventario")
        self.assertEqual(code, 0, out)
        for esperado in ("npm\tlodash\t4.17.15", "Maven\tg:a\t1.2.3", "Maven\torg.x:y\t9.9.9", "NO COMPROBABLE\tg:b"):
            self.assertIn(esperado, out)

    def test_dependencies_already_downloaded_are_skipped(self):
        carpeta = self.proyecto / "node_modules" / "x"
        carpeta.mkdir(parents=True)
        (carpeta / "requirements.txt").write_text("jinja2==2.4.1\n", encoding="utf-8")
        code, out = self.run_tool("--solo-inventario")
        self.assertEqual(out.count("jinja2"), 1, out)

    def tabla(self):
        return (self.proyecto / "doc" / "seguridad" / "vulnerabilidades.md").read_text(encoding="utf-8")

    def test_table_is_written_and_keeps_manual_and_discarded_rows(self):
        self.run_tool("--escribir")
        ruta = self.proyecto / "doc" / "seguridad" / "vulnerabilidades.md"
        self.assertEqual(self.tabla().count("| abierta |"), 3)
        texto = self.tabla().replace("| abierta | ANTES DE LIBERAR | jinja2 |  |", "| descartada | ANTES DE LIBERAR | jinja2 | no se usa |", 1)
        ruta.write_text(texto + "| CVE-2000-1 | alta | Base de datos | abierta | AHORA |  | enlace |\n", encoding="utf-8")
        self.run_tool("--escribir")
        self.assertIn("| descartada | ANTES DE LIBERAR | jinja2 | no se usa |", self.tabla())
        self.assertIn("CVE-2000-1", self.tabla())
        (self.proyecto / "requirements.txt").write_text("jinja2==9.0.0\n", encoding="utf-8")
        self.run_tool("--escribir", osv="http://127.0.0.1:9")
        self.assertNotIn("| corregida |", self.tabla())
        self.run_tool("--escribir")
        self.assertEqual(self.tabla().count("| corregida |"), 2)
        self.assertIn("| descartada |", self.tabla())
        self.assertIn("| CVE-2000-1 | alta | Base de datos | abierta |", self.tabla())

    def test_no_table_when_nothing_could_be_consulted(self):
        self.run_tool("--escribir", osv="http://127.0.0.1:9")
        self.assertFalse((self.proyecto / "doc" / "seguridad" / "vulnerabilidades.md").exists())

    def test_the_reviewer_always_checks_vulnerabilities(self):
        texto = AGENT.read_text(encoding="utf-8")
        for esperado in ("WebFetch", "check_vulnerabilidades.py", "siempre", "no consultado"):
            self.assertIn(esperado, texto)
        self.assertTrue((PACKAGE / "plantilla/.claude/formatos/vulnerabilidades.md").is_file())


if __name__ == "__main__":
    unittest.main()
