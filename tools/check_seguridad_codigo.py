#!/usr/bin/env python3
"""Revisa el código de una aplicación empresarial en busca de lo que se ve sin ejecutarla.

    py -3 tools/check_seguridad_codigo.py [carpeta]            # por defecto, la actual
    py -3 tools/check_seguridad_codigo.py --sin-autenticacion  # solo si el usuario decidió que no hay login

Mira Java, Python y SQL de Oracle (no firmware). Es una red de seguridad heurística: no sustituye a la
revisión del Cuestionador ni a las pruebas SEG-n. Reglas: .github/instructions/seguridad-minimos.instructions.md,
acceso-empresa.instructions.md (token y aislamiento por cliente) y observabilidad.instructions.md. Solo biblioteca estándar. Sale con 1 si hay errores; los avisos no hacen fallar.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

EXT = {".java", ".py", ".sql", ".pks", ".pkb", ".xml", ".gradle", ".kts", ".yml", ".yaml", ".properties"}
SALTAR = {".git", ".github", ".claude", ".agentes", "tools", "node_modules", "target", "build", "venv", ".venv", "__pycache__",
          "doc", "graphify-out", "dist", ".idea", ".gradle"}
SENSIBLE = r"(password|passwd|pwd|token|secret|api[_-]?key|clave|contraseña|authorization|cookie|jsessionid)"
LOG_JAVA = re.compile(r"\b(log|logger|LOG|LOGGER)\w*\.(trace|debug|info|warn|error)\s*\(.*" + SENSIBLE, re.I)
LOG_PY = re.compile(r"\b(log|logger|logging)\w*\.(debug|info|warning|warn|error|exception|critical)\s*\(.*" + SENSIBLE, re.I)
SECRETO = re.compile(r"""(?i)\b(password|passwd|pwd|secret|api[_-]?key|token)\w*\s*[:=]\s*["'][^"'\s${}]{4,}["']""")
AMBITO = r"(cliente|client|customer|tenant|seccion|sección|section)(_?id|Id|_?code|_?codigo)?"
AMBITO_JAVA = re.compile(r"@(RequestParam|PathVariable|RequestHeader)\b[^)]*\)?\s*(final\s+)?[\w<>]+\s+" + AMBITO + r"\b|"
                         r"@(RequestParam|PathVariable|RequestHeader)\(\s*(value\s*=\s*|name\s*=\s*)?\"" + AMBITO + r"\"", re.I)
AMBITO_PY = re.compile(r"request\.(args|form|values|json|GET|POST|headers|query_params|path_params|cookies)\b.*[\"']" + AMBITO + r"[\"']", re.I)
CABECERA_IDENTIDAD = re.compile(r"[\"'](x-(user|usuario|user-id|cliente|client|customer|tenant|roles?|seccion))[\"']", re.I)
PLACEHOLDER = re.compile(r"(?i)(changeme|example|ejemplo|placeholder|xxxx|\*{3,}|<.*>|your[_-]|test|dummy)")


def es_prueba(ruta: Path) -> bool:
    p = ruta.as_posix().lower()
    return "/test/" in p or "/tests/" in p or ruta.name.startswith("test_") or ruta.name.endswith(("test.java", "tests.java", "_test.py"))


def archivos(base: Path):
    for p in sorted(base.rglob("*")):
        if p.is_file() and p.suffix.lower() in EXT and not (set(p.relative_to(base).parts[:-1]) & SALTAR):
            yield p


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", nargs="?", default=".")
    ap.add_argument("--acceso-empresa", action="store_true",
                    help="solo si el usuario activó acceso-empresa.instructions.md: aislamiento por cliente, VPD y mínimo privilegio")
    ap.add_argument("--sin-autenticacion", action="store_true", help="el análisis dice, por decisión del usuario, que no hay login")
    a = ap.parse_args()
    base = Path(a.carpeta)
    if not base.is_dir():
        print(f"No existe {base}", file=sys.stderr)
        return 2
    errores: list[str] = []
    avisos: list[str] = []
    hay_controlador = hay_seguridad_java = hay_web_py = hay_auth_py = hay_limite = False
    n = 0
    for p in archivos(base):
        try:
            texto = p.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        n += 1
        rel = p.relative_to(base).as_posix()
        prueba = es_prueba(p)
        ext = p.suffix.lower()
        if ext in {".xml", ".gradle", ".kts"} and ("spring-boot-starter-security" in texto or "security-oauth2" in texto):
            hay_seguridad_java = True
        if re.search(r"(?i)bucket4j|RateLimiter|slowapi|flask_limiter|Flask-Limiter|throttl|ratelimit|rate_limit|\.limiter", texto) or (ext in {".xml", ".gradle", ".kts"} and re.search(r"(?i)bucket4j|resilience4j|ratelimit", texto)):
            hay_limite = True
        if ext == ".java":
            if re.search(r"@(Rest)?Controller\b", texto) and not prueba:
                hay_controlador = True
            if re.search(r"SecurityFilterChain|@EnableWebSecurity|@EnableMethodSecurity", texto):
                hay_seguridad_java = True
        if ext == ".py" and not prueba:
            if re.search(r"^\s*(from|import)\s+(fastapi|flask|django|starlette|aiohttp)\b", texto, re.M):
                hay_web_py = True
            if re.search(r"(?i)login|authenticat|jwt|oauth|oidc|permission_required|login_required|Security\(|HTTPBearer|OAuth2", texto):
                hay_auth_py = True
        if prueba:
            continue
        for i, linea in enumerate(texto.splitlines(), 1):
            donde = f"{rel}:{i}"
            if ext == ".java":
                if LOG_JAVA.search(linea):
                    errores.append(f"{donde}: parece registrar un dato sensible (contraseña, token, clave…)")
                if "NoOpPasswordEncoder" in linea:
                    errores.append(f"{donde}: NoOpPasswordEncoder guarda contraseñas en claro")
                if re.search(r"System\.(out|err)\.print|\.printStackTrace\(", linea):
                    avisos.append(f"{donde}: System.out o printStackTrace en lugar del log")
                if re.search(r"csrf\s*\(.*disable|csrf\.disable|AbstractHttpConfigurer::disable", linea):
                    avisos.append(f"{donde}: CSRF desactivado; ¿hay un motivo escrito (API sin estado con token)?")
                if re.search(r"MessageDigest\.getInstance\(\s*\"(MD5|SHA-?1)\"", linea):
                    avisos.append(f"{donde}: MD5 o SHA-1; no valen para contraseñas ni para firmas")
                if re.search(r"(?i)\"\s*(select|insert|update|delete)\b[^\"]*\"\s*\+|String\.format\(\s*\"\s*(select|insert|update|delete)\b|createStatement\(", linea):
                    errores.append(f"{donde}: consulta SQL concatenada o con Statement: usa parámetros (inyección SQL)")
                if re.search(r"Runtime\.getRuntime\(\)\.exec\(|new ProcessBuilder\(", linea) and re.search(r"\+|String\.format", linea):
                    errores.append(f"{donde}: orden del sistema construida con concatenación (inyección de órdenes)")
                if re.search(r"new ObjectInputStream\(", linea):
                    avisos.append(f"{donde}: ObjectInputStream; no se deserializan datos ajenos")
                if re.search(r"@CrossOrigin\(\s*(origins\s*=\s*)?\"\*\"|allowedOrigins\(\s*\"\*\"|setAllowedOrigins\(.*\"\*\"", linea):
                    errores.append(f"{donde}: CORS abierto a cualquier origen (*)")
                if re.search(r"anyRequest\(\)\.permitAll\(\)|requestMatchers\(\s*\"/\*\*\"\s*\)\.permitAll", linea):
                    errores.append(f"{donde}: toda la aplicación pública (permitAll); la regla es denegar por defecto")
                if re.search(r"parseUnsecuredClaims|parseClaimsJwt\(|\.unsecured\(\)|Algorithm\.none\(\)", linea):
                    errores.append(f"{donde}: token JWT leído sin comprobar la firma; valida firma, emisor, audiencia y caducidad")
                if a.acceso_empresa and AMBITO_JAVA.search(linea):
                    avisos.append(f"{donde}: cliente, sección o tenant que llega de la petición; el ámbito sale de los permisos del usuario y esto solo filtra dentro de él (acceso-empresa)")
                if re.search(r"\"\s*\+\s*\w+.*\.(setHeader|sendRedirect)\(|sendRedirect\(\s*request\.getParameter", linea):
                    avisos.append(f"{donde}: redirección o cabecera con un dato de entrada (redirección abierta, inyección de cabecera)")
            elif ext == ".py":
                if LOG_PY.search(linea):
                    errores.append(f"{donde}: parece registrar un dato sensible (contraseña, token, clave…)")
                if re.search(r"verify\s*=\s*False", linea):
                    errores.append(f"{donde}: verify=False desactiva la comprobación de TLS")
                if re.search(r"shell\s*=\s*True", linea):
                    errores.append(f"{donde}: shell=True; usa una lista de argumentos")
                if re.search(r"(?<![\w.])(eval|exec)\(", linea):
                    errores.append(f"{donde}: eval o exec")
                if re.search(r"^\s*print\(", linea):
                    avisos.append(f"{donde}: print en lugar del log")
                if re.search(r"hashlib\.(md5|sha1)\(", linea):
                    avisos.append(f"{donde}: MD5 o SHA-1; no valen para contraseñas ni para firmas")
                if re.search(r"(?i)\.execute\(\s*f[\"']|\.execute\(\s*[\"'][^\"']*[\"']\s*(%|\+|\.format)", linea):
                    errores.append(f"{donde}: consulta SQL construida con f-string, % o concatenación: usa parámetros (inyección SQL)")
                if re.search(r"os\.system\(|os\.popen\(", linea):
                    errores.append(f"{donde}: os.system u os.popen; usa subprocess con lista de argumentos")
                if re.search(r"pickle\.loads?\(|marshal\.loads?\(|yaml\.load\((?!.*Safe)(?!.*safe)", linea):
                    errores.append(f"{donde}: deserialización insegura (pickle, marshal o yaml.load): ejecuta código si el dato es ajeno")
                if re.search(r"allow_origins\s*=\s*\[\s*[\"']\*[\"']|CORS_ALLOW_ALL_ORIGINS\s*=\s*True|Access-Control-Allow-Origin[\"']\s*[:,]\s*[\"']\*", linea):
                    errores.append(f"{donde}: CORS abierto a cualquier origen (*)")
                if re.search(r"DEBUG\s*=\s*True|debug\s*=\s*True|app\.run\(.*debug\s*=\s*True", linea):
                    avisos.append(f"{donde}: modo depuración activado; no puede llegar a producción")
                if re.search(r"[\"']verify_signature[\"']\s*:\s*False|verify\s*=\s*False.*jwt|jwt\.decode\(.*algorithms\s*=\s*\[\s*[\"']none", linea, re.I):
                    errores.append(f"{donde}: token JWT decodificado sin comprobar la firma; valida firma, emisor, audiencia y caducidad")
                if a.acceso_empresa and AMBITO_PY.search(linea):
                    avisos.append(f"{donde}: cliente, sección o tenant que llega de la petición; el ámbito sale de los permisos del usuario y esto solo filtra dentro de él (acceso-empresa)")
                if re.search(r"requests\.(get|post|put|delete|request)\(\s*(request|req|input|f[\"'])", linea):
                    avisos.append(f"{donde}: petición saliente con un destino que puede venir de fuera (SSRF); valida contra una lista permitida")
                if not re.search(r"timeout\s*=", linea) and re.search(r"requests\.(get|post|put|delete)\(", linea):
                    avisos.append(f"{donde}: petición saliente sin timeout")
            elif ext in {".sql", ".pks", ".pkb"}:
                if re.search(r"(?i)execute\s+immediate\s+.*\|\|", linea) and "dbms_assert" not in linea.lower():
                    errores.append(f"{donde}: EXECUTE IMMEDIATE con concatenación: usa variables de enlace (USING) o DBMS_ASSERT para los identificadores")
                if re.search(r"(?i)&P\d+_\w+\.", linea) and re.search(r"(?i)\b(select|where|from)\b", linea):
                    errores.append(f"{donde}: sustitución &ITEM. dentro de una consulta de APEX: usa la variable de enlace :ITEM")
                if a.acceso_empresa and re.search(r"(?i)exempt\s+access\s+policy", linea):
                    errores.append(f"{donde}: EXEMPT ACCESS POLICY salta VPD y el aislamiento por cliente; el usuario de la aplicación no lo tiene")
                if a.acceso_empresa and re.search(r"(?i)\bgrant\b.*\bto\s+public\b", linea):
                    avisos.append(f"{donde}: GRANT ... TO PUBLIC; mínimo privilegio: concede a un rol o un usuario concreto")
                if re.search(r"(?i)\bgrant\s+(all|dba)\b|\bidentified\s+by\s+['\"]?\w+", linea):
                    avisos.append(f"{donde}: privilegio excesivo o contraseña escrita en el SQL; mínimo privilegio y credenciales fuera del repositorio")
            if a.acceso_empresa and ext in {".java", ".py"} and CABECERA_IDENTIDAD.search(linea):
                avisos.append(f"{donde}: cabecera de identidad inventada (X-User, X-Cliente…); quién es el usuario y qué ve lo dice el token validado, no una cabecera")
            if ext in {".java", ".py", ".yml", ".yaml", ".properties"}:
                m = SECRETO.search(linea)
                if m and not PLACEHOLDER.search(m.group(0)) and not linea.lstrip().startswith(("#", "//", "*")):
                    errores.append(f"{donde}: credencial escrita en el código o la configuración; sácala a una variable de entorno o un almacén")
    if hay_controlador and not hay_seguridad_java and not a.sin_autenticacion:
        errores.append("Hay controladores Spring y ninguna seguridad (ni spring-boot-starter-security ni un SecurityFilterChain): "
                       "falta el login. Si el usuario decidió que no hay, se ejecuta con --sin-autenticacion y la decisión está en el análisis")
    if hay_web_py and not hay_auth_py and not a.sin_autenticacion:
        avisos.append("Hay una aplicación web en Python y ningún rastro de autenticación (login, JWT, OAuth…)")
    if (hay_controlador or hay_web_py) and not a.sin_autenticacion and not hay_limite:
        avisos.append("No hay rastro de limitación de invocaciones (Bucket4j, Resilience4j RateLimiter, slowapi, Flask-Limiter, throttling de DRF, "
                      "django-ratelimit). Si la limita el proxy o la pasarela, déjalo escrito en el SEG-n de «Límites y abuso»")
    for e in errores:
        print("ERROR  " + e)
    for v in avisos:
        print("AVISO  " + v)
    print(f"{n} archivos revisados · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
