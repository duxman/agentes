---
name: "Java: documentación y cambios seguros"
description: "Use when editing or creating Java code, Maven, Gradle, Spring, JUnit, Mockito, Selenium, JMeter, load tests, design patterns, or Java project files. Obligatorio: documentar todo, proponer pruebas, cambios pequeños, avisar antes de borrar código, pedir autorización si hay riesgo de perder funcionalidad, y aplicar las instrucciones ya extraídas de los PDF, no volver a leer el PDF."
applyTo: "**/*.{java,gradle,kts,xml,properties,yml,yaml}"
---

# Java en este repositorio

Estas reglas aplican al crear o modificar código y configuración Java. No se relajan por prisa ni por un pedido amplio.

El proceso de trabajo (alcance, aviso antes de eliminar, fases atómicas, comandos solo con autorización, prácticas declaradas y bloque de cierre) está en [proceso-comun.instructions.md](proceso-comun.instructions.md), y el grafo en [graphify.instructions.md](graphify.instructions.md). Aquí solo va lo propio de Java. Cada regla está escrita en un único sitio.

## Premisas propias de Java

- **Documentación en código.** Estándar completo de [documentacion-codigo.instructions.md](documentacion-codigo.instructions.md): Javadoc en todo tipo y método (salvo los triviales) y comentarios dentro del código que explican qué hace y para qué sirve. El resumen del cambio dice qué, por qué, archivos y documentación añadida.
- **Documentación del proyecto.** Con cada desarrollo es obligatorio actualizar el `RELEASE_NOTES` (o `CHANGELOG`), el `README`, la memoria de decisiones y toda la documentación necesaria, en la medida que fija la escala del cambio del proceso común. Un desarrollo no está terminado si no se actualizan.
- **Versionado y trazabilidad para auditoría.** Todo elemento de código o configuración lleva cabecera. Estos metadatos no alteran la lógica ejecutable.
  - **Cabecera mínima de todo archivo de código** (decidida por el usuario el 2026-11-14), en el comentario de cabecera:
    1. **Versión del archivo** (SemVer `MAJOR.MINOR.PATCH`): empieza en `1.0.0` y sube cada vez que el archivo cambia: PATCH corrige, MINOR añade sin romper, MAJOR cambia un contrato público.
    2. **Fecha y hora de la última modificación** (`AAAA-MM-DD HH:MM ±HH:MM`). **No las escribes tú**: pones una cualquiera y la estampa el sistema con `py -3 tools/check_cabecera.py --git --estampar` al cerrar la tarea; el validador rechaza una hora futura o que no coincida con la fecha real del archivo.
    3. **Función del archivo**: una o dos líneas que dicen qué hace y para qué sirve.
    4. **Último cambio**: una línea. El historial no se acumula en el archivo: vive en el `CHANGELOG` (o `RELEASE_NOTES`) y en el control de versiones.
  - Un formato que no admite comentarios (JSON, por ejemplo) no lleva cabecera: su cambio se registra en el `CHANGELOG` (o `RELEASE_NOTES`) nombrando el archivo.
- **Registro de decisiones (ADR / memoria).** Cada decisión tomada, su justificación y su impacto técnico se registran en la memoria de decisiones del repositorio (ruta y reglas en «Memoria del repositorio» del proceso común; por defecto, `doc/decisiones-arquitectura.md`), para reutilizarlas, optimizar futuros agentes y auditar la evolución de las reglas.
- **Cambios de riesgo en Java.** A efectos del punto 4 del proceso común, cuenta cambiar una firma, una condición, un valor por defecto, una consulta, un mapeo o un flujo.
- **Versiones fijadas.** No se cambia el `release` de Java ni la versión de Spring Boot de un proyecto que ya los fija sin autorización.
- **Convenciones.** Identificadores en inglés y convenciones habituales de Java, salvo que el código existente ya use otro criterio.
- **Sin guía de estilo inventada.** El baseline es lo escrito en las instrucciones. Lo demás se pregunta o se extrae cuando el usuario indique el documento.
- **Logging, pruebas, patrones, versión y Spring** tienen cada uno su archivo (ver el registro). No se resumen aquí.

## Prácticas declaradas (registro)

Registro fechado de lo que el usuario ha declarado. Añadir aquí una fila por cada práctica nueva; el texto de la regla se escribe una sola vez, en el archivo de la última columna. No inventar prácticas en esta lista. Si una práctica nueva contradice otra, preguntar cuál manda y escribir la resolución.

| Fecha | Práctica declarada | Dónde vive la regla |
|---|---|---|
| 2026-10-31 | Documentar siempre: comportamiento y decisiones quedan escritos en código y en el resumen del cambio. | `proceso-comun` §2 · Premisas |
| 2026-10-31 | Seguir las reglas y buenas prácticas que el usuario declare; hasta que estén escritas no se dan por hechas. | `proceso-comun` §7 |
| 2026-10-31 | Avisar antes de eliminar código; el borrado requiere autorización. | `proceso-comun` §3 |
| 2026-10-31 | No hacer cambios grandes de una vez. | `proceso-comun` §5 |
| 2026-10-31 | Si hay riesgo de borrar funcionalidad, pedir autorización antes de editar. | `proceso-comun` §4 · Premisas |
| 2026-10-31 | Ejecutar comandos solo con autorización explícita. | `proceso-comun` §6 |
| 2026-10-31 | Los PDF no son referencia viva: se extraen las reglas a `.github/instructions/` y no se vuelven a consultar. | «Cómo procesar un PDF nuevo» |
| 2026-10-31 | Patrones de diseño obligatorios como criterio de calidad; solo si el problema encaja. | [java-patrones.instructions.md](java-patrones.instructions.md) |
| 2026-10-31 | Lo básico de Java es obligatorio para la calidad, aunque ya se conozca. | [java-basico.instructions.md](java-basico.instructions.md) |
| 2026-10-31 | Java 25 (último LTS) preferido en código nuevo; Java 21 es el mínimo, no el techo; nada obsoleto ni inseguro. | [java-version.instructions.md](java-version.instructions.md) · Premisas |
| 2026-10-31 | El objetivo es Spring Boot 4, no los tutoriales viejos de Spring. | [java-spring.instructions.md](java-spring.instructions.md) · [java-spring-data.instructions.md](java-spring-data.instructions.md) · Premisas |
| 2026-11-01 | Spring Boot preferido por defecto frente a Spring suelto. | [java-spring.instructions.md](java-spring.instructions.md) |
| 2026-11-01 | Todo desarrollo se divide en fases de cambios atómicos y pequeños, comprobables de forma aislada. | `proceso-comun` §5 |
| 2026-11-01 | Versionado obligatorio de cabecera para auditoría (SemVer, fecha, cambios). | Premisas |
| 2026-11-01 | Actualizar RELEASE_NOTES (o CHANGELOG), README y documentación con cada desarrollo. | Premisas |
| 2026-11-01 | Logging por niveles (INFO, DEBUG, TRACE) y trazado en fichero con rotación diaria y tamaño máximo. | [java-logging.instructions.md](java-logging.instructions.md) |
| 2026-11-01 | Log especial de auditoría de rendimiento y tiempos, cuando el usuario lo solicite. | [java-logging.instructions.md](java-logging.instructions.md) |
| 2026-11-01 | Registro de decisiones y su porqué (ADR / memoria). | Premisas · `doc/decisiones-arquitectura.md` |
| 2026-11-01 | Las pruebas son una fase del cambio; la de carga se propone aparte y no se omite en silencio; no se ejecutan sin un sí. | [java-pruebas.instructions.md](java-pruebas.instructions.md) · [java-junit.instructions.md](java-junit.instructions.md) · [java-pruebas-externas.instructions.md](java-pruebas-externas.instructions.md) |

## Cómo procesar un PDF nuevo

Cuando el usuario señale un PDF:

1. Extraer solo las reglas que cambian cómo se escribe código de calidad.
2. Redactarlas en palabras propias, accionables y cortas, en un archivo `.github/instructions/java-<tema>.instructions.md` con `applyTo` de archivos Java.
3. Registrar aquí la fecha, el tema y el archivo. No dejar el PDF como fuente de programación.
4. No copiar capítulos, no guardar otra copia del PDF y no dejar un volcado de texto en el repositorio.
5. Si el documento está desfasado, conservar el criterio de calidad y marcar las APIs que no deben generarse.

## Conocimiento ya extraído

- 2026-10-31: Patrones de diseño, desde *Java Design Patterns*. Archivo: `java-patrones.instructions.md`.
- 2026-10-31: Java básico y calidad, desde *Java desde Cero*. Archivo: `java-basico.instructions.md`.
- 2026-10-31: Versión mínima Java 21 y último LTS Java 25, que se prefiere. Archivo: `java-version.instructions.md`.
- 2026-10-31: Spring Boot 4, desde *Spring in Action* (3.ª ed., 2011), *Spring Framework Cookbook* (2017) y *Spring Interview Questions* (2014). Criterio sí; XML, `javax` y el arranque de esa época no. Archivo: `java-spring.instructions.md`.
- 2026-10-31: Spring Data, desde *Spring Data Programming Cookbook* (2016) y la parte de acceso a datos del cookbook de Spring. Archivo: `java-spring-data.instructions.md`.
- 2026-11-01: Fase de pruebas, propuesta y documentación, sobre todo la de carga. Archivo: `java-pruebas.instructions.md`.
- 2026-11-01: JUnit y Mockito, desde *JUnit Programming Cookbook* y *Mockito Programming Cookbook* (2017). Criterio sí; JUnit 4 y `initMocks` no. Archivo: `java-junit.instructions.md`.
- 2026-11-01: Selenium y JMeter, desde *Selenium Programming Cookbook* y *JMeter Tutorial*. Criterio sí; IDE grabado, Selenium RC y JMeter 2.11 no. Archivo: `java-pruebas-externas.instructions.md`.
- 2026-11-01: Niveles de log (INFO, DEBUG, TRACE) y trazado en fichero con rotación diaria y tamaño máximo. Archivo: `java-logging.instructions.md`.
- 2026-11-01: Registro de decisiones de arquitectura y su justificación (el porqué). Archivo: `doc/decisiones-arquitectura.md`.
- 2026-11-13: Manuales aportados por el usuario (`KNOWLEDGE_JAVA_SPRINGBOOT`, `KNOWLEDGE_DESIGN_PATTERNS`, `KNOWLEDGE_OBSERVABILITY_RESILIENCE`, cuatro versiones de cada uno). Se ha extraído y unido lo útil: API REST y errores con `ProblemDetail`, resiliencia, N+1 y bloqueos (`java-spring.instructions.md`, `java-spring-data.instructions.md`), patrones en Spring (`java-patrones.instructions.md`) y observabilidad (`observabilidad.instructions.md`). **Correcciones**, porque sus ejemplos «correctos» no lo eran:
  - Estaban escritos para Spring Boot 3, Java 21 y JUnit 5; se adaptan a la práctica declarada (Spring Boot 4, Java 25 preferido, JUnit 6).
  - RFC 7807 → RFC 9457.
  - Los bloqueos pesimistas, sin orden fijo, se interbloquean.
  - El interceptor de traza fijaba el identificador en otra conexión del pool.
  - Los reintentos de pagos no tenían clave de idempotencia.
  - El fallback decía «encolado» sin encolar.
  - `RestTemplate` → `RestClient`.
  - Los reintentos nativos de Spring Framework 7 sustituyen a Spring Retry.
  
  Los manuales no son referencia viva.
| 2026-11-18 | Estándar de documentación en el código: Javadoc en todo tipo y método y comentarios internos que explican qué hace y para qué sirve, en lenguaje humano. Sustituye al «comentario solo para el porqué». | [documentacion-codigo.instructions.md](documentacion-codigo.instructions.md) |
