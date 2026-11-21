# Voz conservador

- **Tema:** Consulta de pedidos para el equipo comercial
- **Voz:** conservador
- **Fecha:** 2026-11-19

## Postura en una frase

Lo más sencillo que cumple lo pedido es una consulta de solo lectura sobre lo que ya existe.

## Supuestos del análisis que cuestiono

| # | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | La aplicación debe gestionar los roles | El directorio de la empresa ya los gestiona y basta con leerlos. |

## Lo que funciona y conviene conservar

El análisis deja fuera crear, cambiar o cancelar pedidos: eso sigue en el sistema de ventas (Fuera de alcance).

## Lo que veo

| # | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Importante | El análisis mezcla la consulta con la gestión de roles, que ya se hace en el directorio de la empresa. |

## Lo que propongo

| # | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1 | Dejar fuera la gestión de roles: se hace en el directorio y la aplicación solo los lee | 2 días menos | Menos código y menos riesgo | Un trámite más para el responsable |

Mi propuesta principal: P-1

## Riesgos sin solución

Ninguno: cada riesgo que vi tiene una propuesta concreta.

## Lo que cambiaría mi voto

Que el directorio no pudiera exponer los roles a la aplicación.

## Lo que no sé

Si el directorio de la empresa publica roles por grupo.

## Veredicto

Veredicto: a favor con condiciones, Exige recortar la gestión de roles del alcance.
