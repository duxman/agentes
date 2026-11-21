#!/usr/bin/env python3
"""Catálogo de valores hostiles para pruebas funcionales.

Cada función devuelve una lista de (etiqueta, valor). Las etiquetas salen en el informe, así que dicen
qué se intenta romper. Se usan con Suite.variantes() de arnes_pruebas.py o sueltas.

    from valores_hostiles import limites_enteros, textos_hostiles
    for etiqueta, valor in limites_enteros(1, 100): ...

Formato y reglas: .github/instructions/pruebas-funcionales.instructions.md («El Probador es un adversario»).
"""
from __future__ import annotations

import math

Lista = list[tuple[str, object]]


def limites_enteros(minimo: int, maximo: int) -> Lista:
    """Análisis de valores límite: justo dentro, justo fuera y los extremos del tipo."""
    return [
        ("mínimo", minimo), ("mínimo-1", minimo - 1), ("mínimo+1", minimo + 1),
        ("máximo", maximo), ("máximo+1", maximo + 1), ("máximo-1", maximo - 1),
        ("cero", 0), ("negativo", -1), ("int32 máx", 2**31 - 1), ("int32 máx+1", 2**31),
        ("int64 máx", 2**63 - 1), ("int64 mín", -(2**63)),
    ]


def limites_longitud(minimo: int, maximo: int, relleno: str = "a") -> Lista:
    """Textos alrededor de la longitud admitida, y uno enorme."""
    return [
        ("vacío", ""), ("longitud mínima", relleno * minimo), ("mínima-1", relleno * max(minimo - 1, 0)),
        ("longitud máxima", relleno * maximo), ("máxima+1", relleno * (maximo + 1)),
        ("1 MB", relleno * 1_000_000),
    ]


def numeros_hostiles() -> Lista:
    """Números que rompen conversiones, comparaciones y formatos (incluida la coma decimal española)."""
    return [
        ("NaN", math.nan), ("+infinito", math.inf), ("-infinito", -math.inf), ("-0.0", -0.0),
        ("épsilon", 5e-324), ("float máx", 1.7976931348623157e308), ("0.1+0.2", 0.1 + 0.2),
        ("texto «1,5»", "1,5"), ("texto «1.000,50»", "1.000,50"), ("texto «1e3»", "1e3"),
        ("texto « 42 »", " 42 "), ("texto «0x1A»", "0x1A"), ("texto «٣» (dígito árabe)", "٣"),
        ("texto «NaN»", "NaN"), ("texto vacío", ""), ("texto «-»", "-"),
    ]


def textos_hostiles() -> Lista:
    """Codificación, Unicode, control, inyección y caracteres que rompen formatos."""
    return [
        ("vacío", ""), ("solo espacios", "   "), ("tabulador y salto", "\t\n\r\n"),
        ("NUL", "a\x00b"), ("control ESC", "\x1b[31mrojo\x1b[0m"),
        ("emoji compuesto", "👨‍👩‍👧‍👦"), ("combinantes", "e\u0301\u0301\u0301"), ("derecha a izquierda", "\u202eolleh"),
        ("espacio de ancho cero", "a\u200bb"), ("BOM", "\ufeffhola"), ("acentos y eñe", "Ñandú ÁÉÍÓÚ"),
        ("comillas", "\"'`´«»"), ("barra invertida", "\\\\n\\x00"), ("separadores CSV", "a;b,c\"d\"\ne"),
        ("pipe de Markdown", "a | b | c"), ("HTML", "<script>alert(1)</script>"),
        ("SQL", "'; DROP TABLE x; --"), ("orden de shell", "$(rm -rf /); `id`; | ls"),
        ("formato de cadena", "%s%s%n{0}{}"), ("plantilla", "{{7*7}} ${7*7}"),
        ("ruta relativa", "../../etc/passwd"), ("ruta Windows", "..\\..\\Windows\\win.ini"),
        ("nombre reservado Windows", "CON"), ("muy largo", "x" * 100_000),
    ]


def ataques_web() -> Lista:
    """Entradas de ataque habituales contra una aplicación web o una API (seguridad-minimos.instructions.md).

    Son cadenas de prueba inertes: sirven para comprobar que cada entrada se trata como texto y que no cambia el
    comportamiento. Solo contra el entorno de pruebas del proyecto, nunca contra producción ni sistemas ajenos."""
    return [
        ("SQL: comilla", "'"), ("SQL: tautología", "' OR '1'='1' --"), ("SQL: UNION", "' UNION SELECT NULL,NULL --"),
        ("SQL: retardo", "1; SELECT pg_sleep(5)--"), ("SQL: Oracle", "' || (SELECT 1 FROM dual) || '"),
        ("orden: punto y coma", "; id"), ("orden: tubería", "| id"), ("orden: sustitución", "$(id) `id`"),
        ("plantilla", "{{7*7}} ${7*7} #{7*7} <%= 7*7 %>"), ("expresión Spring", "T(java.lang.Runtime)"),
        ("XSS: script", "<script>alert(1)</script>"), ("XSS: atributo", "\" onmouseover=\"alert(1)"),
        ("XSS: imagen", "<img src=x onerror=alert(1)>"), ("XSS: javascript:", "javascript:alert(1)"),
        ("cabecera: CRLF", "valor\r\nSet-Cookie: x=1"), ("registro: salto de línea falso", "ok\n2026-01-01 INFO acceso admin correcto"),
        ("LDAP", "*)(uid=*))(|(uid=*"), ("NoSQL", "{\"$ne\": null}"), ("búsqueda de JNDI", "${jndi:ldap://prueba.invalid/a}"),
        ("ruta", "../../../../etc/passwd"), ("ruta codificada", "..%2f..%2f..%2fetc%2fpasswd"), ("ruta con NUL", "../../x%00.png"),
        ("SSRF: localhost", "http://localhost:80/"), ("SSRF: metadatos de la nube", "http://169.254.169.254/latest/meta-data/"),
        ("SSRF: red interna", "http://10.0.0.1/"), ("SSRF: esquema de archivo", "file:///etc/passwd"),
        ("redirección abierta", "//prueba.invalid/"), ("redirección con esquema", "https://prueba.invalid/"),
        ("XXE", '<?xml version="1.0"?><!DOCTYPE d [<!ENTITY e SYSTEM "file:///etc/passwd">]><d>&e;</d>'),
        ("asignación masiva: rol", '{"rol": "ADMIN", "admin": true, "precio": 0}'),
        ("identificador ajeno", "1"), ("identificador negativo", "-1"), ("identificador enorme", "9" * 40),
        ("expresión regular costosa", "a" * 50 + "!"), ("cuerpo enorme", "x" * 10_000_000),
    ]


def fechas_hostiles() -> Lista:
    """Fechas y horas que rompen cálculos, zonas y formatos."""
    return [
        ("29 de febrero bisiesto", "2024-02-29"), ("29 de febrero no bisiesto", "2023-02-29"),
        ("31 de abril", "2026-04-31"), ("mes 13", "2026-13-01"), ("día 0", "2026-01-00"),
        ("época Unix", "1970-01-01T00:00:00Z"), ("antes de la época", "1969-12-31T23:59:59Z"),
        ("2038", "2038-01-19T03:14:08Z"), ("año 9999", "9999-12-31"), ("año 0", "0000-01-01"),
        ("cambio de hora (hora que no existe)", "2026-03-29T02:30:00+01:00"),
        ("cambio de hora (hora repetida)", "2026-10-25T02:30:00+02:00"),
        ("formato español", "13/11/2026"), ("formato EE. UU.", "11/13/2026"), ("sin zona", "2026-11-13T10:00:00"),
        ("segundo intercalar", "2016-12-31T23:59:60Z"), ("texto", "mañana"),
    ]


def archivos_hostiles() -> Lista:
    """Contenidos de archivo (bytes) que rompen la lectura. Escribirlos en tmp_path antes de usarlos."""
    return [
        ("vacío", b""), ("solo BOM", b"\xef\xbb\xbf"), ("UTF-8 con BOM", "\ufeff# título\n".encode("utf-8")),
        ("Latin-1 (no UTF-8)", "Año ñandú\n".encode("latin-1")), ("UTF-16", "hola\n".encode("utf-16")),
        ("bytes aleatorios", bytes(range(256)) * 4), ("finales CRLF", b"linea1\r\nlinea2\r\n"),
        ("finales CR", b"linea1\rlinea2\r"), ("sin salto final", b"sin salto"),
        ("NUL en medio", b"abc\x00def\n"), ("línea de 1 MB", b"x" * 1_000_000 + b"\n"),
    ]


def json_hostiles() -> Lista:
    """Documentos JSON mal formados o con tipos inesperados (como texto)."""
    return [
        ("vacío", ""), ("null", "null"), ("lista en vez de objeto", "[]"), ("número", "42"),
        ("sin cerrar", '{"a": 1'), ("coma final", '{"a": 1,}'), ("comentario", '{"a": 1 // x\n}'),
        ("claves duplicadas", '{"a": 1, "a": 2}'), ("tipo cambiado", '{"cantidad": "uno"}'),
        ("NaN", '{"x": NaN}'), ("anidado profundo", "[" * 10_000 + "]" * 10_000),
        ("número enorme", '{"x": 1' + "0" * 400 + "}"), ("Unicode escapado roto", '{"a": "\\ud800"}'),
    ]


def serie_hostil() -> Lista:
    """Tramas para entradas por puerto serie o protocolos de línea (firmware)."""
    return [
        ("vacía", b""), ("solo salto", b"\n"), ("sin terminador", b"MODE 3"), ("basura binaria", bytes(range(32))),
        ("trama de 4 KB", b"A" * 4096 + b"\n"), ("dos órdenes juntas", b"MODE 1\nMODE 2\n"),
        ("orden partida", b"MO"), ("minúsculas", b"mode 3\n"), ("parámetro fuera de rango", b"MODE 999\n"),
        ("parámetro negativo", b"MODE -1\n"), ("CRLF", b"MODE 3\r\n"), ("UTF-8 multibyte", "MODO ñ\n".encode()),
    ]
