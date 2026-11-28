---
applyTo: 'doc/poc/**'
name: "Modo PoC: pruebas de concepto sin ceremonia"
description: "Use when working in modo PoC (prueba de concepto, PoC, maqueta, desarrollo pequeño de un solo agente): ficha de PoC de una página, límites, qué se mantiene y qué se quita del equipo completo, ayudantes a demanda (Probador y Cuestionador), comprobaciones de cierre, HTML con JSON embebido, APEX con APEXlang y cuándo promover al equipo completo."
---

# Modo PoC

Para **pruebas de concepto (PoC)** y desarrollos pequeños que se pueden tirar. Un solo agente, el agente **PoC**, hace todo de principio a fin y habla directamente con el usuario. No hay Orquestador, ni fases, ni documento de tareas, ni análisis, ni arquitectura, ni comité, ni cierre de fase. Decidido por el usuario el 2026-11-21: un agente, sin comité, y el Cuestionador (o el Probador) **solo cuando él lo invoca**.

**Tecnologías del modo PoC: las mismas que el equipo completo** (Java, Python, Power Automate, HTML + JSON y frontend, Oracle con APEX 26.1 y APEXlang, PL/SQL, ORDS y migraciones, y Arduino/ESP32), con sus instrucciones **básicas**. Decidido por el usuario el 2026-11-22: una PoC puede hacer lo mismo que el equipo completo, sin su protocolo. Lo que cambia es la ceremonia, no las herramientas.

Lo que una PoC no puede hacer es colarse en producción sin pasar por el equipo completo. Por eso tiene una ficha, límites y caducidad.

## Qué se mantiene y qué se quita

| Se mantiene (no se negocia) | Se quita |
|---|---|
| El guardián (`tools/guardia.py`): zonas protegidas, secretos, órdenes peligrosas y MCP bloqueado | El Orquestador y la clasificación del cambio |
| Los mínimos de seguridad como **prohibiciones** (ver abajo) | El análisis funcional, la arquitectura y el comité |
| La documentación en el código (`documentacion-codigo.instructions.md`) y la cabecera mínima con la marca PoC | El faseador, el documento de tareas y el TDD con otro rol |
| Los comprobadores automáticos que apliquen (ver «Antes de decir que está hecho») | El cierre de fase, `/clear` entre fases y los tres documentos del Documentador |
| Las órdenes con la autorización que fije la política del proyecto | Los contratos largos: solo hay contrato mínimo cuando se llama a un ayudante |
| Firma en cada respuesta: `**[PoC]**` | El Cuestionador obligatorio: solo entra si el usuario lo pide |

## La ficha de PoC

Una página en `doc/poc/<nombre>.md`. Es lo primero que se escribe y lo último que se cierra. La valida `tools/check_poc.py`. Plantilla:

```markdown
# PoC · <nombre corto>

- Pregunta: <qué queremos saber, en una frase. Ej.: ¿se puede pintar el Excel de pedidos en SharePoint sin servidor?>
- Éxito: <criterio que se puede comprobar. Ej.: la tabla carga 500 filas en menos de 2 s y filtra por cliente>
- Caduca: <AAAA-MM-DD; por defecto, dentro de 30 días>
- Datos: ficticios            # ficticios | anonimizados | de prueba. «reales» no se admite
- Seguridad: L1               # L1 por defecto; se pregunta siempre al empezar
- Tecnología: <Java | Python | Power Automate | HTML+JSON | Frontend | APEX | Oracle | ORDS | Arduino; puede haber varias, separadas por comas>
- Ayudantes: ninguno          # ninguno | probador | cuestionador | probador y cuestionador
- Estado: abierta             # abierta | cerrada

## Archivos

- <ruta relativa al repositorio>

## Resultado

<Al cerrar: si se cumplió el criterio de éxito, qué se aprendió y la decisión.>
- Decisión: <tirar | repetir | promover>
```

`check_poc.py` da **error** (no se sigue) si falta un campo, la fecha no es válida, la tecnología no es una de las cinco del modo PoC, los datos no son ficticios, anonimizados o de prueba, un bloque JSON embebido en un HTML no se puede leer, o la ficha está cerrada sin decisión. Da **aviso** (se sigue, pero se le dice al usuario) si la PoC ha caducado, pasa de **15 archivos** o de **1500 líneas**, un archivo de la lista no existe o no lleva la marca PoC, o algo de los archivos parece un dato real (correos de dominios no ficticios, DNI o NIE, IBAN).

## Cómo trabaja el agente PoC

1. **Arranque.** Mira `doc/poc/`. Si no hay ficha para lo que pide el usuario, le hace **una sola tanda de hasta tres preguntas**, cada una con su respuesta por defecto (qué quiere demostrar, cómo sabremos que funciona, y si vale L1 con datos ficticios). Con lo que conteste, o con los valores por defecto si dice «sigue», escribe la ficha y pasa `check_poc.py`.
2. **Construye en pasos pequeños**, sin plan que aprobar. Cada paso deja algo que se puede ver o ejecutar. Solo se para a preguntar ante lo irreversible o caro: **borrar**, `git commit`, desplegar, subir firmware, instalar dependencias nuevas o meter una librería por CDN.
3. **Pruebas.** Las justas para el criterio de éxito: una prueba automática pequeña si la tecnología lo permite, o una comprobación manual escrita en la ficha («abre index.html, filtra por "Cliente Uno", deben salir 3 filas»). El propio agente puede escribirlas: en modo PoC no hay TDD con otro rol.
4. **Ayudantes, solo si el usuario los pide** (o si la ficha los lista):
   - `probador-funcional`, modo *poc*: busca cómo romper la PoC con datos hostiles y límites, y deja unas pocas pruebas adversarias.
   - `cuestionador-tecnico`, modo *cuestionar*: una ronda, como mucho cinco objeciones, cada una con su solución.
   El encargo es el contrato mínimo, en un bloque ```json con solo `objetivo` y `modo` (y `entradas` si hace falta). El arnés lo exige para registrar la conversación. La respuesta del ayudante se resume al usuario en dos líneas.
5. **Si la PoC crece**, para y avisa: cuando `check_poc.py` dé un aviso de límites, cuando aparezcan datos reales o un segundo usuario, o cuando el usuario diga que «se queda». Toca **promover**.
6. **Cierre.** Rellena «Resultado» y la decisión, pone `Estado: cerrada`, pasa las comprobaciones y entrega en cinco líneas como mucho: qué se demostró, qué no, dónde está, qué comprobaciones pasaron y qué decisión se propone.

## Antes de decir que está hecho

Solo las que aplican a lo que hay en la PoC (con `py -3` en Windows):

| Si la PoC tiene… | Orden |
|---|---|
| Siempre | `py -3 tools/check_poc.py doc/poc/<nombre>.md` |
| Siempre que haya código | `py -3 tools/check_cabecera.py <archivos> --estampar` y `py -3 tools/check_documentacion_codigo.py <carpeta>` |
| Java, Python o el SQL y PL/SQL de una PoC de APEX | `py -3 tools/check_seguridad_codigo.py <carpeta>` |
| APEX (archivos `.apx`) | `py -3 tools/apex_validar.py apex/<alias>` tras cada cambio |
| HTML, JS o TS | `py -3 tools/check_frontend.py <carpeta>` |
| Flujos de Power Automate | `py -3 tools/check_flujo.py <carpeta o zip>` |

Un **error** se corrige antes de entregar. Un aviso se cuenta al usuario.

## Reglas de cada tecnología: solo la parte básica

| Tecnología | Qué se lee (`.github/instructions/`) | Qué no se lee en una PoC |
|---|---|---|
| Java | `java-basico.instructions.md` | Spring, patrones, logging, pruebas externas, versión (salvo que la PoC trate de eso) |
| Python | `python-basico.instructions.md` | Tipado estricto, patrones, logging, proyecto, versión (salvo que la PoC trate de eso) |
| Power Automate | `power-automate.instructions.md`: ámbito de error, nombres, entorno y conexiones, y receta de montaje | La solución importable (se entrega la receta; el JSON solo si el usuario ya importa) |
| HTML + JSON | «HTML con JSON embebido» (abajo) y, si hace falta, `frontend-seguridad.instructions.md` | `frontend.instructions.md` completo y el estilo corporativo, salvo que la PoC sea de interfaz |
| Frontend | `frontend.instructions.md` y `frontend-seguridad.instructions.md` | El estilo corporativo, salvo que la PoC sea de interfaz |
| APEX | «APEX en una PoC» (abajo) y, para cada componente, el inventario de APEXlang 26.1 de las skills de Oracle (`.claude/skills/apex/`) | `oracle-pruebas` (utPLSQL), las funciones de IA de la 26.1, el estilo de empresa salvo que la PoC sea de interfaz y la auditoría APEX-SERT |
| Oracle (PL/SQL, migraciones) | `oracle.instructions.md` y `oracle-plsql.instructions.md`; «Oracle y ORDS en una PoC» (abajo) | `oracle-pruebas` (utPLSQL) y `oracle-proyecto`, salvo que la PoC trate de eso |
| ORDS | `oracle-ords.instructions.md` y «Oracle y ORDS en una PoC» (abajo) | — |
| Base de datos (tablas nuevas, NoSQL o series temporales) | De `datos-modelado.instructions.md`: §5 (toda tabla con clave primaria y sus claves foráneas declaradas), §7 (nombres) y §8 (tipos: importes sin coma flotante, instantes en UTC); `datos-nosql` o `datos-series-temporales` solo si la PoC trata de eso | El documento `doc/datos/`, el validador del modelo y el Experto en bases de datos, salvo que la PoC sea de modelado |
| Arduino / ESP32 | `arduino.instructions.md`: memoria, tiempos sin `delay` bloqueante, pines y alimentación | La batería de pruebas en placa del equipo completo; basta la comprobación de la ficha |

## Mínimos de seguridad como prohibiciones

En una PoC no se hace la tanda de seguridad del análisis. Se pregunta el nivel (L1 por defecto) y se cumplen estas prohibiciones. El detalle de cada tecnología está en `seguridad-minimos.instructions.md`, que solo se lee si hace falta:

- Nada de **datos reales**: ni personas, ni clientes, ni importes de la empresa. Ficticios, anonimizados o de prueba.
- Nada de **secretos escritos**: ni contraseñas, ni tokens, ni cadenas de conexión con credenciales. Van en variables de entorno o en un archivo fuera del repositorio.
- Nada de **SQL ni órdenes montadas concatenando texto**: consultas con parámetros y procesos con lista de argumentos.
- Nada de **pintar datos con `innerHTML`**, `eval` ni manejadores en línea: `textContent` y `createElement`.
- Nada de **recursos externos** (CDN, fuentes, analítica) sin decisión escrita en la ficha; si se aprueba, con `integrity` (SRI).
- Nada de **exponer la PoC** fuera del equipo del usuario: ni servidor abierto a la red, ni carpeta compartida, ni disparador HTTP anónimo.
- Nada de **secretos ni datos personales en los registros**.
- Si el usuario pide el **acceso de empresa** (la ficha dice `- Acceso de empresa: sí`), nada de **mezclar clientes**: datos ficticios de un solo cliente, o el filtro por ámbito en el servidor de `acceso-empresa.instructions.md`; nunca se filtra en el navegador.

## HTML con JSON embebido

Patrón para maquetas y visores sin servidor (por ejemplo, una página en SharePoint que pinta datos sacados de un Excel). Lo comprueban `check_frontend.py` y `check_poc.py`:

- Los datos van en `<script type="application/json" id="datos">…</script>`: el navegador no los ejecuta y la CSP no los bloquea.
- La lógica va en un `.js` aparte (`<script src="visor.js">`). Un `<script>` con código en línea es un error de `check_frontend.py` (CSP). Si el sitio solo admite un archivo, se marca la línea con `frontend-ok CSP: PoC de un solo archivo` y queda como aviso.
- Al generar el JSON, se escapa `</` como `<\/` (y, mejor, `<` como `<`). Si no, un texto con `</script>` cierra el bloque antes de tiempo. `check_poc.py` lo detecta porque el bloque deja de ser JSON válido.
- Se lee con `JSON.parse(document.getElementById("datos").textContent)` y se pinta con `textContent`, nunca con `innerHTML`.
- Si el JSON sale de un Excel, el script que lo convierte también es parte de la PoC: va en la lista de archivos y lleva su cabecera.

Ejemplo completo en `ejemplos/poc-visor/` del paquete.

## APEX en una PoC

Lo básico de `oracle-apex.instructions.md`, sin la ceremonia del equipo completo. Requiere **APEX 26.1 o posterior** (APEXlang) y las skills de Oracle instaladas con `--oracle`.

- **Dónde.** La aplicación va en `apex/<alias>/` como APEXlang, con un alias que diga que es una PoC (por ejemplo, `poc-pedidos`). Las tablas y los datos ficticios, en scripts de `db/poc/` que se pueden volver a lanzar. Todo en la lista de «Archivos» de la ficha.
- **Versión: la de la instancia donde se va a importar.** Se pregunta en la primera tanda (apex.oracle.com ya está en 26.2). Se escribe con el inventario y la aplicación de ejemplo de **esa** versión (`apexlang-26-1-…` o `apexlang-26-2-…`): un APEXlang 26.1 no se importa en 26.2. La versión se anota en las decisiones de la ficha.
- **Antes de escribir un `.apx`,** el componente y sus atributos se miran en el inventario de esa versión. Lo que no está en el inventario no se escribe. `.apex/apexlang.json` (`mmdVersion`), `supporting-objects/` y `deployments/default.json` se toman tal cual de la aplicación de ejemplo de esa versión, leyéndolos con Read y escribiéndolos con Write; después no se tocan, ni tampoco los identificadores que genera la exportación.
- **Saltos de línea LF.** SQLcl rechaza los `.apx` con CRLF, y los ejemplos de las skills pueden venir así en Windows. Lo que se escribe va en LF; si `apex_validar.py` dice que hay CRLF, se relanza con `--lf`.
- **Validar tras cada cambio:** `py -3 tools/apex_validar.py apex/<alias>`, tal cual: sin `cd` delante ni `SQLCL_BIN=…` (así no pregunta). No conecta a la base de datos y está autorizado. Solo vale «Validation successful». Si dice que no encuentra SQLcl, no se busca por el disco: se pide al usuario que defina `SQLCL_BIN` en su entorno (o ponga la carpeta `bin` de SQLcl en el PATH) y reinicie la sesión.
- **Partir de un ejemplo de las skills:** se leen con Read los archivos del ejemplo (`.claude/skills/apex/...`) y se escriben con Write en `apex/<alias>/`; no se copia la carpeta con `cp`.
- **Para importar desde App Builder:** `py -3 tools/apex_empaquetar.py apex/<alias> --sql db/poc/<tablas>.sql db/poc/<datos>.sql` deja en `dist/` el zip de la aplicación (en la raíz y en LF) y el de los scripts. Está autorizado; no se monta el zip a mano con `py -c`. Falla si faltan `supporting-objects/` o `deployments/default.json`, sin los que el importador da «Error processing computation».
- **Importar es desplegar:** `apex import` siempre pregunta, y solo contra un espacio de trabajo de **desarrollo** o personal, nunca uno compartido con negocio. Si la instancia no está en 26.1, se dice al usuario y se para: sin APEXlang no hay PoC de APEX en modo PoC.
- **Lógica:** en una PoC vale un proceso o una validación corta en la página. Si pasa de unas pocas líneas o se repite, va a un paquete de `db/poc/`. Al promover, toda la regla de negocio pasa a paquetes.
- **Seguridad, sin rebajas:** variables de enlace (`:P1_ITEM`), nunca la sustitución `&P1_ITEM.` dentro de SQL o PL/SQL; salida escapada; protección del estado de sesión activada; ninguna página pública (autenticación de la instancia como mínimo); sin credenciales ni URL de entorno en los `.apx`; errores al usuario sin `SQLERRM`.
- **Estilo:** el de Universal Theme por defecto. El de la empresa (`cencora-apex.css`) solo si la PoC trata de la interfaz.

## Oracle y ORDS en una PoC

- **Dónde.** Paquetes, tablas y datos ficticios en scripts de `db/poc/` que se pueden volver a lanzar; los módulos REST en `ords/poc/`. Todo en «Archivos» de la ficha.
- **Contra qué base.** Solo un esquema de **desarrollo** o personal. Ejecutar scripts contra la base o publicar un módulo de ORDS **pregunta siempre**, igual que importar APEX.
- **ORDS, sin rebajas:** ningún módulo sin autenticación (privilegio de ORDS o la del entorno), variables de enlace en los manejadores, sin credenciales en los scripts y errores al cliente sin `SQLERRM`.
- **Al promover,** el código de `db/poc/` y `ords/poc/` se revisa como heredado: no pasa tal cual.

## Arduino / ESP32 en una PoC

- Un boceto o un proyecto de PlatformIO bajo `firmware/poc/<nombre>/`, con la marca PoC en la cabecera.
- **Compilar** está dentro del perfil de órdenes; **subir el firmware a la placa pregunta siempre**.
- Sin credenciales Wi-Fi ni claves en el código: van en un archivo fuera del repositorio o en la configuración de la placa.

## Marca PoC en los archivos

La cabecera mínima de cada archivo de código (versión, fecha y hora, función) lleva además una línea `PoC: <nombre>`, para que nadie lo confunda con código de producción. Los JSON no admiten comentarios y quedan exentos, igual que los `.apx`, que se generan y validan con APEX: en APEX, la marca es el alias de la aplicación.

## Promoción al equipo completo

Una PoC pasa al equipo completo cuando se queda, rompe un límite, va a usar datos reales o la va a usar alguien más. Entonces:

1. Se cierra la ficha con `Decisión: promover`.
2. El usuario escribe `/orquestador`: los dos modos están instalados a la vez, no hay que reinstalar nada.
3. El Orquestador arranca por el **análisis funcional** con la ficha y el código de la PoC como entrada. El código de la PoC no se da por bueno: se revisa como código heredado.
