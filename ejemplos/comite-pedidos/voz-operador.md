# Voz operador

- **Tema:** Consulta de pedidos para el equipo comercial
- **Voz:** operador
- **Fecha:** 2026-11-19

## Postura en una frase

Si falla un lunes por la mañana, hoy el soporte no tendría cómo saber por qué.

## Supuestos del análisis que cuestiono

| # | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | Soporte podrá diagnosticar con lo que ya existe | El análisis no menciona trazas, ni quién despliega ni cómo se vuelve atrás. |

## Lo que funciona y conviene conservar

El análisis ya pide registrar accesos y consultas durante doce meses (SEG-8): es la base para el diagnóstico.

## Lo que veo

| # | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Crítico | No hay trazas con un identificador por consulta, así que soporte no puede seguir un error de un usuario. |
| H-2 | Importante | No se dice quién despliega ni cómo se vuelve atrás si sale mal. |
| H-3 | Menor | Los registros de acceso se guardan doce meses: falta saber dónde y quién los revisa. |

## Lo que propongo

| # | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1 | Un identificador de traza por petición, visible en el error del usuario | 1 día | Soporte sigue cada caso | Algo más de código |
| P-2 | H-2 | Despliegue con paquete único y vuelta atrás documentada en la receta de despliegue | 1 día | Despliegue repetible | Un documento más |
| P-3 | H-3 | Guardar los accesos en una tabla propia con retención de doce meses y un informe mensual | 1 día | Auditoría posible | Una tabla y un informe |

Mi propuesta principal: P-1

## Riesgos sin solución

Ninguno: cada riesgo que vi tiene una propuesta concreta.

## Lo que cambiaría mi voto

Que sistemas ya tuviera un registro centralizado de trazas.

## Lo que no sé

Qué herramienta de registros usa sistemas.

## Veredicto

Veredicto: a favor con condiciones, Exige P-1 y P-2 dentro del alcance.
