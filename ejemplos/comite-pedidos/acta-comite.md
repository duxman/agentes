# Acta del comité · Consulta de pedidos para el equipo comercial

## Tema y fuentes

Se examinó el análisis `analisis-empresarial-seguridad.md` y la memoria de decisiones. Las seis voces trabajaron por separado, cada una con su lente de evidencia.

Esto es un generador de ángulos y compromisos, no un tribunal: que varias voces coincidan no es evidencia.

## Posturas

| Voz | Veredicto | Su propuesta principal |
|---|---|---|
| Negativista | a favor con condiciones | P-1: consultar la cartera en cada petición |
| Conservador | a favor con condiciones | P-1: dejar fuera la gestión de roles |
| Optimista | a favor | P-2: limitarlo a una consulta con la interfaz preparada |
| Tecnólogo | a favor con condiciones | P-1: una vista de solo lectura en ventas como contrato |
| Operador | a favor con condiciones | P-1: identificador de traza por petición |
| Negocio | a favor | P-1: medir las consultas actuales antes de empezar |

## Condiciones y vetos

| Voz | Qué exige para no estar en contra | Cita literal |
|---|---|---|
| Negativista | P-1 y P-2 dentro del alcance y decidir sobre R-1 | «Exige que P-1 y P-2 entren en el alcance y que se decida qué hacer con el riesgo R-1.» |
| Conservador | Recortar la gestión de roles | «Exige recortar la gestión de roles del alcance.» |
| Tecnólogo | La vista como contrato | «Exige la vista de solo lectura como contrato (P-1).» |
| Operador | Trazas y vuelta atrás dentro del alcance | «Exige P-1 y P-2 dentro del alcance.» |

## Acuerdos

- Las seis voces apoyan hacerlo; cuatro con condiciones.
- Cuatro voces piden no mostrar nunca datos que puedan ser ajenos o antiguos (negativista:P-1, negativista:P-2, tecnologo:P-1 y operador:P-1).

## Contradicciones fácticas

Ninguna: las voces no afirman hechos incompatibles sobre el análisis.

## Choques

- **Interfaz genérica o consulta única.** optimista:P-1 (interfaz genérica, un día más) frente a conservador:P-1 (recortar). El optimista admite la versión mínima (optimista:P-2).
- **Medir primero o empezar ya.** negocio:P-1 (una semana de medición) frente a operador:P-1 y tecnologo:P-1 (empezar con la vista y las trazas mientras se mide).

## Opciones para el usuario

### Opción A · Alcance con las condiciones

- **Incluye:** negativista:P-1, negativista:P-2, conservador:P-1, tecnologo:P-1, operador:P-1, operador:P-2.
- **A favor:** conservador, negativista, tecnólogo, operador.
- **En contra:** ninguna.
- **Coste:** unos 5 días. **Riesgo principal:** no medir el valor antes. **Renuncia a:** la interfaz genérica.

### Opción B · mínima

- **Incluye:** conservador:P-1, negativista:P-2, optimista:P-2.
- **A favor:** conservador, optimista.
- **En contra:** operador (sin trazas ni vuelta atrás).
- **Coste:** unos 3 días. **Riesgo principal:** soporte sin trazas. **Renuncia a:** la vista de contrato y las trazas.

### Opción C · A, más medición previa y base genérica

- **Incluye:** todo lo de A, negocio:P-1 y optimista:P-1.
- **A favor:** negocio, optimista.
- **En contra:** conservador (más alcance).
- **Coste:** unos 6 días y una semana de espera. **Riesgo principal:** retraso. **Renuncia a:** empezar ya.

## Riesgos sin solución

- negativista:R-1: un comercial puede copiar a mano un dato que ya vio y compartirlo fuera. Ninguna medida técnica lo impide. **Decisión del usuario: aceptar el riesgo por escrito o replantear.**

## Preguntas abiertas

- ¿Puede el equipo de ventas crear una vista de solo lectura para la aplicación?
- ¿Qué herramienta de registros usa sistemas?

## Cambios para el análisis

| Cambio | Tipo | Origen |
|---|---|---|
| Quitar la gestión de roles del alcance | reapertura | conservador:P-1 |
| Añadir el requisito de datos siempre frescos | ampliación | negativista:P-2 |
| Añadir el identificador de traza por petición | ampliación | operador:P-1 |

## Decisión

Decide: el usuario
