"""Pruebas de los temas de color (estilo/tema-*.css): contraste, tokens y validador. Uso: python pruebas/test_temas.py"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
STYLE = PACKAGE / "estilo"
THEMES = tuple(sorted(path.stem[5:] for path in STYLE.glob("tema-*.css") if path.stem != "tema-base"))  # los que haya: uno nuevo entra solo
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
STATES = ("success", "warning", "danger", "info")


def blocks(name):
    """Los tres bloques de un tema, en orden: claro, oscuro por el sistema y oscuro fijado. Cada uno, (selector, tokens)."""
    text = (STYLE / f"tema-{name}.css").read_text(encoding="utf-8")
    found = re.findall(r"(:root[^{]*)\{([^{}]*)\}", text)
    return [(selector.strip(), dict(re.findall(r"--cen-([\w-]+):\s*([^;]+);", body))) for selector, body in found]


def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first, second):
    """Contraste de WCAG 2 entre dos colores #rrggbb: de 1 (iguales) a 21 (negro sobre blanco)."""
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def pairs(t):
    """Lo que se lee o se distingue en un tema: (qué, color de delante, color de fondo, contraste mínimo)."""
    out = []
    for back in ("bg", "bg-alt", "surface", "primary-soft"):
        out += [(f"text/{back}", t["text"], t[back], 4.5), (f"heading/{back}", t["heading"], t[back], 4.5)]
    for back in ("bg", "bg-alt", "surface"):
        out += [(f"gray/{back}", t["gray"], t[back], 4.5), (f"link/{back}", t["link"], t[back], 4.5)]
    out += [("on-primary/primary", t["on-primary"], t["primary"], 4.5), ("on-primary/primary-hover", t["on-primary"], t["primary-hover"], 4.5),
            ("on-accent/accent", t["on-accent"], t["accent"], 4.5), ("on-accent/accent-hover", t["on-accent"], t["accent-hover"], 4.5),
            ("on-header/header-bg", t["on-header"], t["header-bg"], 4.5),
            ("primary/bg", t["primary"], t["bg"], 3), ("primary/surface", t["primary"], t["surface"], 3),
            ("accent/bg", t["accent"], t["bg"], 3), ("accent/surface", t["accent"], t["surface"], 3),
            ("gray/surface", t["gray"], t["surface"], 3)]
    for state in STATES:
        out += [(f"{state}/bg", t[state], t["bg"], 4.5), (f"{state}/surface", t[state], t["surface"], 4.5),
                (f"{state}/{state}-soft", t[state], t[f"{state}-soft"], 4.5), (f"text/{state}-soft", t["text"], t[f"{state}-soft"], 4.5)]
    out += [(f"on-header/portada {stop}", t["on-header"], stop, 4.5) for stop in re.findall(r"#[0-9a-f]{6}", t["grad-hero"])]
    return out


class ThemesTest(unittest.TestCase):
    def test_every_theme_has_light_and_dark_with_the_same_tokens(self):
        expected = None
        for name in THEMES:
            (light_selector, light), (system_selector, system), (fixed_selector, fixed) = blocks(name)
            self.assertEqual(light_selector, ":root", name)
            self.assertEqual(system_selector, ':root:not([data-theme="light"])', name)
            self.assertEqual(fixed_selector, ':root[data-theme="dark"]', name)
            self.assertEqual(system, fixed, f"{name}: los dos bloques del modo oscuro tienen que ser iguales")
            self.assertEqual(set(light), set(system), name)
            self.assertNotEqual(light["bg"], system["bg"], name)
            expected = expected or set(light)
            self.assertEqual(set(light), expected, f"{name}: no define los mismos tokens que los demás")
            text = (STYLE / f"tema-{name}.css").read_text(encoding="utf-8")
            self.assertIn("@media (prefers-color-scheme: dark)", text, name)
            self.assertEqual(re.findall(r"color-scheme:\s*(\w+);", text), ["light", "dark", "dark"], name)

    def test_contrast_is_enough_in_every_theme_and_mode(self):
        """AA: 4,5 en todo lo que se lee y 3 en lo que solo tiene que distinguirse del fondo."""
        for name in THEMES:
            (_, light), (_, dark), _ = blocks(name)
            for mode, tokens in (("claro", light), ("oscuro", dark)):
                for what, fore, back, minimum in pairs(tokens):
                    self.assertGreaterEqual(contrast(fore, back), minimum, f"{name} {mode}: {what} ({fore} sobre {back})")

    def test_themes_are_different_colours_and_the_validator_knows_them(self):
        primaries = [blocks(name)[0][1]["primary"] for name in THEMES]
        self.assertEqual(len(set(primaries)), len(THEMES))
        tool = (PACKAGE / "plantilla/tools/check_estilo.py").read_text(encoding="utf-8")
        declared = re.search(r"^TEMAS_COLOR = \(([^)]*)\)", tool, re.M).group(1)
        self.assertEqual(sorted(re.findall(r'"([\w-]+)"', declared)), list(THEMES), "TEMAS_COLOR no coincide con los archivos de estilo/")
        self.assertGreaterEqual(len(THEMES), 4)

    def test_base_has_no_colour_and_uses_only_tokens_that_exist(self):
        base = re.sub(r"/\*.*?\*/", "", (STYLE / "tema-base.css").read_text(encoding="utf-8"), flags=re.S)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(", base))
        defined = set(re.findall(r"--cen-([\w-]+)\s*:", base)) | set(blocks("oceano")[0][1])
        self.assertEqual(set(re.findall(r"var\(--cen-([\w-]+)\)", base)) - defined, set())
        sample = (STYLE / "muestra-temas.html").read_text(encoding="utf-8")
        for used in set(re.findall(r"cen-[a-z]+(?:--[a-z]+)?", " ".join(re.findall(r'class="([^"]*)"', sample)))):
            self.assertIn("." + used, base, f"la muestra usa .{used}, que no está en tema-base.css")


class ThemesInProjectTest(unittest.TestCase):
    def setUp(self):
        """Un proyecto con lo justo: los dos validadores y la carpeta de estilos, como los deja el instalador."""
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        (self.project / "tools").mkdir()
        for tool in ("check_estilo.py", "check_frontend.py"):
            shutil.copy2(PACKAGE / "plantilla/tools" / tool, self.project / "tools" / tool)
        shutil.copytree(STYLE, self.project / ".agentes/estilo")

    def tearDown(self):
        self.temp.cleanup()

    def tool(self, name, *arguments):
        result = subprocess.run([sys.executable, f"tools/{name}", *arguments], cwd=self.project, env=ENV,
                                capture_output=True, text=True, encoding="utf-8")
        return result.returncode, result.stdout + result.stderr

    def page(self, name, *sheets):
        links = "\n".join(f'<link rel="stylesheet" href="/css/{sheet}">' for sheet in sheets)
        (self.project / name).write_text(
            '<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width">\n'
            f"<title>Pedidos</title>\n{links}\n</head>\n<body>\n<main><h1>Pedidos</h1></main>\n</body>\n</html>\n", encoding="utf-8")
        return self.tool("check_estilo.py", name)

    def test_a_colour_theme_is_installed_and_accepted(self):
        code, out = self.tool("check_estilo.py", "--instalar", "static/css", "--tema", "bosque")
        self.assertEqual(code, 0, out)
        self.assertIn("tema-base.css", out)
        self.assertIn('data-theme="dark"', out)
        for name in ("tema-base.css", "tema-bosque.css"):
            self.assertEqual((self.project / "static/css" / name).read_bytes(), (STYLE / name).read_bytes())
        self.assertEqual(self.page("bien.html", "tema-base.css", "tema-bosque.css")[0], 0)
        for name, sheets, message in (("sin-color.html", ("tema-base.css",), "y solo uno"),
                                      ("dos-colores.html", ("tema-base.css", "tema-bosque.css", "tema-cereza.css"), "y solo uno"),
                                      ("sin-base.html", ("tema-bosque.css",), "necesita tema-base.css"),
                                      ("dos-temas.html", ("cencora-theme.css", "tema-base.css", "tema-bosque.css"), "dos temas a la vez"),
                                      ("ninguno.html", ("app.css",), "no carga")):
            code, out = self.page(name, *sheets)
            self.assertEqual(code, 1, name + out)
            self.assertIn(message, out, name)
        self.assertEqual(self.tool("check_estilo.py", "--instalar", "static/css", "--tema", "morado")[0], 2)  # no existe

    def test_a_modified_theme_is_rejected(self):
        self.tool("check_estilo.py", "--instalar", "static/css", "--tema", "oceano")
        copy = self.project / "static/css/tema-oceano.css"
        copy.write_bytes(copy.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))  # lo que hace git en Windows
        code, out = self.tool("check_estilo.py", "static/css/tema-oceano.css")
        self.assertEqual(code, 0, "cambiar solo el fin de línea no es modificar el tema: " + out)
        copy.write_text(copy.read_text(encoding="utf-8").replace("#1d4ed8", "#ff0000"), encoding="utf-8")
        code, out = self.tool("check_estilo.py", "static/css/tema-oceano.css")
        self.assertEqual(code, 1, out)
        self.assertIn("modificado", out)
        code, out = self.tool("check_estilo.py", "--instalar", "static/css", "--tema", "oceano")
        self.assertEqual(code, 1, out)  # no pisa lo que encuentra distinto

    def test_the_sample_page_follows_the_rules(self):
        folder = ".agentes/estilo/"
        code, out = self.tool("check_estilo.py", folder + "muestra-temas.html", folder + "muestra-temas.css")
        self.assertEqual(code, 0, out)
        self.assertIn("0 aviso(s)", out)
        code, out = self.tool("check_frontend.py", folder + "muestra-temas.html", folder + "muestra-temas.js")
        self.assertEqual(code, 0, out)
        sample = (STYLE / "muestra-temas.js").read_text(encoding="utf-8")
        for name in THEMES:
            self.assertIn(f"'{name}'", sample)
            self.assertIn(f'value="{name}"', (STYLE / "muestra-temas.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
