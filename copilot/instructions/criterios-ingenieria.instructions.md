---
name: "Criterios de ingeniería de software"
description: "Use when evaluating, challenging or justifying a technical decision, a design, a plan or an architecture: criterios de ingeniería con los que se mide una decisión (problema real, simplicidad, cohesión y acoplamiento, contratos, errores, concurrencia, datos, seguridad, rendimiento, testabilidad, observabilidad, reversibilidad, dependencias, mantenibilidad). Vara de medir del Cuestionador técnico y de cualquier plan de cambio relevante. Independiente del lenguaje."
---

# Criterios de ingeniería de software

Vara de medir común para decidir y para cuestionar. Es independiente del lenguaje: lo propio de cada tecnología está en `java*.instructions.md`, `python*.instructions.md`, `arduino.instructions.md` y `oracle*.instructions.md`, y tiene prioridad en su terreno.

Cada criterio trae la pregunta que hay que poder responder y la señal de que algo va mal. Un criterio no es una orden: es una pregunta que la decisión tiene que resistir. No sustituyen a las prácticas declaradas; sirven también para cuestionarlas.

## 1. Problema antes que solución

- **Pregunta:** ¿qué problema concreto resuelve y quién lo tiene hoy?
- **Alarma:** se construye para un caso que «quizá haga falta»; la solución llegó antes que el requisito; no hay forma de saber si funcionó.

## 2. Simplicidad

- **Pregunta:** ¿es la solución más simple que cumple el requisito? ¿Qué se podría quitar sin perder nada?
- **Alarma:** capas, abstracciones, parámetros o configuración sin un segundo caso real que los use; hace falta una explicación larga para un cambio pequeño.

## 3. Cohesión y acoplamiento

- **Pregunta:** ¿cada pieza tiene una sola razón para cambiar? ¿Cuántas piezas hay que tocar para un cambio típico?
- **Alarma:** una clase o módulo que «sabe de todo»; dependencias circulares; un módulo que conoce el interior de otro; un cambio pequeño que obliga a tocar muchos archivos.
- Las dependencias apuntan hacia lo estable y hacia abstracciones, no hacia detalles que cambian.

## 4. Diseño de tipos e interfaces

- **Pregunta:** ¿la interfaz dice lo que hace y no deja usarla mal? ¿Se puede extender sin modificar lo que ya funciona?
- **Alarma:** interfaces anchas que obligan a implementar lo que no se usa; herencia para reutilizar código y no para especializar; un subtipo que no puede sustituir a su base; estados inválidos que el tipo permite representar.

## 5. Duplicación

- **Pregunta:** ¿hay un mismo conocimiento escrito en dos sitios?
- **Alarma:** dos lugares que hay que cambiar a la vez o se rompen. Y la contraria: una abstracción creada con un solo caso, o dos cosas unidas porque hoy se parecen. No se abstrae hasta el tercer caso real.

## 6. Contratos y compatibilidad

- **Pregunta:** ¿qué promete esto a quien lo usa y qué pasa con los consumidores que ya existen?
- **Alarma:** un cambio de firma, formato, esquema o protocolo sin versión ni plan de migración; comportamiento del que alguien depende y no está escrito; entradas que se aceptan sin validar en el borde.

## 7. Errores y resiliencia

- **Pregunta:** ¿cómo falla, quién se entera y en qué estado queda el sistema?
- **Alarma:** solo se ha pensado el caso feliz; errores tragados; llamadas externas sin límite de tiempo; reintentos sin tope ni espera; una operación que no puede repetirse sin duplicar efectos; un fallo parcial que deja datos a medias.

## 8. Estado y concurrencia

- **Pregunta:** ¿quién es el dueño de cada dato mutable y qué pasa si dos lo tocan a la vez?
- **Alarma:** estado global; estado compartido sin estrategia escrita (sincronización, confinamiento o estructura concurrente); orden de ejecución del que se depende sin garantizarlo; bloqueos tomados en orden distinto.

## 9. Datos

- **Pregunta:** ¿cómo evoluciona el esquema, cómo se migra lo que ya existe y qué pasa cuando el volumen crece diez veces?
- **Alarma:** esquema sin versión; migración irreversible sin copia ni vuelta atrás; integridad confiada solo al código de la aplicación; consultas o listas sin límite.

## 10. Seguridad

- **Pregunta:** ¿qué puede hacer con esto alguien que no debería, y qué es lo peor que pasa?
- **Alarma:** entrada externa tratada como de confianza; más permisos de los necesarios; secretos en código, configuración versionada o logs; criptografía propia o débil; superficie nueva expuesta sin necesidad.

## 11. Rendimiento y recursos

- **Pregunta:** ¿cuál es el presupuesto (tiempo, memoria, CPU, energía) y qué medida dice que se cumple?
- **Alarma:** optimizar sin medir; complicar el diseño por un rendimiento que nadie ha pedido; y la contraria: ignorar un coste que crece con los datos o con la carga. En embebido, además: memoria dinámica en caminos críticos, temporización no acotada.

## 12. Testabilidad

- **Pregunta:** ¿se puede probar esta pieza sola, de forma repetible, y qué prueba demostraría que la decisión fue un error?
- **Alarma:** hace falta levantar todo el sistema para probar una regla; dependencias que no se pueden sustituir; resultados que dependen del reloj, del orden o de la red.

## 13. Observabilidad

- **Pregunta:** cuando esto falle en uso real, ¿cómo se sabrá y con qué se diagnosticará?
- **Alarma:** no hay log, métrica ni señal del fallo; el error se descubre porque alguien se queja.

## 14. Reversibilidad y entrega

- **Pregunta:** ¿se puede deshacer? ¿Se puede entregar en pasos pequeños que se comprueban por separado?
- **Alarma:** un cambio grande que solo funciona entero; una decisión sin vuelta atrás tomada con la misma ligereza que una reversible. Cuanto menos reversible, más evidencia se exige.

## 15. Dependencias

- **Pregunta:** ¿por qué esta dependencia y no lo que ya trae la plataforma o veinte líneas propias? ¿Quién la mantiene y qué arrastra?
- **Alarma:** una librería grande para una función pequeña; proyecto sin mantenimiento; licencia sin revisar; versión elegida de memoria; no hay plan si desaparece.

## 16. Mantenibilidad

- **Pregunta:** ¿lo entenderá dentro de un año alguien que no estuvo hoy, y sabrá por qué se hizo así?
- **Alarma:** nombres que no dicen lo que hay; ingenio donde bastaba claridad; el porqué solo está en la cabeza de alguien o en un chat.

## 17. Consistencia

- **Pregunta:** ¿resuelve esto como el resto del proyecto resuelve problemas parecidos?
- **Alarma:** una segunda forma de hacer lo mismo sin retirar la primera; una excepción a la arquitectura que no está justificada por escrito.

## Cuando dos criterios chocan

Casi toda decisión real cambia una cosa por otra. No se oculta: se dice qué se gana, qué se pierde y por qué aquí compensa.

Orden por defecto cuando no hay un motivo escrito para otro:

1. Corrección y seguridad.
2. Simplicidad.
3. Reversibilidad.
4. Rendimiento, solo si está medido o hay un presupuesto que lo exige.
5. Elegancia y generalidad.

Quien propone invertir este orden en un caso concreto lo justifica; quien cuestiona puede pedir esa justificación. Este orden es también la regla de desempate de la escalera de desacuerdos (`orquestacion.instructions.md`).
