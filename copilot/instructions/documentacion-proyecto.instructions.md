---
applyTo: 'doc/funcional/**, doc/tecnica/**'
name: "Documentación funcional y de diseño"
description: "Use when writing, updating or verifying the functional document and the design document of a developed system: documento funcional (qué hace, para quién, con qué reglas) y documento de diseño (cómo está construido, por qué, cómo se mantiene), escritos por el Documentador en lenguaje humano a partir del análisis, la arquitectura, el código documentado y las pruebas. Junto con el manual de usuario forman las tres salidas de documentación."
---

# Documentación funcional y de diseño

Decidido por el usuario el 2026-11-18. El Documentador entrega **tres documentos**, cada uno para una persona distinta y todos en lenguaje humano:

| Documento | Para quién | Responde a | Dónde vive | Reglas |
|---|---|---|---|---|
| **Funcional** | Responsables de negocio, analistas, soporte, quien decide si el sistema sirve | ¿Qué hace el sistema, para quién y con qué reglas? | `doc/funcional/funcional-<nombre>.md` | Este archivo |
| **De diseño** | Quien lo va a mantener, ampliar o revisar | ¿Cómo está construido, por qué así y cómo se toca sin romperlo? | `doc/tecnica/diseno-<nombre>.md` | Este archivo |
| **De usuario** | Quien lo usa cada día | ¿Cómo lo uso para hacer mi tarea? | `doc/usuario/<producto>.md` | `documentacion-usuario.instructions.md` |

No son tres copias: cada uno cuenta lo suyo y remite a los otros. Solo el Documentador escribe en estas carpetas. No sustituyen al análisis (que dice qué se pidió), a la arquitectura (que dice qué se decidió) ni a la memoria de decisiones: los explican y los ponen al día con lo que de verdad quedó construido.

## De dónde sale cada cosa

- **El código documentado.** La documentación del código (`documentacion-codigo.instructions.md`) es la fuente de «qué hace cada pieza y para qué». Una pieza sin documentación o con una que no coincide con lo que hace se **devuelve al programador como defecto**; el Documentador no la inventa.
- **El análisis** para el propósito, los actores, los casos de uso y las reglas de negocio; **la arquitectura y la memoria de decisiones** para el porqué del diseño y las alternativas descartadas; **el informe de pruebas** para saber qué está probado.
- **Manda lo implementado y probado.** Si el análisis o la arquitectura dicen una cosa y el código hace otra, se documenta lo que hay y la discrepancia se devuelve al orquestador. Lo que no está probado va a «Limitaciones conocidas».
- **Nada inventado.** Ni cifras, ni nombres, ni diagramas de algo que no existe.

## Lenguaje humano

El valor de estos documentos es que se entiendan. Reglas, que `tools/check_documento.py` ayuda a cumplir:

- **El para qué antes que el cómo.** Cada sección empieza por lo que importa a quien lee y luego baja al detalle.
- **Frases cortas y en voz activa**, de unas 20 palabras de media y sin pasar de 40. Un párrafo, una idea.
- **Sin jerga sin explicar.** La primera vez que sale una sigla o un término técnico, se explica con palabras corrientes; los que se repiten van al glosario. Se usan los nombres que usa el usuario (los del glosario del análisis), no los de las clases.
- **Un ejemplo con datos por cada regla.** «Un pedido de 150 unidades a 2 € cuesta 300 €, porque desde 100 unidades no se cobra recargo de gestión», antes que «aplica la regla RN-2».
- **Los identificadores (`RF-3`, `SEG-4`, `T-07`) van en la trazabilidad y entre paréntesis**, no en medio del texto como si el lector los conociera.
- **Sin relleno.** Nada de «cabe destacar» ni de párrafos que repiten el título. Si una sección no tiene nada que decir de este sistema, no se escribe.
- **Diagramas cuando ayudan** (Mermaid dentro del Markdown), siempre con una frase que dice qué se ve.

## Documento funcional

Cabecera: `Estado: borrador | verificado | publicado`, `Fecha`, `Versión documentada`, `Fuentes` (análisis, informe de pruebas) y `Cubre` (fases). Secciones, en este orden y con estos nombres:

1. **Para qué sirve:** el problema que resuelve y para quién, en un párrafo.
2. **Qué hace y qué no hace:** alcance en lenguaje llano y lo que queda fuera.
3. **Quién lo usa:** cada tipo de persona o sistema y lo que hace con él.
4. **Qué se puede hacer:** cada caso de uso contado como una pequeña historia, con sus variantes y errores («si el cliente no existe, el sistema…»).
5. **Reglas de negocio explicadas:** cada regla con su motivo, su valor exacto, qué pasa en el límite y un ejemplo con números.
6. **Qué datos maneja:** qué entra, qué sale, qué se guarda, cuánto tiempo y qué significa cada dato importante.
7. **Quién puede hacer qué y cómo se protege:** roles y permisos, sesiones, límites de uso, qué se registra y qué datos son sensibles, sin jerga de seguridad.
8. **Casos especiales y límites:** lo que pasa cuando algo sale mal o se usa fuera de lo previsto.
9. **Preguntas frecuentes:** las que de verdad harán quienes lo usen o lo soporten, con su respuesta.
10. **Limitaciones conocidas.**
11. **Glosario.**
12. **Trazabilidad:** cada sección con los requisitos y reglas que cubre (`RF-n`, `RN-n`, `SEG-n`) y los casos de prueba que lo respaldan.
13. **Cambios.**

## Documento de diseño

Misma cabecera, con `Fuentes` (análisis, arquitectura, memoria de decisiones, código) y `Cubre`. Secciones:

1. **Resumen en una página:** qué es el sistema, de qué piezas se compone y cómo encajan, para que alguien que llega nuevo lo entienda en cinco minutos.
2. **Mapa de componentes:** un diagrama y una tabla con cada pieza: qué hace, para qué sirve y de quién depende. Sale de la documentación del código.
3. **Cómo funciona por dentro:** los flujos principales paso a paso (qué pasa cuando alguien hace X, de la petición a la base de datos y vuelta), con diagrama de secuencia donde ayude.
4. **Los datos:** modelo, tablas o estructuras, relaciones y qué guarda cada una y para qué.
5. **Interfaces y contratos:** servicios, paquetes y formatos con los que habla con el exterior y entre sus piezas, con un ejemplo de cada uno.
6. **Seguridad:** cómo se autentica, cómo se autoriza, cómo viven las sesiones, qué límites de uso hay, qué se registra y cómo se defiende de los ataques de `seguridad-minimos.instructions.md`, indicando **dónde está implementada cada medida**.
7. **Decisiones y alternativas descartadas:** las decisiones que más condicionan el diseño, con el porqué en lenguaje llano y la referencia a la memoria de decisiones.
8. **Configuración y entornos:** qué se configura, dónde y qué cambia entre desarrollo, pruebas y producción.
9. **Cómo se construye, se prueba y se despliega:** las órdenes exactas.
10. **Qué mirar cuando falla:** registros, trazas, métricas y los fallos más probables con su primera comprobación.
11. **Puntos delicados y deuda conocida:** lo que no se debe tocar sin mirar y por qué.
12. **Cómo ampliarlo:** receta para los cambios más probables (añadir un campo, un rol, un servicio).
13. **Glosario.**
14. **Trazabilidad:** cada sección con los requisitos, las decisiones y los archivos de código en que se apoya.
15. **Cambios.**

## Cuándo se escribe y se verifica

- **Primera fase:** el Documentador redacta los tres documentos con lo que esa fase deja. **Cada cierre de fase** los pone al día, y solo en lo que cambió.
- **Fase intermedia:** al menos el documento de diseño y el funcional crecen con lo construido; el manual de usuario, solo con lo que el usuario ya puede usar. **Fase entregable:** los tres, completos para lo entregado.
- Se proponen `tools/check_documento.py funcional|diseno <archivo>` y `tools/check_manual.py` (este, para el manual) y se corrige lo que señalan.
- **El Cuestionador los verifica** en modo *verificar documentación*: abre el código y comprueba que lo que dicen los documentos existe, que las reglas y los ejemplos con números son ciertos y que no falta nada importante. Cada discrepancia es una objeción con su solución.
- Los publica el usuario. Si pide Word, PDF o web, se genera desde este Markdown, que sigue siendo la fuente.
