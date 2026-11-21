# Diseño: controlador de riego

- **Alcance analizado:** `src/` completo
- **Commit analizado:** a1b2c3d
- **Estado:** pendiente de respuestas
- **Última sesión:** 2026-11-13

## Finalidad

Controla el riego de un huerto: lee la humedad del suelo y abre una electroválvula cuando baja de un umbral (deducido, por los nombres `soilRaw` y `valveOpen` y el flujo de `loop()`). Pendiente de confirmar: P-1.

## Contexto y límites

Entra: un sensor de humedad analógico y un pulsador. Sale: una electroválvula por relé y mensajes por el serie (leído, `src/main.cpp:12-30`).

## Módulos

| ID | Módulo | Ruta | Responsabilidad | Certeza | Cobertura |
|---|---|---|---|---|---|
| M-1 | Bucle principal | `src/main.cpp` | Lee el sensor y decide si regar | leído | entendido |
| M-2 | Utilidades | `src/util.cpp` | Conversiones y una función sin llamadas | deducido | leído |

## Funcionalidades

| ID | Funcionalidad (comportamiento observable) | Dónde | Certeza | Evidencia |
|---|---|---|---|---|
| F-1 | Abre la válvula si la humedad baja de un umbral | `src/main.cpp:41` | leído | `if (soilRaw > 2900) valveOpen()` |
| F-2 | El pulsador fuerza un riego manual | `src/main.cpp:55` | deducido | el pin 4 llama a `valveOpen()` al pulsarse |

## Flujos

1. `setup()` configura pines y serie (`src/main.cpp:12`).
2. `loop()` lee el sensor cada 5 s y, si supera el umbral, abre la válvula 20 s (`src/main.cpp:35-48`).

## Datos y estado

Sin persistencia. El estado de la válvula vive en una variable global `valveState` (leído, `src/main.cpp:8`).

## Contratos externos

Mensajes por el serie con el formato `H:<valor>` (leído, `src/main.cpp:44`). Puede haber algo que los lea: P-2.

## Reglas implícitas

| ID | Regla | Dónde | Certeza | Evidencia |
|---|---|---|---|---|
| R-1 | Lecturas por encima de 2900 se consideran «seco» (lectura alta = seco) | `src/main.cpp:41` | leído | constante sin nombre |
| R-2 | Riego fijo de 20 s | `src/main.cpp:46` | leído | `delay(20000)` |

## Decisiones deducidas

| ID | Qué parece decidido | Porqué probable | Certeza |
|---|---|---|---|
| D-1 | Riego bloqueante con `delay()` | Simplicidad; nada más corre a la vez | supuesto |

## Zonas frágiles

| ID | Zona | Riesgo | Dónde |
|---|---|---|---|
| Z-1 | Bucle de riego | Bloquea 20 s: el pulsador no responde mientras riega | `src/main.cpp:46` |
| Z-2 | `calibrate()` | Parece código muerto; no se borra hasta confirmar | `src/util.cpp:30` |

## Preguntas abiertas

| ID | Pregunta | Por qué importa | Bloquea | Respuesta |
|---|---|---|---|---|
| P-1 | ¿Es un controlador de riego para un huerto, con un solo sector? | Es la finalidad: todo se interpreta a su luz | M-1 | |
| P-2 | ¿Algún programa o pantalla lee los mensajes `H:<valor>` del serie? | Si sí, el formato es un contrato y no puede cambiar | F-1 | |
| P-3 | ¿El umbral 2900 se calibró para este sensor o es provisional? | Decide si es una regla de negocio o un valor a parametrizar | R-1 | 2026-11-13: calibrado a mano para este sensor |

## Pruebas de caracterización

| ID | Comportamiento que fija | Zona | Cómo | Estado |
|---|---|---|---|---|
| C-1 | Con lectura 2901 abre la válvula 20 s; con 2900 no | Z-1 | placa con potenciómetro en lugar del sensor y serie | propuesta |

## Cómo trabajar con este código

Compila con `pio run` (supuesto: hay `platformio.ini` con un entorno `uno`). No tocar Z-1 sin C-1 hecha.

## Sesiones

| Fecha | Analizado | Queda pendiente |
|---|---|---|
| 2026-11-13 | Mapa, M-1 entero, M-2 por encima | Profundizar M-2 y respuestas a P-1 y P-2 |

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-13 | Primera versión | Exploración |
