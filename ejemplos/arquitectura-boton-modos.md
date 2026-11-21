# Arquitectura: botón para cambiar de modo

- **Análisis de origen:** `doc/analisis/boton-modos.md`
- **Documento de diseño:** proyecto nuevo dentro de un firmware existente sin documento de diseño
- **Estado:** aprobado
- **Fecha:** 2026-11-12

## Contexto y alcance

Firmware ESP32 que controla una tira de LED. Este documento cubre el pulsador físico (pulsación corta y larga) y la persistencia del modo activo. Quedan fuera la red, varios pulsadores y la doble pulsación.

## Atributos de calidad

| ID | Atributo | Prioridad | Qué significa aquí | Origen |
|---|---|---|---|---|
| AC-1 | Respuesta sin bloqueo | 1 | El bucle principal nunca se detiene más de 10 ms por el pulsador | Reglas de firmware (no bloqueo) |
| AC-2 | Simplicidad | 2 | Sin dependencias nuevas; la lógica del pulsador cabe en un módulo pequeño | Criterios de ingeniería, orden por defecto |
| AC-3 | Testabilidad | 3 | La clasificación de pulsaciones se prueba sin placa | Reglas de firmware (pruebas en `native`) |
| AC-4 | Durabilidad de la memoria | 4 | No se escribe en la flash si el modo no cambia | Análisis §2.3 y riesgo de desgaste |

## Restricciones

| ID | Restricción | Origen |
|---|---|---|
| RS-1 | ESP32 con PlatformIO y framework Arduino | Proyecto |
| RS-2 | Placa y GPIO aún sin decidir | Pregunta PA-1 del documento de tareas |

## Plataformas y versiones

| Plataforma | Versión | Tipo de soporte | Fuente y fecha | Motivo |
|---|---|---|---|---|
| ESP32 con PlatformIO y framework Arduino | La que fija `platformio.ini` del proyecto | impuesta por el proyecto | `platformio.ini` del repositorio, 2026-11-14 | Proyecto existente: manda lo que ya fija |

## Alternativas

| ID | Alternativa | A favor | En contra | Veredicto |
|---|---|---|---|---|
| ALT-1 | La más simple: sondeo del pin en el bucle con `millis()` y una máquina de estados pura, separada de la lectura del pin | Sin dependencias; no bloquea; la lógica se prueba sin placa | Hay que escribir unas 60 líneas | elegida: cumple AC-1, AC-2 y AC-3 |
| ALT-2 | Librería de botones de terceros | Menos código propio | Dependencia nueva; más difícil de probar en `native` | descartada: va contra AC-2 y AC-3 sin aportar a AC-1 |
| ALT-3 | Interrupción del pin con antirrebote por `delay()` | Reacción inmediata | `delay()` bloquea el bucle; las interrupciones complican las pruebas | descartada: incumple AC-1 |

## Decisiones

| ID | Decisión | Justifican | Alternativa descartada | Consecuencias | Reversibilidad |
|---|---|---|---|---|---|
| DA-1 | Clasificador de pulsaciones como máquina de estados pura, alimentada con el nivel del pin y el tiempo | AC-1, AC-3 | Librería de terceros (ALT-2) | Se prueba en `native`; el tiempo se inyecta | fácil |
| DA-2 | Persistencia con `Preferences` (NVS), escribiendo solo cuando el modo cambia | AC-2, AC-4 | Archivo en LittleFS: más código para un solo valor | Un único valor en NVS | fácil |

## Componentes

| ID | Componente | Responsabilidad | Depende de | Ubicación |
|---|---|---|---|---|
| C-1 | Clasificador de pulsaciones | Convertir nivel y tiempo en eventos de pulsación corta o larga | — | `src/input/button_classifier.*` |
| C-2 | Entrada del pulsador | Leer el pin y entregar los eventos al resto del firmware | C-1 | `src/input/button_input.*` |
| C-3 | Gestor de modos | Mantener el modo activo y el encendido | C-4 | Módulo de modos existente |
| C-4 | Almacén del modo | Guardar y recuperar el modo activo en NVS | — | `src/storage/mode_store.*` |
| C-5 | Entorno de pruebas `native` | Habilitador: ejecutar las pruebas de C-1 sin placa | — | `platformio.ini`, `test/` |

## Interfaces y contratos

- C-1 recibe `(nivel, milisegundos)` y devuelve `ninguno`, `corta` o `larga`. No conoce pines ni reloj.
- C-2 publica los eventos en el serie con el formato `[btn] corta` y `[btn] larga`, que es parte del contrato de pruebas.
- C-4 guarda un entero sin signo de 8 bits con la clave `mode`.

## Datos

Un único dato persistente: el modo activo, en NVS, del que C-4 es el único dueño.

## Errores, concurrencia y seguridad

Todo corre en el bucle principal, sin tareas ni interrupciones nuevas. Si NVS falla al leer, se arranca en el modo 0 y se avisa por el serie.

## Trazabilidad

| Requisito | Componentes |
|---|---|
| RF-1 | C-1, C-2, C-3 |
| RF-2 | C-1, C-2, C-3 |
| RF-3 | C-3, C-4 |

## Impacto en lo existente

C-3 modifica el módulo de modos existente, que no tiene documento de diseño ni pruebas. Antes de tocarlo conviene caracterizar su comportamiento actual (una tarea de F0).

## Riesgos

| ID | Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|---|
| RG-1 | El GPIO elegido es de arranque y altera el inicio | media | alto | Revisión del pin contra la hoja de datos antes de usarlo (T-02) |
| RG-2 | Escrituras frecuentes desgastan la flash | baja | medio | Escribir solo al cambiar el modo (DA-2) |

## Lo que no se decide aquí

Los umbrales exactos de rebote y de pulsación larga dentro de C-1, el nombre de las funciones y la organización interna de cada archivo.

## Preguntas abiertas

| ID | Pregunta |
|---|---|
| PA-1 | ¿Qué placa exacta y qué GPIO libre? |

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-12 | Primera versión | — |
