---
applyTo: "**/*.py, **/pyproject.toml, **/requirements*.txt, **/uv.lock, **/.python-version"
name: "Python: versión, librerías y nada obsoleto"
description: "Use when choosing the Python version or a library version, or writing code that could use deprecated or removed APIs: ciclo de versiones, versión mínima y preferente, cómo se elige la versión de una librería (nunca de memoria) y lista de lo obsoleto o retirado."
---

# Python: versión y librerías

## Situación a 2026-11-13

Hay que revisarla en devguide.python.org/versions antes de decidir (es lo que hace el Ingeniero de diseño); se comprobó en fuentes secundarias en esa fecha.

- 3.15: publicada en octubre de 2026, la rama más nueva.
- 3.14: rama de corrección de errores.
- 3.11 a 3.13: solo correcciones de seguridad.
- 3.10 y anteriores: **sin soporte** desde octubre de 2026.

Cada versión tiene unos cinco años de vida desde su publicación (PEP 602).

## Política de versión

> Decidida por el usuario el 2026-11-14: **siempre la última LTS**, en Python y en el resto; la propone el Ingeniero de diseño. **Python no tiene LTS**: el equivalente aplicado es la **última versión estable con soporte activo** (rama de corrección de errores o más nueva) que soporten todas las dependencias elegidas. Se anota como «estable sin LTS».

- **La versión la propone el Ingeniero de diseño** en «Plataformas y versiones» de la arquitectura, con fuente oficial y fecha. El programador no la elige.
- **Proyecto existente:** manda su `requires-python`. No se cambia sin autorización.
- **Una versión recién publicada** (hoy la 3.15, de octubre de 2026) solo si todas las dependencias la soportan; si no, la anterior con soporte activo. Sus novedades exclusivas solo si `requires-python` la exige.
- Nunca una versión sin soporte.

## Versiones de librerías

Regla única para cualquier dependencia. Las instrucciones fijan, como mucho, la línea mayor; nunca un número de parche.

1. Si el proyecto ya declara la versión (en `pyproject.toml` o en su archivo de bloqueo), se respeta. No se sube ni se baja sin autorización.
2. Si hay que añadir o subir una, se consulta su fuente oficial (PyPI y su registro de cambios) en ese momento. Se propone la última estable compatible con `requires-python`, citando fuente y fecha, y se espera autorización: añadir una dependencia cambia el proyecto.
3. Antes de añadir una dependencia se pregunta si la biblioteca estándar o veinte líneas propias bastan (`criterios-ingenieria`, criterio 15).
4. La versión elegida y su motivo quedan en la memoria de decisiones.
5. No se escribe de memoria un número de versión ni se inventa uno. Si no se puede comprobar, se dice.

## Nada obsoleto ni retirado

No se escribe:

| En lugar de… | …se usa |
|---|---|
| `distutils` (retirado en 3.12), `setup.py install`, `pkg_resources` | `pyproject.toml` con su backend, `importlib.metadata`, `importlib.resources` |
| `imp`, `asyncore`, `asynchat`, `smtpd` (retirados en 3.12) | `importlib`, `asyncio` |
| `cgi`, `cgitb`, `crypt`, `telnetlib`, `nntplib`, `pipes` y demás módulos de PEP 594 (retirados en 3.13) | Alternativas de la biblioteca estándar o librerías mantenidas |
| `datetime.utcnow()` y `utcfromtimestamp()` (obsoletos desde 3.12) | `datetime.now(UTC)`, fechas siempre con zona horaria |
| `typing.List`, `Dict`, `Tuple`, `Optional`, `Union` | `list`, `dict`, `tuple`, `X \| None`, `X \| Y` |
| `asyncio.get_event_loop()` para arrancar | `asyncio.run()` |
| `os.system`, `os.popen` | `subprocess.run` con lista de argumentos |
| `tempfile.mktemp` | `tempfile.mkstemp`, `NamedTemporaryFile`, `TemporaryDirectory` |

Si el comprobador, el linter o Python avisan de algo obsoleto (`DeprecationWarning`), se corrige en lugar de silenciarlo.
