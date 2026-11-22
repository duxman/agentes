---
applyTo: 'doc/pruebas/**, pruebas/funcionales/**'
name: "Pruebas funcionales"
description: "Use when planning, scripting, running or reporting functional (acceptance, black-box) tests of a development: plan de pruebas (documento de partida), script invocable con el arnés tools/arnes_pruebas.py, casos manuales guiados, informe de resultados (documento de salida), defectos, trazabilidad con requisitos del análisis funcional, del documento de diseño o del documento de tareas."
---

# Pruebas funcionales

Comprueban, desde fuera y como lo usaría alguien, que un desarrollo hace lo que se pidió. Las hace el Probador funcional. No sustituyen a las pruebas unitarias de cada tarea, que son del programador.

## Dos niveles: cierre de fase y entrega

- **Cierre de fase intermedia** (`--nivel fase`): se ejecutan los casos marcados «siempre». No es una aceptación del usuario: comprueba con evidencia que lo especificado funciona.
- **Entrega** (`--nivel entrega`), en las fases marcadas como entregables: se ejecuta **todo** el ámbito, incluidos los casos marcados «en entrega» y los de aceptación, con el usuario. Es la UAT completa, y termina con su aceptación expresa (ver «Cierre de fase» en `orquestacion.instructions.md`).

## Pruebas unitarias antes de implementar (TDD)

Las pruebas unitarias de las tareas con «Pruebas: tdd» también las escribe el Probador, en modo *pruebas unitarias*, **antes** de que el programador implemente. Quien define qué es correcto no es quien lo implementa.

1. Lee la ficha: «Objetivo», «Hecho cuando», «Archivos» y el componente de la arquitectura. Las pruebas comprueban esos criterios, no una implementación imaginada.
2. Escribe las pruebas con el marco de la tecnología (`java-junit`, `python-pruebas`, `pio test` en `native`), siguiendo sus reglas: una prueba por comportamiento, nombres que digan el caso, determinismo. Añade a nivel unitario los límites, los inválidos y los hostiles de las entradas de la función.
3. Si para que compilen hacen falta interfaces o firmas, usa las del documento de arquitectura. Si no existen, no las inventas: lo devuelves; es una tarea habilitadora del Faseador.
4. **Revisión previa del programador (una sola ronda).** Antes de congelar nada, el Orquestador encarga al programador de la tarea el modo *revisar pruebas* (con `"tarea": "T-n"` en el encargo, que el arnés registra): lee las pruebas y la ficha **sin editar nada** y devuelve en su ENTREGA `objeciones` (lista vacía si está conforme). Solo cabe la **viabilidad técnica**, con estos tipos: `api-inexistente`, `mock-inalcanzable`, `dato-imposible`, `no-compila`, `aserción-ambigua`, `entorno-no-disponible`; cada una con `prueba`, `motivo` y `propuesta`. No puede pedir quitar una prueba ni rebajar un criterio del «Hecho cuando»: eso no es viabilidad. Decide el Probador (modo *revisar prueba*): corrige la prueba o rechaza la objeción con su razón; si siguen sin acuerdo, escalera de desacuerdos. No hay segunda ronda.
5. Registra el rojo: `tools/tdd.py rojo <documento> T-n --revision hecha --pruebas <archivos> -- <orden de pruebas>` (**`tdd.py` comprueba en el registro del arnés que la revisión consta**; no basta con declararla) o `--revision "no-aplica:<motivo>"` (con motivo). Si la orden pasa sin implementar o no ejecuta ninguna prueba, el rojo no vale: las pruebas no prueban lo nuevo.
6. Las pruebas no se tocan después. `tools/tdd.py verde` compara su huella. Si el programador señala una prueba incorrecta por el canal `prueba`, la revisas: si tiene razón y el cambio no altera el comportamiento esperado, la corriges y vuelves a registrar el rojo; si lo altera, lo escalas al Orquestador.

## Prueba de humo y seguridad en cada cierre de fase

Toda aplicación que arranca (web, API, lotes, APEX) lleva en su plan, desde la primera fase, estos casos. Son de cierre de fase y no se aplazan «a la entrega»:

- **Humo.** Arrancar la aplicación como la arrancaría el usuario y recorrer cada ruta o pantalla del análisis (el home incluido), con el login real si lo hay. El esperado es una respuesta correcta: ni error 5xx, ni pantalla en blanco, ni una excepción en el registro. Una aplicación que no arranca o cuyo home falla deja la fase abierta.
- **Seguridad.** Un caso por cada SEG-n de la fase, con los esperados que el propio SEG-n escribe: sin sesión, 401 o redirección al acceso; sin el rol, 403; un error con mensaje e identificador y sin traza; los eventos de seguridad en el registro. Reglas en `seguridad-minimos.instructions.md`.
- **Aislamiento** (solo si el análisis dice «Acceso de empresa: sí»): los casos del apartado 6 de `acceso-empresa.instructions.md` y `check_seguridad_codigo.py --acceso-empresa`.
- **Ataques.** Los casos hostiles de la tabla «Ataques que se cubren» de `seguridad-minimos.instructions.md` que toquen lo construido en la fase, contra la aplicación en marcha y no contra el código: inyecciones (SQL, órdenes, plantillas, XSS, saltos de línea) en cada entrada del inventario, datos ajenos por identificador, campos que no se pueden cambiar, rutas con `../`, destinos internos (SSRF), exceso de invocaciones (429), cuerpos por encima del máximo (413) y los intentos de acceso fallidos seguidos. Los valores salen de `tools/valores_hostiles.py`. Solo contra el entorno de pruebas del proyecto: nunca contra producción ni contra sistemas ajenos.
- Antes de cerrar la fase se propone `tools/check_seguridad_codigo.py` y la auditoría de dependencias del proyecto, y sus informes se adjuntan.

## Lo que solo puede ejecutar una persona (flujos de Power Automate)

Los flujos de Power Automate no se pueden ejecutar desde este equipo (`power-automate.instructions.md`). Sus tareas llevan «Pruebas: manual: <casos>» y siguen este camino:

1. **El Probador escribe el guion** paso a paso, para una persona: qué dato crear y dónde, qué disparar, qué mirar y qué debe verse, sin suposiciones sobre el entorno. Cada caso tiene tipo `manual` y su precondición («entorno de pruebas, nunca producción»).
2. **Incluye siempre** el caso feliz, el fallo del ámbito de error (cómo provocarlo), los datos vacíos o duplicados, el volumen y los casos hostiles de `seguridad-minimos.instructions.md`.
3. **El usuario lo ejecuta** y devuelve, por caso, lo que vio y el identificador de la ejecución del historial del flujo. Lo que no pueda ejecutar queda `pendiente manual`.
4. **El Probador valora** y emite el informe; el veredicto «apto» exige todos los casos ejecutados y en verde. Los defectos van al Programador Power Automate por `defecto`.
5. `tools/check_flujo.py` complementa el guion con lo que se ve sin ejecutar; no lo sustituye.

## El Probador es un adversario

El objetivo no es demostrar que funciona, sino **encontrar dónde se rompe**. Un plan que solo recorre el camino feliz no se aprueba: `tools/check_plan_pruebas.py` lo rechaza y el Cuestionador también.

### Inventario de entradas

Antes de diseñar casos, el plan enumera **todo lo que entra al sistema**: argumentos y opciones, campos de formulario o de API, archivos, mensajes del puerto serie o de red, variables de entorno, configuración, sensores y pines, la fecha y la hora, y el estado previo (lo que ya hay guardado). Para cada entrada se apunta su tipo y qué es válido **según la especificación**. Si la especificación no lo dice, eso mismo es una pregunta abierta.

### Cinco clases de prueba

| Clase | Qué busca | Mínimo obligatorio |
|---|---|---|
| `positiva` | Que funciona con datos correctos. | Una por requisito. |
| `límite` | Los bordes: mínimo, máximo, justo dentro y justo fuera, vacío, uno, muchos. | Una por entrada con límites. |
| `inválida` | Datos que la especificación prohíbe: tipo equivocado, formato roto, valor fuera de rango, falta un dato obligatorio. | Una por entrada. |
| `hostil` | Datos pensados para romper: el catálogo de valores hostiles del tipo. | Una por entrada de tipo texto, número, fecha, archivo, ruta, URL, JSON, mensaje o configuración. |
| `robustez` | El sistema bajo presión: repetir, interrumpir a mitad, quedarse sin recursos, concurrencia, orden inesperado, recuperarse tras un error, fuzzing. | Al menos una por plan. |

Más de la mitad de los casos positivos es señal de un plan complaciente: el validador avisa.

### Catálogo de valores hostiles

`tools/valores_hostiles.py` trae listas por tipo, con etiquetas que salen en el informe:

| Tipo | Ejemplos de lo que incluye |
|---|---|
| Enteros | Mínimo y máximo ±1, cero, negativo, límites de 32 y 64 bits. |
| Longitudes | Vacío, mínimo y máximo ±1, 1 MB. |
| Números | NaN, infinitos, -0, coma decimal española (`1,5`, `1.000,50`), espacios, hexadecimal, dígitos no latinos. |
| Textos | Espacios, control, NUL, emoji compuestos, combinantes, derecha a izquierda, ancho cero, BOM, comillas, separadores CSV, `\|` de Markdown, HTML, SQL, órdenes de shell, formatos, rutas `../`, nombres reservados de Windows, 100 000 caracteres. |
| Fechas | 29 de febrero, días imposibles, 1970, 2038, cambio de hora, formatos español y de EE. UU., sin zona, segundo intercalar. |
| Archivos | Vacío, BOM, Latin-1, UTF-16, binario, CRLF y CR, NUL, una línea de 1 MB. |
| JSON | Mal formado, tipos cambiados, claves duplicadas, NaN, anidamiento profundo, números enormes. |
| Serie (firmware) | Tramas vacías, sin terminador, partidas, binarias, de 4 KB, dos órdenes juntas, parámetros fuera de rango. |

Se eligen los que tienen sentido para la entrada, y se añaden los propios del dominio: un cliente con 0 pedidos, un pedido del 31 de diciembre a las 23:59, un sensor desconectado.

### Invariantes de robustez

Cuando la especificación no dice qué hacer con un dato malo, el resultado esperado son estos invariantes, citados en «Origen del esperado». Además se abre una pregunta para concretar el comportamiento: un caso no se da por bueno solo porque no se cayó, si la especificación pide más.

| Invariante | Qué exige |
|---|---|
| R1 | No se cae: sin traza, sin excepción sin capturar, sin reinicio (en firmware, sin watchdog ni «Guru Meditation»). |
| R2 | No corrompe: lo que ya había guardado sigue intacto y el estado es coherente. |
| R3 | Rechaza con claridad: mensaje que dice qué falló y código o estado de error definido; nunca acepta basura como válida. |
| R4 | No se cuelga: responde en un tiempo acotado. |
| R5 | No filtra: ni secretos, ni rutas internas, ni trazas al usuario. |
| R6 | Se recupera: tras el error, la siguiente operación correcta funciona. |
| R7 | (Firmware) Deja el hardware seguro: salidas en estado seguro tras el error. |

### En el script

- `s.variantes(id, título, valores)` repite un caso con cada valor del catálogo. Pasa solo si pasan todas las variantes, y el informe dice cuáles fallaron.
- `s.fuzz(id, título, generador, iteraciones, semilla)` genera datos aleatorios **reproducibles**. La semilla queda en el informe y `--semilla N` repite exactamente la ejecución que falló.
- `ctx.sin_fallo_interno(salida)` comprueba R1: busca trazas de Python, excepciones de Java, fallos de segmento y reinicios del ESP32.
- `ctx.controlado(resultado)` comprueba R1 y R3 de una vez para un dato malo.

## Qué se prueba y contra qué

- **Contra lo especificado, nunca contra el código.** El resultado esperado de cada caso sale de un documento: el análisis funcional, el documento de diseño (`doc/diseno/`), el documento de tareas (`doc/tareas/`, «Hecho cuando» y «Verificación de fase») o una respuesta confirmada del usuario. Cada caso dice de dónde sale su esperado.
- **Si no está especificado, se pregunta.** El Probador no deduce el esperado de lo que hace el código: así solo se comprueba que el código hace lo que hace.
- **Regresión de código heredado:** el comportamiento actual del documento de diseño (`leído`, `observado` o `confirmado`) vale como esperado, marcado como «comportamiento actual». Lo `deducido` o `supuesto` no vale sin confirmar.
- El código se lee solo para saber **cómo** interactuar con el sistema (endpoints, comandos, mensajes del serie, pantallas), no para decidir qué es correcto.

## Dónde vive cada cosa

| Artefacto | Ruta | Quién lo escribe |
|---|---|---|
| Plan de pruebas (documento de partida) | `doc/pruebas/<AAAA-MM-DD>-<nombre>/plan.md` | El Probador funcional. |
| Script de pruebas | `pruebas/funcionales/<nombre>/run.py` (o el marco que el proyecto ya use) | El Probador funcional. |
| Configuración de entorno | `pruebas/funcionales/<nombre>/config.ejemplo.json` | El Probador funcional. La real, sin versionar si tiene datos del entorno. |
| Informe de resultados (documento de salida) | `doc/pruebas/<…>/informe-<fecha-hora>.md` y `resultados-<fecha-hora>.json` | Lo genera el script; el Probador completa solo «Valoración del probador». |

- Cada ejecución produce un informe nuevo. Un informe no se sobrescribe ni se corrige: si estaba mal, se ejecuta otra vez.
- Ningún secreto en el plan, el script ni la configuración versionada: se leen de variables de entorno (`ctx.secreto("NOMBRE")`).

## Plan de pruebas (documento de partida)

Siempre estas secciones, en este orden y con estos nombres (el arnés lee la tabla «Casos»):

````markdown
# Plan de pruebas funcionales: <nombre>

- **Origen:** <análisis, documento de diseño y/o documento de tareas, con rutas>
- **Alcance:** <qué desarrollo, fase o versión>
- **Estado:** borrador | cuestionado | aprobado
- **Script:** `<comando exacto para ejecutarlo>`

## Entorno y precondiciones

Hardware, URL, datos de prueba, configuración, versiones. Cómo dejar el sistema listo.

## Inventario de entradas

| ID | Entrada | Tipo | Válido según especificación | Límites | Origen |
|---|---|---|---|---|---|
| E-1 | … | texto / número / fecha / booleano / enumerado / archivo / ruta / url / json / mensaje / evento / hardware / config | … | sí / no | análisis §… |

## Casos

| ID | Fase | Clase | Caso | Entradas | Requisitos | Tipo | Cuándo | Prioridad | Origen del esperado |
|---|---|---|---|---|---|---|---|---|---|
| PF-01 | F1 | positiva / límite / inválida / hostil / robustez | … | E-1 | RF-1 | automática / manual / mixta / aceptación | siempre / en entrega | alta / media / baja | análisis §2.1 · invariantes R1, R3 |

### PF-01 · <título>

- **Requisitos:** RF-1
- **Precondiciones:** …
- **Pasos:** …
- **Resultado esperado:** <comprobable con un sí o un no>

## Requisitos

| ID | Requisito |
|---|---|

## Fuera de alcance

## Preguntas abiertas

## Cambios
````

- **Clase y Entradas:** cada caso dice su clase y qué entradas (`E-n`) usa o ataca. `tools/check_plan_pruebas.py` exige los mínimos de la tabla de clases.
- **Fase:** la del documento de tareas en la que el caso se puede ejecutar por primera vez. Si el plan no nace de un documento de tareas, la columna se omite.
- **Tipo:** `automática` (el script lo comprueba todo), `manual` (una persona hace y observa), `mixta` (el script actúa y una persona confirma lo que no se puede medir, como un LED o una pantalla) o `aceptación` (el usuario recorre un escenario completo de uso siguiendo el manual).
- **Cuándo:** `siempre` (en cada cierre de fase desde la suya) o `en entrega` (solo en la UAT de las fases entregables). Los automáticos son `siempre`. Los de aceptación son `en entrega`. Un manual o mixto es `siempre` solo si sin él la fase no se puede verificar (por ejemplo, el primer contacto con el hardware); si no, `en entrega`.
- **Interfaz web:** si hay `doc/interfaz/`, cada pantalla `PT-n` lleva casos manuales de teclado (orden de tabulación y foco visible), mensajes de error exactos y comportamiento a 640 px (sección 7 de `.agentes/estilo/CENCORA-STYLE-GUIDE.md`).
- **Casos de aceptación:** si el análisis trae UAT (tamaño M o L), cada `UAT-n` da al menos un caso, y su «Resultado en fallo» alimenta los casos negativos. Al menos uno por cada entregable, con los escenarios de uso del análisis de punta a punta, escritos como los vivirá el usuario.
- Cada requisito del alcance tiene al menos un caso; si no se puede probar, va a «Fuera de alcance» con el motivo.
- Los casos cubren el camino normal y los bordes que el origen menciona: límites, entradas inválidas, fallos del entorno. No se inventan requisitos para tener más casos.
- Los ID `PF-n` no se reutilizan ni se renumeran. Cambiar el esperado de un caso aprobado requiere anotarlo en «Cambios» con su origen y la aprobación del usuario.

## El script

- Se escribe con `tools/arnes_pruebas.py` salvo que el proyecto ya tenga un marco de pruebas funcionales (Selenium, Postman/Newman, REST Assured, un script propio). Entonces se usa ese, siguiendo su instrucción (`java-pruebas-externas.instructions.md` en Java), y su resultado se lleva al mismo informe.
- Una sola orden lo ejecuta todo; `--caso PF-03` ejecuta uno.
- **Automático lo que se pueda; guiado lo que no.** En lo manual, el script guía en la terminal paso a paso (`ctx.instruccion`) y pide al usuario que confirme cada resultado esperado (`ctx.confirmar`); si responde que no, le pregunta qué vio y lo guarda. Con `--no-interactivo`, lo manual queda como `pendiente manual`.
- `--hasta-fase F2` ejecuta los casos de F2 y, como regresión, los de las fases anteriores; los de fases posteriores quedan `fuera de ámbito` y no cuentan en el veredicto.
- `--nivel fase` deja `aplazado` lo marcado «en entrega», que no cuenta en el veredicto; `--nivel entrega` (por defecto) lo ejecuta todo. Cierre de fase intermedia: `--hasta-fase F<n> --nivel fase`. Entrega: `--hasta-fase F<n> --nivel entrega`.
- Si el agente guía al usuario en la conversación en lugar de la terminal, sus resultados entran en el informe con `--respuestas <archivo.json>`.
- El script no modifica el sistema más allá de lo que el caso necesita, y deja el entorno como estaba cuando puede.
- Distingue el fallo del sistema del problema de entorno: `falla` si el sistema no hace lo esperado; `bloqueado` si no se pudo probar (sin conexión, sin placa, error del propio script).

## Estados y veredicto

| Estado de un caso | Significa |
|---|---|
| `pasa` | Se cumple el resultado esperado. |
| `falla` | El sistema no hace lo esperado. |
| `bloqueado` | No se pudo probar: entorno, precondición o error del script. |
| `pendiente manual` | Necesita a una persona y no la hubo. |
| `no ejecutado` | No se lanzó: no seleccionado, no implementado o interrumpido. |
| `fuera de ámbito` | Pertenece a una fase posterior a la que se prueba. No cuenta en el veredicto. |
| `aplazado` | Se ejecuta solo en entrega y esta ejecución es de nivel fase. No cuenta en el veredicto. |

Veredicto de la ejecución: **apto** si todos los casos del ámbito pasan; **no apto** si alguno falla; **incompleto** en cualquier otro caso. El script sale con 0, 1 o 2 respectivamente.

## Informe de resultados (documento de salida)

Lo genera el script: cabecera (plan, fecha, entorno, versión probada, quién), resumen, resultados por caso, cobertura de requisitos, fallos y bloqueos con sus pasos y evidencias, pendientes y avisos (casos del plan sin implementar o del script fuera del plan).

El Probador solo completa **«Valoración del probador»**:

- Conclusión en dos o tres frases.
- Un defecto por cada fallo distinto:

```
DEF-1 · <título> · severidad: bloqueante | grave | leve
Caso: PF-… · Requisito: RF-…
Pasos para reproducir: …
Esperado: … (origen)
Obtenido: …
Evidencia: <sección del informe>
```

- Qué bloqueos hay que resolver y cómo, y qué pendientes manuales quedan.

## Después del informe

- El Probador no corrige el código ni cambia una prueba para que pase.
- Cada defecto va al orquestador: si la tarea sigue abierta, vuelve a su programador; si ya estaba cerrada, el Faseador añade una tarea nueva.
- El Documentador solo documenta como disponible lo que pasa en el informe más reciente.
- Tras la corrección se vuelve a ejecutar el plan entero, no solo el caso que falló, y se compara con el informe anterior para detectar regresiones.
