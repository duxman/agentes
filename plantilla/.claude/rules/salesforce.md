---
paths:
  - "**/*.cls"
  - "**/*.trigger"
  - "**/*.apex"
  - "**/*.soql"
  - "**/lwc/**"
  - "**/aura/**"
  - "**/*-meta.xml"
  - "**/sfdx-project.json"
  - "**/package.xml"
  - "**/destructiveChanges*.xml"
  - "**/.forceignore"
---

# Salesforce en este repositorio

Estas reglas aplican al crear o modificar Apex, triggers, Lightning Web Components y metadatos de Salesforce, y al usar la CLI `sf`. No se relajan por prisa ni por un pedido amplio.

El proceso de trabajo (escala del cambio, alcance, aviso antes de eliminar, fases atómicas, prácticas declaradas, firma y bloque de cierre) está en [proceso-comun.md](proceso-comun.md), y el grafo en `.claude/formatos/graphify.md`. Aquí solo va lo propio de Salesforce. Cada regla está escrita en un único sitio.

## Premisas propias de Salesforce

- **Antes de programar, se mira si lo resuelve la plataforma.** Un campo de fórmula, una regla de validación, un flujo o un componente base suelen bastar. Esa decisión es de la arquitectura (`doc/arquitectura/`): el programador sigue lo que dice su tarea y, si ve que sobra código, lo dice en su entrega.
- **Documentación en código.** Estándar completo de [documentacion-codigo.md](../formatos/documentacion-codigo.md): ApexDoc (`/** … */` con `@description`, `@param`, `@return` y `@throws`) en toda clase, interfaz, trigger y método salvo los triviales; JSDoc en el JavaScript de los componentes; y comentarios dentro del código que explican qué hace y para qué sirve.
- **Documentación del proyecto.** Con cada desarrollo se actualizan el `CHANGELOG` (o `RELEASE_NOTES`), el `README`, la memoria de decisiones y la documentación necesaria, en la medida que fija la escala del cambio. Un desarrollo no está terminado sin ello.
- **Cabecera de auditoría.** Todo archivo de código (`.cls`, `.trigger`, y el `.js` de cada componente) abre con un comentario de cabecera con los cuatro datos del equipo:
  1. **Versión del archivo** (SemVer `MAJOR.MINOR.PATCH`): empieza en `1.0.0` y sube cada vez que el archivo cambia.
  2. **Fecha y hora de la última modificación** (`AAAA-MM-DD HH:MM ±HH:MM`). **No las escribes tú**: pones una cualquiera y la estampa el sistema con `python tools/check_cabecera.py --git --estampar` al cerrar la tarea.
  3. **Función del archivo**: una o dos líneas que dicen qué hace y para qué sirve.
  4. **Último cambio**: una línea. El historial vive en el `CHANGELOG` y en el control de versiones.
  - Los metadatos XML (`-meta.xml`, objetos, permisos) no llevan cabecera: su cambio se anota en el `CHANGELOG` nombrando el archivo.
- **Registro de decisiones.** Cada decisión, su porqué y su impacto van a la memoria de decisiones del repositorio (ver «Memoria del repositorio» en el proceso común).
- **Cambios de riesgo en Salesforce.** A efectos del punto 4 del proceso común, cuenta:
  - cambiar la firma de un método `public` o `global`, o de uno `@AuraEnabled` o `@InvocableMethod` (lo usan componentes y flujos que no se ven desde el código);
  - cambiar la palabra de `sharing` de una clase o el modo de acceso a datos (usuario o sistema);
  - cambiar los eventos de un trigger o el orden en que actúa con flujos y reglas del mismo objeto;
  - renombrar, cambiar de tipo o borrar un campo, un objeto o un tipo de registro; cualquier manifiesto de cambios destructivos;
  - tocar permisos (conjuntos de permisos, perfiles, reglas de colaboración) o una regla de validación;
  - subir `sourceApiVersion` o la `apiVersion` de un componente.
- **Versiones fijadas.** La versión de la API es la de `sfdx-project.json` (`sourceApiVersion`). Lo nuevo nace con esa versión; no se sube ni se baja sin decirlo. En un proyecto nuevo la propone el arquitecto en «Plataformas y versiones», con fuente oficial y fecha.
- **Las herramientas del proyecto mandan.** Si el proyecto ya configura formateador (Prettier), analizador (PMD, Salesforce Code Analyzer) o ESLint, se usan esos y su configuración. No se introduce otro ni se cambia su configuración sin decirlo.
- **Convenciones.** Identificadores en inglés. Clases en `PascalCase`, métodos y variables en `camelCase`, constantes en `UPPER_SNAKE_CASE`; nombres de la API de campos y objetos propios como ya los nombre el proyecto. El código existente manda si ya usa otro criterio.
- **Sin guía de estilo inventada.** El baseline es lo escrito en estas instrucciones y en las fuentes de referencia. Lo demás se decide con criterio y se dice.

## Organizaciones: cuál es cuál

Apex no se ejecuta en local: compilar y probar es desplegar a una organización. Por eso hay que saber siempre contra cuál se trabaja.

- **Organización de desarrollo** es una *scratch org* o el *sandbox* que el proyecto declare como de desarrollo, con su alias escrito en la arquitectura o en el README. Si no está escrito cuál es, **es una pregunta**: no se despliega «a la que esté por defecto».
- Toda orden nombra la organización con `--target-org <alias>`. No se confía en la organización por defecto del equipo de quien ejecuta.
- **Iniciar sesión lo hace el usuario** (`sf org login web` abre el navegador). Si falta la sesión o ha caducado, se dice qué alias falta y se sigue con lo que no dependa de ella. No se guardan en el repositorio credenciales, URL de autenticación ni las carpetas `.sf/` y `.sfdx/`.
- `sf org list` dice qué organizaciones hay y cuáles son scratch.

## Órdenes

Se usa la CLI `sf`. Las órdenes antiguas `sfdx force:…` no se escriben.

| Qué | Orden | ¿Se consulta antes? |
|---|---|---|
| Desplegar a **desarrollo** para compilar y probar | `sf project deploy start --source-dir <ruta> --target-org <alias>` (o `--metadata`, o `--manifest package.xml`) | No. Es el equivalente a compilar. |
| Ejecutar pruebas Apex en desarrollo | `sf apex run test --class-names <Clase> --code-coverage --result-format human --wait 10 --target-org <alias>` | No. |
| Ver cómo va un despliegue | `sf project deploy report --use-most-recent` (o `--job-id <id>`) | No. **Nunca** se repite `deploy start` para mirar el estado. |
| Traer metadatos de la organización | `sf project retrieve start --metadata <Tipo:Nombre> --target-org <alias>` | No, pero sobrescribe archivos locales: se mira antes qué cambia (`sf project retrieve preview`). |
| Consultar datos | `sf data query --query "…" --target-org <alias>` | No en desarrollo. En una organización con datos reales, sí. |
| Crear o borrar una scratch org | `sf org create scratch …`, `sf org delete scratch …` | Sí: gasta el cupo del Dev Hub y borra lo que hubiera en ella. |
| Cargar, cambiar o borrar registros | `sf data import …`, `sf data delete …` y similares | En desarrollo con datos de prueba, no. En cualquier otra, sí. |
| Validar o desplegar a **cualquier otra organización** (integración, UAT, producción) | `sf project deploy validate …`, `sf project deploy start …` | **Sí, siempre.** Producción la despliega el usuario: el agente deja el manifiesto, la orden exacta y el resultado de la validación. |
| Cambios destructivos | `--pre-destructive-changes` / `--post-destructive-changes` con su manifiesto | **Sí, siempre**, también en desarrollo si borra un campo u objeto con datos (proceso común, §3). |

- `--ignore-errors` e `--ignore-warnings` no se usan nunca fuera de desarrollo, y en desarrollo se dice por qué.
- Niveles de prueba de un despliegue (`--test-level`): `NoTestRun`, `RunSpecifiedTests` (con `--tests`), `RunLocalTests`, `RunAllTestsInOrg`, `RunRelevantTests`. En desarrollo, las de la tarea; al validar para una entrega, `RunLocalTests` salvo que la arquitectura diga otra cosa.
- Un despliegue largo se lanza con `--async` y se sigue con `sf project deploy report` o `sf project deploy resume`; se cancela con `sf project deploy cancel`.

## Proyecto y metadatos

- Formato de origen (`force-app/main/default/…`), como lo tenga el proyecto. Cada `.cls` y cada `.trigger` va con su `-meta.xml`; cada componente LWC, con su `.js-meta.xml`.
- **Permisos por conjuntos de permisos**, no editando perfiles. Lo que el cambio necesita para funcionar (acceso a la clase, al campo, al objeto) va en el mismo cambio: un campo nuevo sin permiso no lo ve nadie.
- **Nada fijo en el código:** ni identificadores de registro, ni URL, ni nombres de usuario. La configuración va en metadatos personalizados o ajustes personalizados; las direcciones y credenciales de otros sistemas, en credenciales con nombre (*Named Credentials*). Ningún secreto en el repositorio.
- `.forceignore` y `package.xml` se mantienen al día con lo que el cambio añade.
- Lo declarativo que el cambio toca (flujos, reglas de validación) se versiona como metadato igual que el código. Si el objeto ya tiene flujos o reglas, se dice antes de añadirle un trigger: comparten orden de ejecución.

## Instrucciones de Salesforce

| Archivo | Qué manda |
|---|---|
| [salesforce-apex.md](salesforce-apex.md) | Apex: operaciones masivas, límites, triggers, acceso a datos en modo usuario, errores, asíncrono. |
| [salesforce-pruebas.md](salesforce-pruebas.md) | Pruebas Apex y de componentes, TDD y cobertura. |
| [salesforce-lwc.md](salesforce-lwc.md) | Lightning Web Components: componentes base, SLDS, datos, plantillas y accesibilidad. |

## Prácticas declaradas (registro)

Registro fechado. El texto de cada regla vive en el archivo de la última columna. Si una práctica nueva contradice otra, se dice cuál se ha seguido y se escribe la resolución.

| Fecha | Práctica declarada | Dónde vive la regla |
|---|---|---|
| 2026-12-07 | Programador Salesforce, pedido por el usuario. Sus reglas salen de las skills que entregó (Apex, CLI `sf` y LWC) y de la documentación oficial consultada ese día. **Pendientes de que el usuario las revise.** | Este archivo y los `salesforce-*` |
| 2026-12-07 | Se extienden a Salesforce las prácticas generales del equipo: documentar siempre, avisar antes de eliminar, fases atómicas, cabecera de auditoría, CHANGELOG, registro de decisiones y TDD. Sin guardián ni autorizaciones previas (decisión del 2026-12-06): se consulta solo lo caro de deshacer. | `proceso-comun` §2–§7 |
| 2026-12-07 | Desplegar a la organización de desarrollo cuenta como compilar y no se consulta; a cualquier otra, sí. Producción la despliega el usuario. | «Órdenes» |

## Fuentes de referencia

Se consultan solo si hace falta, citando la fuente; no sustituyen a estas instrucciones.

- Apex: Apex Developer Guide y Apex Reference Guide (developer.salesforce.com).
- CLI: Salesforce CLI Command Reference (`sf <orden> --help` dice lo mismo sin salir de la terminal).
- Componentes: Lightning Web Components Developer Guide (lwc.dev) y la biblioteca de componentes; Lightning Design System (SLDS).
- Metadatos: Metadata API Developer Guide.
- Seguridad: Secure Coding Guide de Salesforce; OWASP para lo que no es propio de la plataforma.
- Las skills oficiales de Salesforce que instala `instalar.py --salesforce` en `.claude/skills/` (ver abajo).

## Skill oficial de Salesforce

Salesforce publica su biblioteca de skills (`forcedotcom/sf-skills`, Apache-2.0, más de 60 skills) y un plugin oficial para Claude Code (consultado el 2026-12-19, developer.salesforce.com). Es la que se usa para Apex, pruebas, LWC, flujos y metadatos. El paquete **lleva una copia** (`skills/externas/salesforce/`, con su origen y commit en `ORIGEN.md`) y `instalar.py --salesforce` copia 23 del núcleo a `.claude/skills/` (`--skills-todas` copia las 275). Para actualizarlas, en el paquete: `python actualizar_skills.py --solo salesforce` (lee el cambio antes de aceptarlo). Alternativa sin el paquete, a cargo del usuario (descarga código; antes se lee cada `SKILL.md`):

```
claude plugin install salesforce-development@claude-plugins-official
npx skills add forcedotcom/sf-skills
```

La primera instala el plugin con todas las skills; la segunda solo las skills y pide Node.js 22.20 o posterior. Cuatro (`platform-destructive-deploy`, `platform-environment-validate`, `platform-capability-search` y `platform-lsp-integrate`) necesitan el plugin. Se piden las tareas por acción, objeto y resultado, no por nombre de skill.

**Precedencia:** lo que pide el usuario → las reglas de este equipo → la skill oficial. Aunque sea oficial, no manda sobre lo que este archivo fija: organización de desarrollo con `--target-org`, consulta antes de desplegar a una que no sea de desarrollo, producción la despliega el usuario, y los cambios de riesgo. Si la skill propone otra cosa, gana la regla y se dice. Anota en la memoria de decisiones qué versión o commit se instaló.
