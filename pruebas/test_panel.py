"""Pruebas de plantilla/tools/panel.py con un proyecto de ejemplo."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plantilla" / "tools"))
import panel  # noqa: E402


def escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        (self.raiz / "doc").mkdir()

    def test_proyecto_vacio(self):
        d = panel.recopilar(self.raiz, sin_tokens=True)
        self.assertIsNone(d["funcionales"])
        self.assertIsNone(d["horas"])
        self.assertTrue(panel.generar(self.raiz, d).is_file())

    def test_datos(self):
        doc = self.raiz / "doc"
        escribir(doc / "analisis" / "a.md", "# A\n\n## Requisitos funcionales\n\n| ID | Requisito |\n|---|---|\n| RF-1 | Buscar |\n| RF-10 | Otro |\n\n"
                 "## Requisitos no funcionales\n\n| ID | Requisito medible |\n|---|---|\n| RNF-1 | 1 s |\n\n## UAT\n\n| ID | RF | Entonces |\n|---|---|---|\n| UAT-1 | RF-1 | ve |\n")
        escribir(doc / "tareas" / "t.md", "# Tareas\n\n## Fases\n\n| Fase | Objetivo | Estado |\n|---|---|---|\n| F1 | Base | en curso |\n\n"
                 "## Tablero\n\n| ID | Fase | Tarea | Rol | Nivel | Depende de | Estado |\n|---|---|---|---|---|---|---|\n"
                 "| T-01 | F1 | a | programador-python | normal | — | hecha |\n| T-02 | F1 | b | programador-python | normal | — | pendiente |\n")
        for sello, estado in (("2026-01-01T10:00:00", "falla"), ("2026-01-02T10:00:00", "pasa")):
            escribir(doc / "pruebas" / f"resultados-{sello[:10]}.json", json.dumps({"meta": {"suite": "s", "fecha": sello},
                     "resultados": [{"id": "PF-1", "caso": "c", "requisitos": ["RF-1", "UAT-1"], "estado": estado}]}))
        escribir(doc / "pruebas" / "unitarias.xml", '<testsuites><testsuite tests="3" failures="1" errors="0" skipped="0"/></testsuites>')
        filas = [{"fecha": "2026-01-01T10:00:00", "tipo": "encargo", "de": "orquestador", "a": "probador"},
                 {"fecha": "2026-01-01T10:30:00", "tipo": "entrega", "de": "probador", "a": "orquestador"}]
        escribir(self.raiz / ".agentes" / "registro" / "conversaciones.jsonl", "".join(json.dumps(f) + "\n" for f in filas))
        d = panel.recopilar(self.raiz, sin_tokens=True)
        self.assertEqual([r["estado"] for r in d["requisitos"]["rf"]], ["pasa", "pendiente"])
        self.assertEqual(d["requisitos"]["uat"][0]["estado"], "pasa")
        self.assertEqual((d["fases"][0]["hechas"], d["fases"][0]["total"]), (1, 2))
        self.assertEqual((d["funcionales"]["pasan"], d["funcionales"]["fallan"]), (1, 0))
        self.assertEqual((d["unitarias"]["pasan"], d["unitarias"]["fallan"]), (2, 1))
        self.assertAlmostEqual(d["horas"]["por_agente"]["probador"], 0.5)
        panel.generar(self.raiz, d)
        self.assertIn("window.PANEL", (doc / "panel" / "datos.js").read_text(encoding="utf-8"))

    def test_tokens_y_coste(self):
        reg = self.raiz / "logs"
        msg = {"type": "assistant", "timestamp": "2026-01-01T10:00:00Z",
               "message": {"id": "m1", "model": "modelo-x-1", "usage": {"input_tokens": 1000000, "output_tokens": 500000}}}
        escribir(reg / "s.jsonl", (json.dumps(msg) + "\n") * 2)
        t = panel.tokens(self.raiz, reg, {"modelos": {"modelo-x": {"entrada": 2, "salida": 10}}})
        self.assertEqual(t["total"], 1500000)
        self.assertAlmostEqual(t["coste"], 7.0)


if __name__ == "__main__":
    unittest.main()
