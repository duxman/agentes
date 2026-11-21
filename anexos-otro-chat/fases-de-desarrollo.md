# Fases de desarrollo con agentes

> **Anexo.** Copia del documento creado en el chat «Instrucciones para orquestador y agentes» (estado a 2026-11-13; original, con su diagrama: https://claude.ai/artifact/FV59JwcSUV79juBvAQ1Mjj). Describe un diseño que **en parte no está implementado en este paquete**: ver `DIFERENCIAS.md`. El diagrama del flujo no se puede exportar; está en el original.

2026-11-13 · Duxman

## Resumen

El desarrollo avanza por seis fases y ninguna cede el turno a la siguiente sin superar una comprobación automática. El modelo sigue pudiendo equivocarse; lo que deja de pasar es que un error cruce de una fase a otra sin ser visto.

Tres ideas sostienen el sistema:

- **Contratos:** los agentes se pasan documentos con forma fija y validada, nunca texto libre.
- **Mínimo privilegio:** cada agente escribe solo en las carpetas de su rol.
- **Puertas:** compilar, pasar los tests y respetar los límites lo comprueba un programa, no la palabra del agente.

## El flujo completo

*(Diagrama «flujo de desarrollo · 6 fases, 6 puertas, 3 retornos»: ver el original.)*

Las líneas discontinuas son los retornos: un fallo vuelve a la misma fase y, al tercero, el plan se revisa en la fase 2.

## Quién hace qué

Solo el Orquestador habla con el usuario; los demás reciben un encargo y devuelven una entrega.

| Agente | Qué hace | Dónde escribe |
|---|---|---|
| Orquestador | Clasifica el cambio, reparte encargos y recoge las autorizaciones del usuario | `doc/estado.json` |
| Analista funcional | Convierte la petición en un análisis sin ambigüedades | `doc/` |
| Ingeniero inverso | En código heredado, deduce qué hace y lo deja en un documento de diseño | `doc/` |
| Programador (uno por lenguaje) | En modo plan diseña interfaces y escribe el diseño; en modo implementar escribe el código de una tarea | Código fuente y `doc/diseno.md` |
| Faseador | Parte el trabajo en tareas atómicas y escribe los tests que deben cumplirse | `doc/` y tests |
| Probador funcional | Prueba el programa como lo usaría el usuario, con un script o guiando lo manual | Script de prueba y `doc/` |
| Documentador | Escribe el manual de usuario a partir del análisis y del código probado | `doc/usuario/` |
| Cuestionador técnico | Rebate cada decisión con criterios de ingeniería y verifica el cierre | Nada: solo lectura |

## Las seis fases

Cada fase recibe solo el documento aprobado en la anterior y los archivos que necesita, nunca la conversación completa.

| Fase | Agente | Recibe | Entrega | Puerta de salida |
|---|---|---|---|---|
| 1. Análisis | Analista funcional (o Ingeniero inverso si el código ya existe) | La petición del usuario | `doc/analisis.json` | El esquema valida y el Cuestionador no encuentra ambigüedades |
| 2. Arquitectura y diseño | Programador en modo plan | El análisis | Interfaces y clases vacías, y doc/diseno.md con secciones fijas | El proyecto compila, el diseño tiene todas sus secciones y hay acta del Cuestionador |
| 3. Tareas y tests | Faseador | Análisis, diseño e interfaces | `doc/tareas.json` y los tests | Los tests existen y fallan porque falta la implementación |
| 4. Implementación | Programador, una tarea por encargo | Una tarea, sus interfaces y su test | Código de esa tarea | Compila, cumple el estilo y sus tests pasan |
| 5. Pruebas funcionales | Probador funcional | Análisis, diseño y programa construido | Script de prueba y documento de resultados | Las pruebas funcionales pasan; las manuales quedan registradas con su resultado |
| 6. Documentación y cierre | Documentador y Cuestionador en modo verificar | Análisis, diseño y código probado | Manual en doc/usuario/ y veredicto | El manual coincide con lo implementado y lo hecho con lo decidido |

El usuario autoriza en dos momentos: antes de implementar, con el plan y su acta delante, y al cierre.

## Las reglas del arnés

El arnés es el programa que rodea a los agentes y rechaza una entrega que incumple una regla, diga lo que diga el agente.

| Regla | Qué comprueba | Qué pasa si falla |
|---|---|---|
| Entrega válida | El encargo y la entrega cumplen su esquema JSON | El agente reintenta con el error delante |
| Rutas por rol | Cada escritura cae en una carpeta permitida para ese agente | La escritura se bloquea |
| Tests intocables | El Programador no ha modificado ni borrado tests | La entrega se rechaza |
| Cambios pequeños | Como máximo 3 archivos o unas 300 líneas por paso | La tarea vuelve al Faseador para dividirla |
| Tres intentos | Una misma tarea no falla sus tests más de 3 veces | Se detiene y se escala: puede que la especificación esté mal |

## Según el tamaño del cambio

El Orquestador clasifica cada petición y solo los cambios relevantes recorren las seis fases.

| Cambio | Recorrido | Cuestionador |
|---|---|---|
| Trivial | Programador directamente; la puerta es compilar | No interviene |
| Normal | Tarea, test e implementación, con las puertas de la fase 4 | A petición |
| Relevante | Las seis fases completas | Obligatorio antes de autorizar y al cierre |

## Según el lenguaje

Las fases y las reglas no cambian; cambian los comandos de cada puerta, que se leen de `doc/perfil.json` en cada repositorio.

| Puerta | Java | Python | C# | Arduino |
|---|---|---|---|---|
| Tipos y compilación | `mvn compile` | `mypy --strict` | `dotnet build` | `pio run` |
| Estilo | Checkstyle | `ruff check` | `dotnet format --verify-no-changes` | `pio check` |
| Tests | `mvn test` | `pytest` | `dotnet test` | `pio test -e native` |

- **Java y C#:** la fase 2 deja los métodos lanzando una excepción de «no implementado», para que los tests compilen y fallen por el motivo correcto.
- **Python:** sin compilador, la puerta de la fase 2 solo vale con anotaciones de tipo completas.
- **Arduino:** los tests automáticos cubren la lógica pura; lo que toca hardware se cierra con una lista de comprobación manual.

## Estado

Los agentes y sus reglas escritas existen; lo que falta es el arnés que las hace cumplir con código.

| Pieza | Estado |
|---|---|
| Orquestador, Programador Java, Programador Arduino, Cuestionador técnico | Definidos, sin probar en una sesión real |
| Faseador, Ingeniero inverso y Probador funcional | Pedidos en el diseño |
| Analista funcional | Pendiente: lo aporta el usuario |
| Documentador | Por definir |
| Criterios de ingeniería y contrato de encargo y entrega | Escritos, en texto |
| Esquemas JSON, validador y perfil por lenguaje | Por construir |
| Reglas del arnés (rutas, tests, tamaño, tres intentos) | Por construir |
| Programadores de Python y C# | Por construir cuando haga falta |
