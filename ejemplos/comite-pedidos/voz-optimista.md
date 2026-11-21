# Voz optimista

- **Tema:** Consulta de pedidos para el equipo comercial
- **Voz:** optimista
- **Fecha:** 2026-11-19

## Postura en una frase

Es una buena base para que el comercial consulte más cosas mañana, si no se construye cerrada.

## Supuestos del análisis que cuestiono

| # | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | Solo habrá consulta de pedidos | La petición original habla de «ver el estado» de varias cosas y solo detalla los pedidos. |

## Lo que funciona y conviene conservar

La búsqueda por número de pedido es un caso de uso pequeño y claro, fácil de ampliar (CU-1).

## Lo que veo

| # | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Importante | Si el diseño se ata a pedidos, añadir facturas o presupuestos dentro de un año costará rehacerlo. |
| H-2 | Menor | Construir de más hoy retrasaría una entrega que el negocio necesita ya. |

## Lo que propongo

| # | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1 | Separar «qué se consulta» de «cómo se muestra» con una interfaz de consulta genérica | 1 día | Añadir otra consulta cuesta horas | Un día más ahora |
| P-2 | H-2 | Limitarlo a una sola consulta ahora y dejar la interfaz preparada, sin más | 0 | Entrega en plazo | Las otras consultas esperan |

Mi propuesta principal: P-2

## Riesgos sin solución

Ninguno: cada riesgo que vi tiene una propuesta concreta.

## Lo que cambiaría mi voto

Que el negocio confirme que no habrá más consultas en dos años.

## Lo que no sé

Qué otras consultas pedirán.

## Veredicto

Veredicto: a favor, la base genérica es barata si se limita a una consulta.
