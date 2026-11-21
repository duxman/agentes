# Tareas: Botón para cambiar de modo

- **Análisis de origen:** `doc/analisis/boton-modos.md`
- **Estado del documento:** en ejecución
- **Creado:** 2026-11-12
- **Cuestionamiento:** `doc/decisiones-arquitectura.md`, entrada 2026-11-12 «Botón de modos»

## Resumen

Un pulsador físico permite cambiar el modo de iluminación con una pulsación corta y encender o apagar con una pulsación larga. El modo elegido se conserva tras un reinicio.

## Alcance

**Incluye:** un pulsador, pulsación corta y larga, persistencia del modo activo.
**No incluye:** doble pulsación, varios pulsadores, cambio de modo desde la red.

## Requisitos

| ID | Requisito | Origen en el análisis |
|---|---|---|
| RF-1 | Una pulsación corta pasa al siguiente modo. | §2.1 |
| RF-2 | Una pulsación de 1 s o más enciende o apaga la iluminación. | §2.2 |
| RF-3 | El modo activo se conserva tras reiniciar. | §2.3 |

## Decisiones técnicas

| ID | Decisión | Alternativa descartada y por qué |
|---|---|---|
| DT-1 | Antirrebote y clasificación por software, con `millis()` y una máquina de estados sin bloqueo, separada de la lectura del pin. | Librería de botones: dependencia nueva para unas 60 líneas. Interrupción con `delay()`: bloquea el bucle. |
| DT-2 | Persistencia con `Preferences` (NVS) del núcleo ESP32. | Archivo en LittleFS: más código y desgaste similar para un solo valor. |

## Preguntas abiertas

| ID | Pregunta | Bloquea |
|---|---|---|
| PA-1 | ¿Qué placa exacta y qué GPIO queda libre para el pulsador? | T-02 |

## Fases

| Fase | Objetivo | Entregable comprobable | Verificación de fase | Entregable | Estado |
|---|---|---|---|---|---|
| F1 | Pulsador fiable | El monitor serie distingue pulsaciones cortas y largas sin rebotes. | PF-01, PF-02 (mixtos, en la placa) | no | en curso |
| F2 | Modos y persistencia | El pulsador cambia de modo, enciende y apaga, y el modo sobrevive a un reinicio. | PF-03 a PF-05, con regresión de F1; UAT completa | sí | pendiente |

## Tablero

| ID | Fase | Tarea | Rol | Nivel | Depende de | Estado |
|---|---|---|---|---|---|---|
| T-01 | F1 | Añadir el entorno native de pruebas | programador-arduino | normal | — | hecha |
| T-02 | F1 | Declarar el pin del pulsador | programador-arduino | relevante | — | bloqueada: PA-1 sin responder |
| T-03 | F1 | Clasificar la duración de cada pulsación sin bloqueo | programador-arduino | normal | T-01 | pendiente |
| T-04 | F1 | Emitir eventos del pulsador por el serie | programador-arduino | normal | T-02, T-03 | pendiente |
| T-05 | F2 | Pasar al siguiente modo con pulsación corta | programador-arduino | normal | T-04 | pendiente |
| T-06 | F2 | Encender o apagar con pulsación larga | programador-arduino | normal | T-04 | pendiente |
| T-07 | F2 | Conservar el modo activo tras reiniciar | programador-arduino | normal | T-05 | pendiente |

## Fichas

### T-01 · Añadir el entorno native de pruebas

- **Requisitos:** habilitadora
- **Objetivo:** existe un entorno `native` en el que `pio test` ejecuta pruebas unitarias sin placa.
- **Archivos:** modificar `platformio.ini` · crear `test/test_smoke/test_smoke.cpp` · no tocar los entornos existentes
- **Hecho cuando:**
  - [x] `pio test -e native` ejecuta y pasa una prueba trivial.
  - [x] Los entornos de placa compilan igual que antes.
- **Pruebas:** no aplica: prepara el entorno donde corren las pruebas
- **Verificación:** unitaria · `pio test -e native` y `pio run`
- **Riesgo y autorización:** modifica `platformio.ini` (autorizado al aprobar el documento); comandos `pio test -e native`, `pio run`
- **Notas:** —
- **Ejecución:** 2026-11-12 · `platformio.ini`, `test/test_smoke/test_smoke.cpp` · 1/1 prueba pasada; entornos de placa sin cambios.

### T-02 · Declarar el pin del pulsador

- **Requisitos:** RF-1, RF-2
- **Objetivo:** el pin del pulsador está definido en un único sitio y documentado en la tabla de conexiones.
- **Archivos:** modificar `src/config.h` y `README.md` (tabla de conexiones)
- **Hecho cuando:**
  - [ ] El pin está en `src/config.h` como `constexpr`, con su modo (`INPUT_PULLUP`).
  - [ ] El pin no es de arranque, de flash ni de solo entrada en la placa elegida.
  - [ ] La tabla de conexiones del README incluye el pulsador.
- **Pruebas:** no aplica: declara un pin; se verifica con compilación y revisión contra la hoja de datos
- **Verificación:** compilación y revisión · `pio run` y revisión del pin contra la hoja de datos de la placa
- **Riesgo y autorización:** cambio de hardware (pin nuevo): autorización explícita del pin elegido
- **Notas:** pendiente de PA-1.
- **Ejecución:** —

### T-03 · Clasificar la duración de cada pulsación sin bloqueo

- **Requisitos:** RF-1, RF-2
- **Objetivo:** una clase pura recibe el nivel del pin y el tiempo, y devuelve «corta», «larga» o nada, filtrando rebotes.
- **Archivos:** crear `src/input/button_classifier.h`, `src/input/button_classifier.cpp`, `test/test_button/test_button.cpp`
- **Hecho cuando:**
  - [ ] Un rebote de menos de 30 ms no genera evento.
  - [ ] Una pulsación de menos de 1 s genera «corta» al soltar.
  - [ ] Una pulsación de 1 s o más genera «larga» una sola vez.
  - [ ] La clase no llama a `digitalRead`, `millis` ni `delay`.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native -f test_button`
- **Riesgo y autorización:** ninguno
- **Notas:** el tiempo se inyecta para poder probarla sin placa (DT-1).
- **Ejecución:** —

### T-04 · Emitir eventos del pulsador por el serie

- **Requisitos:** RF-1, RF-2
- **Objetivo:** el firmware lee el pin, usa el clasificador y escribe cada evento en el monitor serie.
- **Archivos:** crear `src/input/button_input.cpp`, `src/input/button_input.h` · modificar `src/main.cpp`
- **Hecho cuando:**
  - [ ] Cada pulsación corta escribe una línea «[btn] corta» y cada larga «[btn] larga».
  - [ ] El bucle principal no usa `delay()` para el pulsador.
- **Pruebas:** tdd
- **Verificación:** placa · `pio run -t upload` y `pio device monitor`; 10 cortas y 3 largas dan 13 líneas correctas
- **Riesgo y autorización:** comandos `pio run -t upload`, `pio device monitor`
- **Notas:** —
- **Ejecución:** —

### T-05 · Pasar al siguiente modo con pulsación corta

- **Requisitos:** RF-1
- **Objetivo:** una pulsación corta activa el siguiente modo, volviendo al primero tras el último.
- **Archivos:** modificar `src/input/button_input.cpp` y el módulo que gestiona los modos
- **Hecho cuando:**
  - [ ] Con N modos, N pulsaciones cortas vuelven al modo inicial.
- **Pruebas:** tdd
- **Verificación:** placa · recorrer todos los modos y comprobar el modo activo en el serie
- **Riesgo y autorización:** comandos de subida y monitor
- **Notas:** —
- **Ejecución:** —

### T-06 · Encender o apagar con pulsación larga

- **Requisitos:** RF-2
- **Objetivo:** una pulsación larga alterna entre encendido y apagado sin cambiar el modo.
- **Archivos:** modificar `src/input/button_input.cpp`
- **Hecho cuando:**
  - [ ] Una pulsación larga apaga; otra enciende con el mismo modo de antes.
- **Pruebas:** tdd
- **Verificación:** placa · procedimiento descrito en el criterio
- **Riesgo y autorización:** comandos de subida y monitor
- **Notas:** —
- **Ejecución:** —

### T-07 · Conservar el modo activo tras reiniciar

- **Requisitos:** RF-3
- **Objetivo:** el modo activo se guarda al cambiar y se restaura al arrancar.
- **Archivos:** crear `src/storage/mode_store.cpp`, `src/storage/mode_store.h` · modificar el arranque
- **Hecho cuando:**
  - [ ] Tras cambiar de modo y reiniciar, arranca en ese modo.
  - [ ] Solo se escribe en NVS cuando el modo cambia.
- **Pruebas:** tdd
- **Verificación:** placa · cambiar al modo 3, pulsar reset, comprobar en el serie que arranca en el modo 3
- **Riesgo y autorización:** comandos de subida y monitor
- **Notas:** DT-2.
- **Ejecución:** —

## Bitácora

### 2026-11-12 · Documento aprobado

- **Decisiones y avisos:** el usuario autoriza al aprobar la modificación de `platformio.ini` de T-01.
- **Siguiente:** F1, primera tarea T-01.

### 2026-11-12 · T-02 bloqueada

- **Decisiones y avisos:** falta saber la placa y el GPIO libre (PA-1). Se sigue con T-03, que no depende de ello.
- **Siguiente:** T-03; responder PA-1 para desbloquear T-02.

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-12 | Documento aprobado. | — |
