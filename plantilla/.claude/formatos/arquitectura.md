# Documento de arquitectura

> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; «Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`; «Experto en bases de datos», `experto-bd`. Los canales directos ya no existen: lo que haga falta va en la entrega.

Dice **cómo se va a construir** lo que pide el análisis funcional, y por qué así. Es la arquitectura que se quiere tener. El documento de diseño (`doc/diseno/`), en cambio, describe el código que ya existe. Lo escribe el Ingeniero de diseño; el Faseador fasea a partir de él y los programadores implementan dentro de él.

## Cuándo hace falta

| Situación | ¿Documento de arquitectura? |
|---|---|
| Proyecto nuevo o análisis funcional nuevo | Sí, antes del faseo. |
| Cambio relevante que toca arquitectura: componentes nuevos, dependencias, interfaces públicas, esquema de datos, despliegue, seguridad | Sí: modo *evaluar impacto*, que actualiza o amplía el documento vigente. |
| Cambio relevante dentro de la arquitectura vigente | No. El Ingeniero de diseño lo confirma en una línea («sin impacto arquitectónico») y el programador planifica. |
| Cambio trivial o normal | No. |

## Reglas

- **Primero el análisis.** Los atributos de calidad y las restricciones salen del análisis, del documento de diseño, del proyecto o de una respuesta del usuario. Cada uno lleva su origen. Lo que no está escrito se pregunta; no se inventa un requisito de rendimiento o de escalabilidad.
- **Lo más simple que cumple.** Entre las alternativas siempre está la más simple que podría funcionar y, si ya hay sistema, «mantener lo que hay». Una alternativa más compleja solo gana si un atributo de calidad priorizado lo exige, y se dice cuál.
- **Sin arquitectura especulativa.** Nada de capas, abstracciones, extensibilidad ni distribución para un futuro que el análisis no pide (`criterios-ingenieria`, criterios 1, 2 y 5). La API de lo que se construye no es especulativa: es una práctica declarada el 2026-12-07 (`.claude/rules/api.md`), y se hace la más simple que sirve. Sí lo es lo que la rodea sin que nadie lo pida: una pasarela, varias versiones a la vez o lo mismo en dos estilos.
- **Respeta lo existente.** Cambiar la arquitectura vigente o una decisión registrada exige decirlo, justificarlo y valorar su coste de migración.
- **Cada decisión, medida.** Se valora contra los atributos priorizados y los criterios de `criterios-ingenieria.md`, con su alternativa descartada, sus consecuencias y su reversibilidad. Cuanto menos reversible, más evidencia.
- **Decide lo estructural, no el detalle.** Componentes, responsabilidades, dirección de las dependencias, contratos, datos, manejo de errores, concurrencia y seguridad. Lo interno de cada componente es del programador y figura en «Lo que no se decide aquí».
- **Plataformas y versiones: las propone el arquitecto.** Para cada plataforma del proyecto (lenguaje, framework, base de datos, herramienta de build) propone la **última versión LTS vigente**; si la plataforma no tiene LTS (Python, por ejemplo), la última versión estable con soporte activo que soporten las dependencias elegidas. Se consulta la fuente oficial **en ese momento** y se anota con su fecha: nunca de memoria. En un proyecto existente manda la versión que ya fija (queda como «impuesta por el proyecto») y cambiarla es una decisión de arquitectura con su coste de migración. Los programadores no eligen versión: usan la de este cuadro. Si hay pantallas, el cuadro dice también el **marco de frontend** (sin marco, Angular o React) que el usuario eligió, con la versión de Node y del marco y el catálogo de componentes de la empresa que se usa (`rules/frontend-marco.md`).
- **Dependencias** según la política de versiones de cada tecnología: línea mayor, nunca de memoria, y se dice en la entrega.

## Estructura

Siempre estas secciones, en este orden y con estos nombres (las lee `tools/check_arquitectura.py`):

````markdown
# Arquitectura: <nombre>

- **Análisis de origen:** `…`
- **Documento de diseño:** `doc/diseno/…` o «proyecto nuevo»
- **Estado:** borrador | cuestionado | aprobado | vigente | sustituido
- **Fecha:** AAAA-MM-DD

## Contexto y alcance

Qué sistema es, qué cubre este documento y qué queda fuera.

## Atributos de calidad

| ID | Atributo | Prioridad | Qué significa aquí | Origen |
|---|---|---|---|---|
| AC-1 | Simplicidad | 1 | <comprobable: «un desarrollador nuevo entiende el flujo en una tarde»> | <análisis §…, usuario, proyecto> |

## Restricciones

| ID | Restricción | Origen |
|---|---|---|
| RS-1 | <tecnología, hardware, plataforma, plazo, equipo> | … |

## Plataformas y versiones

| Plataforma | Versión | Tipo de soporte | Fuente y fecha | Motivo |
|---|---|---|---|---|
| <lenguaje, framework, base de datos, herramienta de build> | <versión> | LTS \| estable sin LTS \| impuesta por el proyecto | <fuente oficial consultada y fecha> | <por qué esta> |

## Alternativas

| ID | Alternativa | A favor | En contra | Veredicto |
|---|---|---|---|---|
| ALT-1 | <la más simple que podría funcionar> | … | … | elegida / descartada: <motivo y AC-n> |

## Decisiones

| ID | Decisión | Justifican | Alternativa descartada | Consecuencias | Reversibilidad |
|---|---|---|---|---|---|
| DA-1 | … | AC-1, AC-3 | … | … | fácil / costosa / irreversible |

## Componentes

| ID | Componente | Responsabilidad | Depende de | Ubicación |
|---|---|---|---|---|
| C-1 | … | <una frase> | C-2 / — | `src/…` |

## Interfaces y contratos

APIs, formatos, protocolos y pines entre componentes y con el exterior: lo que no puede cambiar en silencio.

Todo lo que se construye se ofrece por una API (`.claude/rules/api.md`). De cada una: estilo (REST con OpenAPI salvo motivo), contrato (`doc/api/…`), autenticación y **MCP interno:** qué operaciones se ofrecen (las lecturas, por defecto; lo que escribe o borra, con decisión escrita) o «ninguna», con su motivo.

## Datos

Modelo, persistencia, quién es dueño de cada dato, migración desde lo que hay.

## Errores, concurrencia y seguridad

Cómo se detectan y propagan los errores, qué corre a la vez y cómo se protege, qué se valida en cada borde. Si el análisis dice «Acceso de empresa: sí», además lo del apartado 5 de `acceso-empresa.md`.

## Trazabilidad

| Requisito | Componentes |
|---|---|
| RF-1 | C-1, C-2 |

## Impacto en lo existente

Zonas frágiles que se tocan y su caracterización previa (del documento de diseño), migraciones, compatibilidad. «Proyecto nuevo» si no hay nada.

## Riesgos

| ID | Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|---|
| RG-1 | … | baja / media / alta | bajo / medio / alto | … |

## Lo que no se decide aquí

Lo que queda a criterio del programador dentro de cada componente.

## Preguntas abiertas

## Cambios
````

Lo que el validador exige:
- Atributos con prioridades distintas y origen.
- Al menos dos alternativas y exactamente una elegida.
- Cada decisión justificada por atributos que existen, con alternativa descartada y reversibilidad.
- Componentes sin dependencias circulares ni hacia componentes que no existen.
- Cada requisito llevado a un componente, y cada componente respaldado por un requisito o marcado `habilitador` en su responsabilidad.
- Cada riesgo con su mitigación.

## Cómo lo usan los demás

- **Faseador:** las «Decisiones técnicas» del documento de tareas citan las decisiones `DA-n`. Solo añade las propias del faseo (orden, cortes). Las tareas se agrupan por componentes `C-n`. Si necesita decidir algo de arquitectura, no lo hace: lo consulta o lo escala.
- **Programadores:** implementan dentro del componente de su tarea. Si una tarea no encaja en la arquitectura, no la cambian por su cuenta: lo dicen en su entrega.
- **Probador funcional:** los atributos de calidad con medida dan casos de robustez y rendimiento. Los contratos dan casos de compatibilidad.
- **Cuestionador técnico:** el documento entero pasa por él antes de aprobarse (obligatorio).
- **Memoria de decisiones:** cada `DA-n` aprobada, con su acta, se registra allí.
