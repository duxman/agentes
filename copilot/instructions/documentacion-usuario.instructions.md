---
applyTo: 'doc/usuario/**'
name: "Documentación de usuario"
description: "Use when writing, updating or verifying the user manual as each phase closes: manual de usuario en doc/usuario/, escrito a partir del análisis funcional y del código ya probado, con trazabilidad a requisitos y casos de prueba que pasan, limitaciones conocidas y verificación de que lo documentado coincide con lo implementado. Crece en cada cierre de fase."
---

# Documentación de usuario

El manual explica a quien usa el producto cómo usarlo. Lo escribe el Documentador al cerrar cada fase, con lo que esa fase deja probado: el manual crece fase a fase. No sustituye al README ni a la memoria de decisiones, que son para quien desarrolla.

## De dónde sale cada cosa

| Fuente | Para qué |
|---|---|
| Informe de pruebas funcionales (`doc/pruebas/`) | **Qué se puede documentar:** solo el comportamiento de casos que `pasan`. |
| Código | Los nombres exactos que ve el usuario: menús, botones, comandos, parámetros, valores por defecto, límites, mensajes, pines. |
| Análisis funcional y documento de tareas | Para qué sirve cada función y a quién va dirigida; el orden lógico del manual. |
| Documento de diseño (`doc/diseno/`) | En código heredado, el comportamiento `confirmado`, `leído` u `observado`. |

- **Manda lo implementado y probado.** Si el análisis dice una cosa y el sistema hace otra, se documenta lo que hace y la discrepancia se devuelve al orquestador. No se documenta lo que el análisis pedía y no se hizo.
- **Nada sin respaldo.** Una función con casos que fallan, bloqueados o pendientes no se documenta como disponible: o se omite, o va a «Limitaciones conocidas».
- **Nombres literales.** Lo que el usuario lee en pantalla, en el serie o en la API se copia del código tal cual.
- **Nada inventado.** Sin capturas, cifras ni ejemplos que no salgan del código o de las pruebas. Las capturas, si las hay, las aporta el usuario o salen de la evidencia de las pruebas.

## Dónde vive

- `doc/usuario/<producto>.md`. Si crece, `doc/usuario/<producto>/indice.md` más un archivo por sección.
- Solo el Documentador escribe en `doc/usuario/`. Si el usuario pide un formato publicable (Word, PDF, web), se genera desde este Markdown, que sigue siendo la fuente.

## Estructura

Siempre estas secciones, en este orden y con estos nombres (las lee `tools/check_manual.py`). Si una no aplica, se escribe «No aplica.»:

````markdown
# Manual de usuario: <producto>

- **Versión documentada:** <versión o commit del informe de pruebas>
- **Cubre:** <documento de tareas> hasta <F<n>>
- **Basado en:** <análisis, documento de tareas, informes de pruebas, con rutas>
- **Estado:** borrador | verificado | publicado
- **Última actualización:** AAAA-MM-DD

## Introducción
Qué es, para quién y qué permite hacer, en pocas líneas.

## Antes de empezar
Requisitos, instalación, conexiones (en firmware, tabla de conexiones y avisos de tensión y corriente), configuración inicial.

## Primeros pasos
El camino más corto hasta el primer resultado útil.

## Uso
Una subsección (`###`) por tarea del usuario («Cambiar de modo», «Guardar un perfil»), no por módulo del código. Cada una: para qué sirve, pasos numerados, qué debería ver el usuario.

## Referencia
Opciones, parámetros, comandos, endpoints o pantallas, con sus valores por defecto y límites.

## Mensajes y errores
Cada mensaje que puede ver el usuario: qué significa y qué hacer.

## Solución de problemas
Síntoma → causa probable → qué hacer.

## Limitaciones conocidas
Lo que no funciona o no se ha probado: defectos aceptados, casos pendientes, fuera de alcance.

## Trazabilidad

| Sección | Requisitos | Casos de prueba |
|---|---|---|
| Cambiar de modo | RF-1 | PF-01, PF-02 |

## Cambios

| Fecha | Versión documentada | Cambio |
|---|---|---|
````

## Cómo se escribe

- Para el usuario, no para quien programó: sin nombres de clases, módulos ni detalles internos.
- Frases cortas, segunda persona, un paso por número, el resultado esperado después de cada paso importante.
- Las advertencias de seguridad (tensiones, corriente, datos que se borran) van antes del paso al que afectan, no al final.
- En la tabla «Trazabilidad», «Sección» es el título exacto de una sección o subsección del manual.

## Verificación

Antes de pasar a `verificado`:

1. `python tools/check_manual.py <manual> --resultados <resultados-….json>` (uno o varios informes) comprueba la estructura y que cada caso citado en «Trazabilidad» pasa en el informe más reciente. Es un comando: se ejecuta con autorización.
2. El Cuestionador técnico, en modo *verificar documentación*, comprueba contra el código y el informe que lo documentado coincide con lo implementado (obligatorio).

## Actualizaciones

- En cada cierre de fase se añade lo que esa fase deja disponible y se actualiza «Cubre». Lo de fases no cerradas no se documenta.
- Lo que solo respaldan casos «en entrega» se documenta al llegar la entrega, cuando esos casos pasan.
- En una fase entregable el manual cubre todo lo entregado y el usuario lo sigue en la UAT. Con su aceptación pasa a `publicado`; entre entregas está `verificado`.
- Un cambio que el usuario puede notar actualiza el manual en el cierre de ese desarrollo: solo las secciones afectadas, con su fila en «Cambios» y la nueva «Versión documentada».
- Un manual `publicado` que deja de coincidir con el producto no se deja así: se corrige o se marca la diferencia en «Limitaciones conocidas» hasta corregirlo.
