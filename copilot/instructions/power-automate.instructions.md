---
applyTo: 'flujos/**, **/Workflows/**, doc/flujos/**'
name: "Power Automate: premisas y registro"
description: "Use when designing, writing or reviewing Power Automate cloud flows: premisas propias de Power Automate (ámbitos de error, nombres, variables de entorno y referencias de conexión, expresiones, bucles y límites, seguridad, entrega importable o receta de montaje a mano, pruebas manuales guiadas), registro de prácticas y fuentes de referencia. Flujos en la nube con conectores premium en un entorno aislado; el entorno no permite MCP."
---

# Power Automate en este repositorio

El proceso de trabajo está en [proceso-comun.instructions.md](proceso-comun.instructions.md). Aquí solo va lo propio de los flujos de Power Automate **en la nube**. Los flujos de escritorio (RPA) quedan fuera. Decidido por el usuario el 2026-11-19: los flujos se hacen hoy a mano en el editor, con conectores premium en un entorno aislado, y nunca se ha importado uno; sin MCP.

Un flujo no es código que se compile y se ejecute aquí: es una **definición** (un JSON con disparador, acciones, condiciones y expresiones) que vive en el entorno del usuario. Por eso el equipo la escribe, la revisa sin ejecutarla y la **prueba una persona en el entorno**, guiada por el Probador.

## Qué se entrega: dos modos

El modo lo fija el usuario tras la prueba de importación (ver abajo). Hasta entonces se entregan los dos.

| Modo | Qué es | Cuándo vale |
|---|---|---|
| **A · Importable** | El flujo dentro de una solución (`.zip`) o su JSON, listo para importar | Cuando el usuario ha confirmado que su entorno importa |
| **B · Receta de montaje** | El mismo flujo contado paso a paso (disparador, cada acción con su nombre, parámetros y expresiones, orden y ramas) para montarlo a mano en el editor | Siempre: es el respaldo y es lo que se documenta |

La definición (modo A) es la fuente; la receta (modo B) se genera a partir de ella y no puede contradecirla. Cuando el usuario importe un flujo por primera vez, anota el resultado en la memoria de decisiones: qué se importó, qué aceptó el entorno y qué pidió corregir (conexiones, entorno, versión de la solución).

## Estructura del proyecto

| Carpeta | Contiene | Quién escribe |
|---|---|---|
| `flujos/<solucion>/` | Solución descomprimida o JSON de cada flujo, y `LEEME.md` con qué contiene | Programador Power Automate |
| `flujos/<solucion>/entorno.md` | Variables de entorno, referencias de conexión y conectores que necesita, **sin valores secretos** | Programador Power Automate |
| `doc/flujos/<flujo>-receta.md` | La receta de montaje a mano | Programador Power Automate |
| `doc/pruebas/` | Guiones de prueba manual e informes | Probador funcional |

## Premisas propias de Power Automate

| Archivo (`.github/instructions/`) | Qué manda | Cuándo se lee |
|---|---|---|
| `proceso-comun.instructions.md` | Escala del cambio, alcance, aviso antes de eliminar, fases atómicas, comandos solo con autorización, prácticas declaradas, firma y cierre. | Siempre. |
| `contrato.instructions.md` | La forma del encargo y de la entrega y la economía de contexto. | Siempre. |
| `seguridad-minimos.instructions.md` | Lo que no puede faltar y cómo se cumple en un flujo (apartado «Power Automate»). | En todo flujo de una aplicación empresarial. |
| `documentacion-codigo.instructions.md` | Estándar de documentación: descripción del flujo, nombres que dicen qué hace cada acción y receta (apartado «Power Automate»). | Siempre. |
| `tareas.instructions.md` | Cómo leer y cerrar una tarea; las de flujos llevan «Pruebas: manual». | Cuando el encargo es una tarea. |
| `pruebas-funcionales.instructions.md` | Cómo se prueba lo que solo puede ejecutar una persona. | Al preparar o cerrar pruebas. |

### Ámbitos y errores

- **Todo flujo de tres o más acciones lleva un ámbito principal y un ámbito de fallo.** El de fallo se ejecuta tras `Failed` y `TimedOut` del principal, recoge el motivo con `result('<ámbito>')`, avisa a quien corresponde y, si el fallo debe verse como fallo, termina con la acción *Terminate* en estado `Failed`. Un flujo que falla en silencio es un defecto.
- **Los avisos de fallo no llevan datos sensibles**, solo el nombre del flujo, qué paso falló y un enlace a la ejecución.
- **Nada de reintentar a ciegas.** Las acciones llamadas a sistemas externos fijan su política de reintentos y sus tiempos de espera; el bucle «hasta» declara siempre `limit` (iteraciones y tiempo).

### Nombres y documentación

- **El nombre de cada acción dice qué hace**, en español y sin los nombres por defecto (`Condition_2`, `Compose_3`): `Buscar_responsable_del_cliente`, no `Get_items`. Los ámbitos empiezan por `Ambito_`.
- **El flujo lleva descripción**: qué hace, para qué sirve, quién lo usa y de qué sistemas depende.
- **Las expresiones no triviales se explican**: una acción *Compose* de nota justo encima (`Nota_…`), o la receta, dice qué calcula y para qué.
- Los identificadores de los requisitos (`RF-n`, `SEG-n`) van en la descripción del flujo y en la receta.

### Entorno y conexiones

- **Nada propio de un entorno va escrito dentro del flujo**: direcciones de sitios, listas, correos, URL y identificadores van como **variables de entorno** (en una solución) o parámetros. Al pasar de desarrollo a producción se cambia el valor, no el flujo.
- **Las conexiones van por referencias de conexión**, no por una conexión concreta de una persona. La cuenta que ejecuta el flujo es de servicio, no personal, cuando el flujo debe sobrevivir a quien lo creó.
- **Los conectores premium y los personalizados se declaran en `entorno.md`** con su motivo, porque el entorno aislado puede no tenerlos o tenerlos con otra licencia.

### Expresiones

- Las expresiones usan el **acceso seguro** (`?['campo']`) para lo que puede venir vacío, y comprueban `empty()` o `length()` antes de usar un valor.
- **Los textos que llegan de personas o sistemas externos no se concatenan en consultas** (filtros OData, FetchXML, SQL): se escapan (las comillas simples se duplican) o se filtran en un paso previo.
- Las fechas se convierten con una zona horaria explícita (`convertTimeZone`), nunca dependiendo de la del servicio.
- Una expresión larga se parte en varias acciones con nombre: se entiende, se prueba y se corrige por separado.

### Volumen y límites

- Las acciones de lectura que devuelven listas **declaran su paginación y su máximo**; sin eso solo devuelven una primera página. Una lista de SharePoint con miles de elementos se filtra en origen, no en el flujo.
- **Los bucles declaran su concurrencia.** Si cambian variables, van de uno en uno.
- **Hay un límite de llamadas por usuario y plan**, y los conectores devuelven errores de saturación: el flujo no hace más llamadas de las necesarias (filtra, agrupa, no consulta dentro del bucle lo que puede consultar antes) y el ámbito de fallo contempla el error de saturación.
- **Un flujo es idempotente** cuando se puede relanzar sin duplicar efectos: comprueba si ya hizo lo que va a hacer.
- Los disparadores por recurrencia tienen un intervalo razonable (no menos de 5 minutos salvo motivo escrito).

### Seguridad

Se aplica `seguridad-minimos.instructions.md`. Lo propio de un flujo:

- **Ningún secreto dentro del flujo**: ni claves, ni tokens, ni contraseñas, ni cabeceras con `Authorization` escritas. Se obtienen en tiempo de ejecución desde un almacén de secretos o una variable de entorno de tipo secreto, y las acciones que los manejan marcan **entradas y salidas seguras** (*secure inputs/outputs*), para que no queden en el historial de ejecuciones.
- **El disparador HTTP no es público**: declara quién puede llamarlo y no devuelve más de lo necesario. Un flujo que otros llaman es un servicio: se le aplica la autenticación, la limitación de invocaciones y la validación de entrada de cualquier servicio.
- **El historial de ejecuciones es un registro**: lo que pasa por las entradas y salidas de una acción queda ahí. Los datos personales o sensibles no pasan por acciones sin entradas y salidas seguras, ni por avisos de fallo.
- **Quién lo puede ver y editar** es un requisito: los flujos de negocio se comparten con grupos, no con personas sueltas, y el propietario no es una cuenta personal que pueda desaparecer.
- Las llamadas HTTP van por `https`, con autenticación y con lista cerrada de destinos conocidos.
- Los ataques de entrada (inyección en filtros y consultas, contenido hostil en campos de texto o adjuntos, volumen) se cubren con las defensas y los casos hostiles de `seguridad-minimos.instructions.md`.

### Versionado y cambios

- Una solución lleva **versión** (`MAYOR.MENOR.PARCHE.BUILD`) que sube con cada entrega, y el `CHANGELOG` dice qué cambió en cada flujo.
- **No se edita la solución exportada a mano si hay otra forma**: se cambia el flujo y se vuelve a generar. Cuando hay que tocar el JSON (porque no hay editor a mano que lo haga), se anota el motivo.
- Los flujos que cambian en producción se desactivan y se activan con aviso; ese paso lo hace el usuario.

## Pruebas: manuales y guiadas

Los flujos no se pueden ejecutar desde este equipo. Por eso las tareas de flujos llevan «Pruebas: manual: <casos PF-n>» (`tareas.instructions.md`):

1. El **Probador funcional** escribe el guion paso a paso a partir del «Hecho cuando»: qué dato crear, qué disparar, dónde mirar el resultado y qué debe verse. Incluye siempre los casos de error (el ámbito de fallo), los casos vacíos, los duplicados y el volumen, y los hostiles de `seguridad-minimos.instructions.md`.
2. **El usuario ejecuta el guion en su entorno de pruebas** (nunca en producción) y devuelve lo que vio, con el identificador de la ejecución en el historial.
3. El Probador valora y emite el informe. El programador no se valora a sí mismo.
4. **`tools/check_flujo.py <ruta>`** revisa la definición sin ejecutarla: JSON válido, ramas de error, referencias de ejecución, expresiones bien cerradas, credenciales escritas, nombres por defecto y direcciones de un entorno. El programador lo ejecuta antes de cerrar cada tarea y deja el informe sin errores. No sabe si el flujo hace lo pedido: eso lo dice el guion.

## Registro de prácticas declaradas

| Fecha | Práctica | Dónde |
|---|---|---|
| 2026-11-19 | Programador Power Automate para flujos en la nube con conectores premium en entorno aislado, sin MCP; se entrega la definición importable y la receta de montaje a mano, y la importación se prueba con el usuario antes de darla por buena. | Este archivo |
| 2026-11-19 | Reutiliza el proceso común, el contrato, la seguridad mínima, el estándar de documentación, las tareas, las pruebas funcionales y el Cuestionador crítico; solo añade lo propio de los flujos. | Premisas |
| 2026-11-19 | Pruebas manuales guiadas: «Pruebas: manual» en la tarea; el usuario ejecuta el guion en su entorno y el Probador lo valora. | `tareas.instructions.md` |

## Fuentes de referencia

- Documentación oficial de Power Automate en Microsoft Learn: acciones de control (ámbitos, condiciones, bucles), configurar la ejecución posterior, gestión de errores y reintentos, límites y configuración del servicio.
- Referencia del lenguaje de expresiones de definición de flujos de trabajo.
- ALM con soluciones de Power Platform: variables de entorno, referencias de conexión, exportar e importar soluciones.
- Seguridad de Power Platform: prevención de pérdida de datos (DLP), entradas y salidas seguras, almacenes de secretos.
- Las versiones y los límites cambian: antes de fijar un número (reintentos, páginas, llamadas por día) se consulta la documentación vigente y se cita.
