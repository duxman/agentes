# Análisis: botón para cambiar de modo

- **Petición de origen:** usuario, 2026-11-12, en conversación
- **Tamaño:** S
- **Estado:** aprobado
- **Fecha:** 2026-11-12
- **Nivel de seguridad:** no aplica (firmware)

## Objetivo

Que quien usa la tira de LED cambie de modo de iluminación y la encienda o apague con un único pulsador físico, sin aplicación ni red. Se sabrá que funciona cuando las tres acciones de RF-1 a RF-3 se cumplan en la placa.

## Actores

| ID | Actor | Qué hace con el sistema |
|---|---|---|
| AT-1 | Persona que usa la tira | Pulsa el botón |

## Casos de uso

| ID | Caso de uso | Actor | Flujo principal | Flujos alternativos y errores |
|---|---|---|---|---|
| CU-1 | Cambiar de modo | AT-1 | 1. Pulsa y suelta en menos de 1 s. 2. La tira pasa al siguiente modo. | Rebote eléctrico: no cambia nada. Último modo: vuelve al primero. |
| CU-2 | Encender o apagar | AT-1 | 1. Mantiene pulsado 1 s o más. 2. La tira se enciende o se apaga. | Si se suelta antes de 1 s, es CU-1. |

## Requisitos funcionales

| ID | Requisito | Criterio de aceptación | Prioridad | Origen |
|---|---|---|---|---|
| RF-1 | Una pulsación corta pasa al siguiente modo. | Dado el modo n, cuando se pulsa menos de 1 s, entonces el modo es n+1 (o el primero si n era el último). | imprescindible | usuario |
| RF-2 | Una pulsación de 1 s o más enciende o apaga la iluminación. | Dada la tira encendida, cuando se pulsa 1 s o más, entonces se apaga; y al revés. | imprescindible | usuario |
| RF-3 | El modo activo se conserva tras reiniciar. | Dado el modo n, cuando la placa se reinicia, entonces arranca en el modo n. | importante | usuario |

## Reglas de negocio

| ID | Regla | Valor exacto y límite | Origen |
|---|---|---|---|
| RN-1 | Umbral de pulsación larga | 1.000 ms o más es larga; 999 ms o menos es corta | usuario |
| RN-2 | Rebote | Un cambio de nivel de menos de 30 ms no cuenta como pulsación | usuario, PA-2 resuelta |

## Entradas y datos

| ID | Dato | De dónde llega | Válido | Origen |
|---|---|---|---|---|
| DE-1 | Nivel del pulsador | GPIO de entrada | alto o bajo, con rebote | hardware |
| DE-2 | Modo guardado | Memoria no volátil | entero de 0 al número de modos − 1 | RF-3 |

## Requisitos no funcionales

| ID | Atributo | Requisito medible | Origen |
|---|---|---|---|
| RNF-1 | Respuesta | El bucle principal no se detiene más de 10 ms por el pulsador | reglas de firmware |
| RNF-2 | Durabilidad de la memoria | 0 escrituras en la memoria si el modo no cambia | usuario |

## Seguridad

No aplica (firmware): la placa no tiene usuarios, red ni datos personales (decisión del usuario, 2026-11-12).

## Restricciones

| ID | Restricción | Origen |
|---|---|---|
| RS-1 | ESP32 con PlatformIO y framework Arduino | proyecto |

## Fuera de alcance

Varios pulsadores, doble pulsación, control por red.

## Preguntas abiertas

Ninguna.

## Supuestos

| ID | Supuesto | Confirmado |
|---|---|---|
| SP-1 | El pulsador va a masa con resistencia de pull-up interna | sí |

## Glosario

- **Modo:** una de las animaciones de luz de la tira.

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-12 | Primera versión | — |
