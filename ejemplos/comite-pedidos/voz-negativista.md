# Voz negativista

- **Tema:** Consulta de pedidos para el equipo comercial
- **Voz:** negativista
- **Fecha:** 2026-11-19

## Postura en una frase

La consulta de pedidos puede acabar mostrando datos de clientes ajenos y nadie se enterará hasta que haya un problema.

## Supuestos del análisis que cuestiono

| # | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | La cartera comercial está siempre al día | El análisis no dice quién la actualiza ni cada cuánto. |

## Lo que funciona y conviene conservar

El análisis ya exige que un pedido ajeno responda como si no existiera (RF-2): no hay que tocarlo.

## Lo que veo

| # | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Crítico | Si la cartera comercial se actualiza tarde, un comercial ve pedidos de clientes que ya no atiende. |
| H-2 | Importante | Si el sistema de ventas cae, la aplicación puede mostrar datos antiguos sin avisar. |
| H-3 | Menor | Nadie ha dicho qué pasa con las bajas del directorio durante la sesión. |

## Lo que propongo

| # | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1 | Consultar la cartera en cada petición, sin caché, y registrar cada consulta | 1 día | Ningún dato ajeno visible | Una consulta más por petición |
| P-2 | H-2 | No enseñar nunca datos antiguos: mostrar un error claro con un código de soporte | medio día | Datos siempre fiables | Más errores visibles si el sistema cae |
| P-3 | H-3 | Revalidar la sesión contra el directorio cada 5 minutos | 1 día | Las bajas surten efecto en minutos | Más llamadas al directorio |

Mi propuesta principal: P-1

## Riesgos sin solución

| # | Gravedad | Riesgo | Por qué no se conoce solución |
|---|---|---|---|
| R-1 | Importante | Un comercial puede copiar a mano un dato que ya vio y compartirlo fuera | Ninguna medida técnica lo impide una vez mostrado; solo la política de uso y la formación |

## Lo que cambiaría mi voto

Que la cartera estuviera en la misma base de datos y se consultara en la misma transacción.

## Lo que no sé

El volumen real de consultas por minuto.

## Veredicto

Veredicto: a favor con condiciones, Exige que P-1 y P-2 entren en el alcance y que se decida qué hacer con el riesgo R-1.
