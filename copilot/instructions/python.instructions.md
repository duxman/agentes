---
applyTo: "**/*.py, **/*.pyi, **/pyproject.toml, **/requirements*.txt, **/uv.lock, **/setup.cfg, **/tox.ini, **/noxfile.py, **/conftest.py"
name: "Python: premisas y registro"
description: "Use when writing or reviewing any Python code or project file: premisas propias de Python (docstrings, documentación del proyecto, cabecera de versión para auditoría, registro de decisiones, cambios de riesgo, versiones fijadas), registro de prácticas declaradas y fuentes de referencia oficiales."
---

# Python en este repositorio

Estas reglas aplican al crear o modificar código y configuración Python. No se relajan por prisa ni por un pedido amplio.

El proceso de trabajo (escala del cambio, alcance, aviso antes de eliminar, fases atómicas, comandos solo con autorización, prácticas declaradas, firma, arnés y bloque de cierre) está en [proceso-comun.instructions.md](proceso-comun.instructions.md), y el grafo en [graphify.instructions.md](graphify.instructions.md). Aquí solo va lo propio de Python. Cada regla está escrita en un único sitio.

## Premisas propias de Python

- **Documentación en código.** Estándar completo de [documentacion-codigo.instructions.md](documentacion-codigo.instructions.md): docstring (PEP 257, estilo Google por defecto) en todo módulo, clase y función salvo las triviales, y comentarios dentro del código que explican qué hace y para qué sirve.
- **Documentación del proyecto.** Con cada desarrollo se actualizan el `CHANGELOG` (o `RELEASE_NOTES`), el `README`, la memoria de decisiones y la documentación necesaria, en la medida que fija la escala del cambio. Un desarrollo no está terminado sin ello.
- **Versionado y trazabilidad para auditoría.** Todo módulo lleva cabecera en su docstring de módulo. Estos metadatos no alteran la lógica.
  - **Cabecera mínima de todo archivo de código** (decidida por el usuario el 2026-11-14), en el docstring de módulo:
    1. **Versión del archivo** (SemVer `MAJOR.MINOR.PATCH`): empieza en `1.0.0` y sube cada vez que el archivo cambia: PATCH corrige, MINOR añade sin romper, MAJOR cambia un contrato público.
    2. **Fecha y hora de la última modificación** (`AAAA-MM-DD HH:MM ±HH:MM`). **No las escribes tú**: pones una cualquiera y la estampa el sistema con `py -3 tools/check_cabecera.py --git --estampar` al cerrar la tarea; el validador rechaza una hora futura o que no coincida con la fecha real del archivo.
    3. **Función del archivo**: una o dos líneas que dicen qué hace y para qué sirve.
    4. **Último cambio**: una línea. El historial no se acumula en el archivo: vive en el `CHANGELOG` (o `RELEASE_NOTES`) y en el control de versiones.
  - Un formato que no admite comentarios (JSON o TOML, por ejemplo) no lleva cabecera: su cambio se registra en el `CHANGELOG` (o `RELEASE_NOTES`) nombrando el archivo.
  - La versión tiene una única fuente: la del proyecto en `pyproject.toml` (`[project] version`, o la dinámica que ya use el proyecto), que sube según SemVer en cada versión válida. La cabecera lleva la versión del proyecto en la que el módulo cambió por última vez; no hay contador por archivo.
  - La cabecera describe solo el último cambio; el historial vive en el `CHANGELOG` y en el control de versiones.
  - Un archivo sin comentarios posibles (JSON) no lleva cabecera: su cambio se anota en el `CHANGELOG` nombrando el archivo.
- **Registro de decisiones.** Cada decisión, su porqué y su impacto van a la memoria de decisiones del repositorio (ver «Memoria del repositorio» en el proceso común).
- **Cambios de riesgo en Python.** A efectos del punto 4 del proceso común, cuenta cambiar una firma pública, un valor por defecto, una excepción que se lanza, un formato de salida o de archivo, una opción de línea de órdenes, un esquema de datos, una dependencia o `requires-python`.
- **Versiones fijadas.** No se cambia `requires-python`, ni se añade, quita o sube una dependencia, sin autorización ([python-version.instructions.md](python-version.instructions.md)).
- **Las herramientas del proyecto mandan.** Si el proyecto ya configura formateador, linter, comprobador de tipos o marco de pruebas, se usan esos y su configuración. No se introduce otro ni se cambia su configuración sin autorización.
- **Convenciones.** Identificadores en inglés y PEP 8, salvo que el código existente ya use otro criterio.
- **Sin guía de estilo inventada.** El baseline es lo escrito en estas instrucciones y en las fuentes de referencia. Lo demás se pregunta.

## Instrucciones de Python

| Archivo | Qué manda |
|---|---|
| [python-basico.instructions.md](python-basico.instructions.md) | Calidad básica: nombres, funciones, errores, recursos, colecciones, concurrencia. |
| [python-tipado.instructions.md](python-tipado.instructions.md) | Anotaciones de tipo obligatorias y su comprobación estática. |
| [python-version.instructions.md](python-version.instructions.md) | Versión de Python, librerías y nada obsoleto. |
| [python-proyecto.instructions.md](python-proyecto.instructions.md) | `pyproject.toml`, estructura, entornos, dependencias, herramientas, configuración. |
| [python-patrones.instructions.md](python-patrones.instructions.md) | Cuándo encaja un patrón y cómo se expresa en Python. |
| [python-pruebas.instructions.md](python-pruebas.instructions.md) | Fase de pruebas y pytest. |
| [python-logging.instructions.md](python-logging.instructions.md) | Niveles, fichero con rotación diaria y por tamaño, log de auditoría de rendimiento. |
| [python-seguridad.instructions.md](python-seguridad.instructions.md) | Entradas, procesos, serialización, criptografía, red, archivos. |

## Prácticas declaradas (registro)

Registro fechado. El texto de cada regla vive en el archivo de la última columna. Si una práctica nueva contradice otra, se pregunta cuál manda y se escribe la resolución.

| Fecha | Práctica declarada | Dónde vive la regla |
|---|---|---|
| 2026-11-13 | Programador Python como el de Java: estricto, con referencias de programación y buenas prácticas, siguiendo la metodología ya declarada. | Este archivo y los `python-*` |
| 2026-11-13 | Se extienden a Python, por decisión del usuario, las prácticas generales declaradas para Java: documentar siempre; avisar antes de eliminar; cambios pequeños en fases atómicas; autorización ante riesgo de perder funcionalidad; comandos solo con autorización; seguir solo prácticas escritas. | `proceso-comun` §2–§7 |
| 2026-11-13 | Extendidas igualmente: versionado de cabecera para auditoría (SemVer, fecha, cambio); CHANGELOG, README y documentación con cada desarrollo; registro de decisiones. | Premisas |
| 2026-11-13 | Extendidas igualmente: logging por niveles (INFO, DEBUG, TRACE) y fichero con rotación diaria y tamaño máximo; log de auditoría de rendimiento cuando se pida. | [python-logging.instructions.md](python-logging.instructions.md) |
| 2026-11-13 | Extendidas igualmente: las pruebas son una fase del cambio; lo que no se automatiza se propone aparte y no se omite en silencio; no se ejecutan sin un sí. | [python-pruebas.instructions.md](python-pruebas.instructions.md) |
| 2026-11-13 | Extendidas igualmente: patrones de diseño como criterio de calidad, solo si el problema encaja; lo básico del lenguaje es obligatorio aunque ya se conozca; nada obsoleto ni inseguro. | `python-patrones` · `python-basico` · `python-version` · `python-seguridad` |
| 2026-11-14 | Política de versiones decidida por el usuario: siempre la última LTS (en Python, la última estable con soporte activo, porque no hay LTS), propuesta por el Ingeniero de diseño en la arquitectura. | [python-version.instructions.md](python-version.instructions.md) |
| 2026-11-18 | Estándar de documentación en el código: docstrings en todo y comentarios internos que explican qué hace y para qué sirve, en lenguaje humano. Sustituye al «comentario solo para el porqué». | [documentacion-codigo.instructions.md](documentacion-codigo.instructions.md) |

## Fuentes de referencia

Se consultan solo si hace falta, citando la fuente; no sustituyen a estas instrucciones.

- Lenguaje y biblioteca estándar: documentación oficial de la versión que usa el proyecto (docs.python.org/3/).
- Estilo: PEP 8 (estilo), PEP 20 (principios), PEP 257 (docstrings).
- Tipos: documentación de `typing` y la especificación de tipado (typing.python.org); PEP 484, 544, 604, 695.
- Proyecto y empaquetado: Python Packaging User Guide (packaging.python.org); PEP 517, 621, 668, 735.
- Registro de eventos: Logging HOWTO y Logging Cookbook de la documentación oficial.
- Pruebas: documentación de pytest.
- Seguridad: la sección de consideraciones de seguridad de cada módulo en la documentación oficial; OWASP para lo que no es propio de Python.
- Ciclo de versiones: devguide.python.org/versions.
