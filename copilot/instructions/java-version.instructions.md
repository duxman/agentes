---
name: "Java: última LTS, la fija la arquitectura"
description: "Use when choosing Java version, JDK APIs, compiler release, Maven or Gradle source level, or avoiding obsolete and insecure Java. La versión de Java la propone el Ingeniero de diseño en la arquitectura: la última LTS vigente (hoy Java 25, a confirmar en la fuente oficial al decidir). Un proyecto existente conserva la suya hasta que la arquitectura la cambie. No generar código obsoleto ni inseguro. También cómo se elige la versión de cualquier librería: línea mayor en las instrucciones, versión exacta del BOM o de la fuente oficial, nunca de memoria."
applyTo: "**/*.java, **/pom.xml, **/*.gradle, **/*.gradle.kts"
---

# Versión de Java

Declarado el 2026-10-31; **actualizado el 2026-11-14**: la versión no es un mínimo fijo escrito aquí, sino la **última LTS vigente**, que propone el Ingeniero de diseño en «Plataformas y versiones» de la arquitectura (fuente oficial y fecha, nunca de memoria). Hoy el último LTS es Java 25. Java 21 solo vale en un proyecto existente que ya lo fije. Se usa lo estable de la versión elegida.

## Qué se escribe

- La versión es la de la arquitectura (por defecto, la última LTS). No generar estilo ni APIs de Java 8, 11 o 17 si la versión elegida ya tiene un reemplazo: `record`, clases selladas, `switch` con patrones, bloques de texto, `instanceof` con patrón, `java.time`, try-with-resources, colecciones secuenciadas y, si el problema es mucha E/S bloqueante, hilos virtuales.
- Preferir lo estable de la versión elegida frente al equivalente más viejo. Si una API o sintaxis disponible en ella es estable y expresa mejor el problema, usarla. No rebajar el código a una versión anterior para evitar lo nuevo.
- No usar APIs en preview ni incubadoras, salvo que el usuario lo pida. Si no está claro que una API es estable en 25, decirlo y comprobar la documentación oficial del JDK 25 antes de usarla. No inventar la firma.
- En un proyecto nuevo, el compilador se fija en 25 (`release` 25). No dejar el valor por defecto del JDK de la máquina y no fijarlo en 21 si el proyecto puede ser 25.
- Si el proyecto ya fija otra versión, no cambiarla sin autorización: subir o bajar el `release` puede romper la compilación. Si está por debajo de 21, decirlo. El mínimo declarado es 21.

## Versiones de librerías

Regla única para cualquier dependencia (JUnit, Mockito, Selenium, drivers, clientes…). Las instrucciones fijan la **línea mayor**; nunca un número de parche, porque caduca.

1. Si el proyecto ya declara la versión, se respeta. No se sube ni se baja sin autorización.
2. Si el proyecto usa Spring Boot y el BOM gestiona la dependencia, no se escribe versión: manda el BOM. Se comprueba en la lista oficial de dependencias gestionadas, no de memoria.
3. Si hay que fijar una versión nueva, se consulta la fuente oficial de la librería en ese momento, se propone la última estable de la línea mayor que marcan las instrucciones, citando la fuente y la fecha, y se espera autorización: añadir una dependencia cambia el build.
4. La versión elegida y su motivo quedan en la memoria de decisiones.
5. No se escribe de memoria un número de versión ni se inventa uno que no se ha comprobado. Si no se puede comprobar, se dice.

## Qué no se escribe

Obsoleto o inseguro no entra aunque todavía compile. Si el código existente ya lo usa, no se borra sin avisar.

- Applets, AWT como interfaz por defecto, `SecurityManager`, `finalize`, `Thread.stop`, `suspend` y `resume`, `Observable` y `Observer`.
- `java.util.Date` y `Calendar` en código nuevo. Fechas con `java.time`.
- `new Integer`, `new Long` y el resto de constructores de envoltorios. Usar `valueOf` o el autoboxing, sin depender de `==`.
- `Vector`, `Hashtable` y `Stack` en código nuevo, salvo una razón de compatibilidad escrita.
- APIs internas `sun.*` y `com.sun.*`.
- Criptografía débil para seguridad: MD5, SHA-1, DES, 3DES, RC4 y cifrado en modo ECB. Para contraseñas, un hash adaptativo (PBKDF2, bcrypt, scrypt o Argon2), no un hash rápido solo. Para tokens y claves, `SecureRandom`, no `Random` ni `Math.random`.
- TLS 1.0 y 1.1. No desactivar la verificación del certificado ni aceptar cualquier nombre de host.
- Secretos, contraseñas o claves en el código o en el repositorio.
- `ObjectInputStream` sobre datos que no sean de confianza. La deserialización nativa de Java no es un formato de entrada.
- Tragar excepciones de seguridad o dejar un fallo solo en `System.out`.

Si una API está retirada o marcada para retirada en Java 25, no se usa en código nuevo. Se elige el reemplazo estable de 25. Si el proyecto todavía no puede compilar con 25, el reemplazo tiene que existir como mínimo en el estándar de 21.
