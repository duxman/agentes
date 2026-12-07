---
paths:
  - "**/*.java"
  - "**/*.jmx"
---

# Fase de pruebas

> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; «Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`; «Experto en bases de datos», `experto-bd`. Los canales directos ya no existen: lo que haga falta va en la entrega.

> **Autoría (TDD).** Las pruebas unitarias las escribe el Probador funcional **antes** de implementar, en modo *pruebas unitarias*, siguiendo estas reglas y las de `java-junit.md`. El programador las hace pasar y no las crea ni las modifica (el hook lo rechaza mientras están en rojo); el bloque de pruebas del plan sigue siendo suyo para lo que no es unitario.

Las pruebas son una fase del cambio, no un añadido opcional al final. Un comportamiento nuevo o modificado no está terminado si no se ha propuesto, por escrito, cómo se comprueba.

El detalle de cada herramienta está en [java-junit.md](java-junit.md) y [java-pruebas-externas.md](java-pruebas-externas.md).

## Qué se propone siempre

Al planear un cambio que altera comportamiento, el plan incluye este bloque. Si un nivel no aplica, se dice y se da el motivo. No se omite en silencio.

- Unitaria: qué comportamiento, qué colaborador se sustituye y qué afirmación lo demuestra.
- Slice o integración: solo si la unitaria no puede probar el contrato (HTTP, persistencia, transacción).
- Navegador: solo si hay un flujo visible que ni la unitaria ni el slice cubren. No es una prueba de carga.
- Carga: escenario, datos, hilos, rampa, duración, criterio de éxito y entorno. Obligatoria de proponer si el cambio añade o altera un endpoint HTTP, un lote, una consulta que puede crecer, una escritura concurrente o un recurso compartido. Si no hay nada de eso, se escribe «carga: no aplica» y por qué.

## Qué entra en el incremento

- La unitaria del comportamiento que se acaba de escribir forma parte del mismo incremento, salvo que el usuario diga que no.
- Selenium y JMeter se ejecutan solo en local o en un entorno de pruebas, nunca contra producción: una de carga puede tumbar un entorno. Una de navegador necesita un blanco desplegado y un navegador.
- Las pruebas se ejecutan. El cierre dice el comando exacto y su resultado.

## Cómo queda documentada

- Cada prueba dice qué comportamiento cubre y qué no cubre. En unitarias, el nombre del método y, si hace falta, `@DisplayName`. En la clase, un Javadoc corto con el alcance.
- Una prueba de carga lleva junto al plan un texto con objetivo, entorno, carga, criterio de éxito y qué no mide. No basta con dejarlo en el chat.
- El resumen del cambio lista las pruebas añadidas, las solo propuestas y el comando que las ejecutaría.
- No se da por medida una capacidad a partir de una ejecución en la GUI ni de un portátil. Si no se ha ejecutado, se dice que es una propuesta.
