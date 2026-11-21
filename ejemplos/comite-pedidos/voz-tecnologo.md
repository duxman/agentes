# Voz tecnologo

- **Tema:** Consulta de pedidos para el equipo comercial
- **Voz:** tecnologo
- **Fecha:** 2026-11-19

## Postura en una frase

Una arquitectura de eventos daría tiempo real, pero para una consulta de lectura es más de lo que hace falta.

## Supuestos del análisis que cuestiono

| # | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | Se puede leer directamente de la base de ventas | El análisis no dice si ventas permite lecturas directas ni si su esquema es estable. |

## Lo que funciona y conviene conservar

El análisis fija un usuario de solo lectura para la base de ventas (SEG-10), lo que ya limita el daño.

## Lo que veo

| # | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Importante | Consultar la base de ventas directamente acopla la aplicación a su esquema. |
| H-2 | Menor | Sin un contrato de datos propio, un cambio en ventas rompe la aplicación en silencio. |

## Lo que propongo

| # | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1 | Una vista de solo lectura en la base de ventas como contrato estable | medio día | Esquema desacoplado | Hay que pedirla a quien administra ventas |
| P-2 | H-2 | Una prueba de contrato que falla si la vista cambia | medio día | Se detecta el cambio de ventas | Una prueba más que mantener |

Mi propuesta principal: P-1

## Riesgos sin solución

Ninguno: cada riesgo que vi tiene una propuesta concreta.

## Lo que cambiaría mi voto

Que el equipo de ventas no pudiera crear vistas.

## Lo que no sé

Si hay vistas autorizadas en ventas.

## Veredicto

Veredicto: a favor con condiciones, Exige la vista de solo lectura como contrato (P-1).
