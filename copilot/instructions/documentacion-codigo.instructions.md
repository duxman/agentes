---
applyTo: '**/*.java, **/*.py, **/*.sql, **/*.pks, **/*.pkb, apex/**'
name: "Documentación en el código"
description: "Use when writing or reviewing Java, Python or Oracle code: estándar de documentación obligatorio en el código (cabecera de archivo, Javadoc, docstrings, comentarios PL/SQL) y comentarios dentro del código que explican qué hace y para qué sirve, en lenguaje humano. Lo cumple el programador y lo lee el Documentador para escribir el documento de diseño."
---

# Documentación en el código

Decidido por el usuario el 2026-11-18. Complementa la cabecera de archivo que ya exige cada tecnología (versión, fecha y función) y **sustituye** la regla anterior de «comentario breve solo para el porqué»: ahora el código se documenta entero, y de dos formas distintas. Fuera de alcance: firmware, que sigue `arduino.instructions.md`.

La documentación del código no es adorno. De ella sale después el documento de diseño que escribe el Documentador, y quien mantenga esto dentro de un año la va a leer antes que cualquier otro documento.

## Qué tiene que decir

Toda pieza documentada responde, con palabras de una persona y no de un compilador, a tres preguntas:

1. **Qué hace.** Con un verbo y sin repetir el nombre: «calcula el importe pendiente de un pedido», no «método que calcula pendiente».
2. **Para qué sirve.** El problema de negocio o técnico que resuelve y quién la necesita: «para que el comercial vea cuánto debe aún el cliente antes de ofrecerle crédito».
3. **Cómo se usa bien.** Qué recibe (con unidades y rangos válidos), qué devuelve, qué errores lanza y cuándo, qué efectos tiene fuera de sí misma (escribe en la base de datos, llama a otro sistema, cambia un estado) y qué supone que ya es verdad.

Cuando exista, se cita el requisito o la regla de la que sale (`RF-3`, `RN-2`, `SEG-4`): así se enlaza el código con el análisis.

## Los cuatro niveles

| Nivel | Qué lleva | Dónde |
|---|---|---|
| **Archivo** | La cabecera mínima de la tecnología (versión, fecha y hora, función) con la función escrita como arriba: qué hace el archivo y para qué sirve en el sistema, en una o tres frases. | Comentario de cabecera, docstring de módulo, cabecera del paquete |
| **Tipo o unidad** | Qué representa o hace, para qué existe, con quién colabora y qué no hace. | Javadoc de clase, interfaz o `record`; docstring de clase o módulo; cabecera del paquete PL/SQL |
| **Miembro** | Qué hace, para qué sirve, parámetros, retorno, errores y efectos. | Javadoc de método y campo no obvio; docstring de función y método; comentario PLDoc de procedimiento y función |
| **Dentro del código** | Qué hace y para qué cada bloque que no se entiende de un vistazo. | Comentario justo encima del bloque |

### Java

- **Javadoc en todo tipo y en todo método**, públicos o no, salvo los métodos triviales (`getters`, `setters`, `toString` evidentes y los `@Override` que no cambian el sentido). Los privados con lógica llevan Javadoc igual.
- `@param` por cada parámetro (con unidad y rango), `@return` si no es `void`, `@throws` por cada excepción que el método decide lanzar. Un primer párrafo con el qué y el para qué; `{@code}` y `{@link}` para citar nombres. En español, salvo que el proyecto ya use otro idioma.
- Campos que no se explican con su nombre (unidades, límites, por qué son estáticos o `volatile`) llevan Javadoc. Las constantes con valor de negocio dicen su origen.

### Python

- **Docstring en todo módulo, clase y función**, públicos o no, salvo funciones triviales de una línea cuyo nombre lo dice todo. Estilo Google (secciones `Args:`, `Returns:`, `Raises:`) si el proyecto no tiene otro, y PEP 257.
- La primera línea es el qué, en una frase que acaba en punto; el resto, el para qué y el uso. Los tipos van en las anotaciones, no repetidos en el docstring.

### Oracle

- **Paquete:** la especificación (`.pks`) abre con un bloque que dice qué agrupa y para qué sirve, y cada subprograma público lleva su comentario encima con el formato de PLDoc (`/** … */`, `@param`, `@return`, `@throws`) o el que el proyecto ya use. El cuerpo (`.pkb`) documenta los privados con lógica.
- **Objetos sueltos** (vistas, disparadores, scripts de migración): comentario de cabecera con el qué y el para qué, y `COMMENT ON TABLE` y `COMMENT ON COLUMN` en tablas y columnas.
- **APEX:** la descripción de la aplicación y el campo «Comentarios» de cada página, región, proceso y autorización dicen qué hacen y para qué. La lógica no vive en la página (`oracle-apex.instructions.md`), así que el detalle está en el paquete.

### Power Automate

- **El flujo lleva descripción:** qué hace, para qué sirve, quién lo usa, de qué sistemas depende y qué requisitos cubre (`RF-n`, `SEG-n`).
- **El nombre de cada acción dice qué hace** (`Buscar_responsable_del_cliente`, no `Get_items`); los ámbitos empiezan por `Ambito_` y dicen qué agrupan.
- **Las expresiones no triviales llevan una acción de nota (`Nota_…`) o su explicación en la receta:** qué calculan y para qué, con un ejemplo con datos.
- **La receta de montaje** (`doc/flujos/<flujo>-receta.md`) cuenta el flujo paso a paso: disparador, cada acción con su nombre, parámetros y expresiones, orden y ramas. Es documentación y también la forma de montarlo a mano.
- Se comprueba con `tools/check_flujo.py` (nombres por defecto, descripción) y lo lee una persona.

## Comentarios dentro del código

- **Un comentario encima de cada bloque que no se entiende de un vistazo:** una condición de negocio, un bucle con intención, un algoritmo, una consulta con varios cruces, una conversión, un truco para esquivar un límite. Dice **qué hace y para qué**, y la regla de la que viene si existe.
- **No repite el código.** `i++ // suma uno` no vale. Vale `// Cuenta los pedidos vencidos para decidir si se bloquea al cliente (RN-2).`
- **Los números y textos con significado tienen nombre** (constante) y un comentario con su origen y su unidad. Un número suelto en una condición es un error.
- **Se explican las decisiones raras:** por qué se hace así y no de la forma obvia, qué se probó antes, qué no se debe tocar sin mirar.
- **Se escriben para quien llega nuevo:** frases completas, sin abreviaturas privadas, sin bromas ni nombres propios.
- **Un comentario que miente es peor que ninguno.** Cuando cambia el código, cambia su documentación en el mismo cambio. Documentación desfasada es un defecto.
- **Nada de código comentado, de `TODO` vacíos ni de «arreglo temporal» sin fecha, dueño y motivo.**

## Lo que se comprueba

- `tools/check_cabecera.py` comprueba la cabecera de archivo.
- `tools/check_documentacion_codigo.py` revisa lo que se ve sin ejecutar: tipos, clases, funciones y subprogramas sin documentación, métodos sin `@param`, `@return` o `Args:`/`Returns:`, documentaciones de una palabra, bloques largos sin ningún comentario y números sueltos en condiciones. Es una red heurística: no entiende si la explicación es buena.
- **Si es buena lo comprueba una persona:** el Cuestionador, al verificar el cierre, lee una muestra del código y comprueba que cada pieza dice qué hace y para qué sirve, que no repite el código y que coincide con lo que el código hace de verdad.
- **El programador** ejecuta el validador antes de cerrar cada tarea y deja el informe sin errores. El **Documentador** lee esta documentación para escribir el documento de diseño: una pieza que no dice qué hace ni para qué sirve la devuelve al programador como defecto.
