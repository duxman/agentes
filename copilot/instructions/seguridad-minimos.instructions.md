---
applyTo: 'doc/analisis/**, doc/tareas/**, **/*.java, **/*.py, apex/**, **/*.sql, **/*.pks, **/*.pkb'
name: "Seguridad mínima de aplicaciones empresariales"
description: "Use when analysing, designing, planning, building or testing an enterprise application with users, data or services in Java, Python or Oracle (PL/SQL, APEX, ORDS): nivel ASVS (L1 por defecto, L2 y L3 si el usuario lo elige) que siempre se pregunta, cuestionario de seguridad del Analista, requisitos SEG-n, mínimos que no pueden faltar (login, roles, sesión, entradas, errores, registro, secretos) y cómo se cumplen en cada tecnología. No aplica a firmware."
---

# Seguridad mínima de aplicaciones empresariales

Decidido por el usuario el 2026-11-18, tras una primera aplicación Java que salió sin login, con el home roto, sin las pautas de log y con dudas de seguridad. Antes la seguridad dependía de que alguien se acordara. Ahora se pregunta siempre, se escribe como requisito y se comprueba al cerrar cada fase.

## Alcance

- **Aplica** a aplicaciones de entorno empresarial con usuarios, datos o servicios: web, API, procesos por lotes y aplicaciones Oracle (PL/SQL, APEX, ORDS), en Java, Python, Oracle y flujos de Power Automate en la nube.
- **No aplica a firmware** (ESP32 y similares): lo cubre `arduino.instructions.md`. El análisis lo declara con «Nivel de seguridad: no aplica (firmware)» y es lo único que justifica el «no aplica».
- Referencia: **OWASP ASVS 5.0** (17 capítulos, tres niveles acumulativos L1, L2, L3) y **OWASP Top 10:2025**. Esta lista es un resumen propio, no sustituye al estándar. Cuando haga falta el detalle de un requisito, se consulta la fuente (asvs.dev, owasp.org); no se cita de memoria su número.

## Acceso de empresa (solo bajo petición)

Si el usuario pide expresamente las reglas de acceso de la empresa (SSO con Entra ID a través de SAP APIM, mínimo privilegio y aislamiento de datos por cliente y sección), el análisis lo deja escrito con `- **Acceso de empresa:** sí` y se aplica además `acceso-empresa.instructions.md`: una decimotercera área, «Aislamiento de datos», y sus casos hostiles. Sin esa petición no se activa ni se propone por defecto.

## Nivel

- **L1 por defecto**: la línea base mínima para cualquier aplicación. **L2** si el usuario lo decide (por ejemplo, datos personales o confidenciales en volumen). **L3** también se puede elegir (finanzas, salud, infraestructuras críticas, o simplemente porque el usuario lo quiere). Los niveles son acumulativos: L2 incluye L1 y L3 incluye L2.
- **Hasta L3 se puede llegar.** La lista de «Lo que no puede faltar» de abajo es el suelo de L1 y no cubre L2 ni L3. Con L2 o L3, el Analista y el Ingeniero de diseño **consultan los requisitos de ese nivel en ASVS 5.0** (asvs.dev), los traen como SEG-n con su criterio verificable y marcan en cada uno el nivel del que viene. Lo que ASVS pida y esta instrucción no recoja manda ASVS. El Cuestionador revisa que no falte ninguno del nivel elegido, y el cambio de nivel a L3 queda en la memoria de decisiones.
- **Siempre se pregunta.** El Analista propone el nivel y cada respuesta del cuestionario, pero ninguna vale hasta que el usuario la confirma. Lo que falta es una pregunta abierta, nunca un valor por defecto. Una respuesta «no aplica» solo vale si la da el usuario.

## Cuestionario del Analista

Se hace en toda aplicación nueva y en todo cambio que añada usuarios, datos, archivos o integraciones. Va **en una sola tanda**, todas las áreas a la vez, con una propuesta para cada una que el usuario confirma o cambia (es la excepción a las cinco preguntas máximo de `analisis.instructions.md`).

| Área | Pregunta | ASVS |
|---|---|---|
| Nivel | ¿L1, L2 o L3? (se propone L1) | todos |
| Usuarios y exposición | ¿Quién la usa (empleados, externos, otros sistemas) y desde dónde (intranet, VPN, internet)? | V4, V12 |
| Autenticación | ¿Login propio o acceso corporativo (OIDC, SAML, LDAP)? ¿Doble factor? | V6, V10 |
| Autorización | ¿Qué roles hay, qué puede hacer cada uno y quién administra los usuarios? | V8 |
| Sesiones | ¿Cuánto dura la sesión sin actividad y como máximo? | V7 |
| Datos | ¿Qué datos personales o confidenciales maneja? ¿Cuáles se cifran? ¿Hay normativa (RGPD)? | V14, V11 |
| Secretos y configuración | ¿Dónde se guardan credenciales, claves y direcciones por entorno? | V13 |
| Registro y auditoría | ¿Qué acciones se auditan, quién consulta el registro y cuánto se conserva? | V16 |
| Archivos | ¿Se suben o se descargan archivos? ¿Tipos y tamaño máximo? | V5 |
| Integraciones | ¿Llama a otros sistemas o la llaman? ¿Cómo se autentican entre ellos? | V4, V12 |
| Límites y abuso | ¿Cuántas peticiones por minuto admite cada usuario y origen, cuántos intentos de acceso fallidos, qué tamaño máximo de petición y de archivo, cuántas filas por página? | V2, V4 |
| Entornos y despliegue | ¿Qué entornos hay, quién despliega y quién revisa las dependencias? | V13, V15 |

Cada área acaba en una fila **SEG-n** de la sección «Seguridad» del análisis (formato en `analisis.instructions.md`): decisión, requisito verificable («dado…, cuando…, entonces…») y origen. Un SEG-n es un requisito como un RF: el Faseador lo copia, cada uno acaba en una tarea (`check_tareas.py`) y el Probador lo prueba.

## Lo que no puede faltar (suelo de L1, vale también en L2 y L3)

El cuestionario decide lo que no se sabe. Esto se exige siempre, lo mencione el usuario o no:

- **Denegar por defecto.** Todo acceso exige autenticación, salvo lo público que figure por escrito. La autorización se comprueba en el servidor en cada petición: ocultar un botón no protege.
- **Contraseñas** con el mecanismo de la plataforma (algoritmo lento y con sal), nunca en claro ni con un hash rápido, y sin contraseñas por defecto. Con acceso corporativo no hay contraseñas locales.
- **Sesión** con identificador de la plataforma, cookie `Secure`, `HttpOnly` y `SameSite`, caducidad por inactividad y total, e invalidación al cerrar sesión.
- **Intentos de acceso fallidos limitados** (espera o bloqueo temporal).
- **Toda entrada se valida en el servidor** (tipo, longitud, rango, formato), toda consulta lleva parámetros y toda salida se escapa. Protección CSRF si la sesión va en cookie.
- **TLS** en toda comunicación que salga de la máquina, con el certificado verificado.
- **Secretos fuera del código y del repositorio.** Las cuentas y los datos de prueba no llegan a producción.
- **Errores:** el usuario ve un mensaje y un identificador, nunca trazas, SQL ni rutas.
- **Registro:** lo de `observabilidad.instructions.md` más los eventos de seguridad: acceso correcto y fallido, accesos denegados, cambios de rol y errores, cada uno con cuándo, dónde, quién y qué. Nunca contraseñas, tokens, identificadores de sesión ni datos sensibles.
- **Dependencias** sin vulnerabilidades críticas conocidas: la revisión es una orden que se propone y se ejecuta con autorización.

## Ataques que se cubren

Lista de ataques y exploits frecuentes (OWASP Top 10:2025 y ASVS). Cada uno tiene su defensa mínima y su caso hostil, que el Probador escribe y ejecuta. Una aplicación empresarial no cierra una fase con un ataque de esta lista sin defensa.

| Ataque | Defensa mínima | Caso hostil de prueba |
|---|---|---|
| **Acceso roto, IDOR** (A01): cambiar un identificador para ver datos ajenos; saltarse la URL o el rol | La autorización comprueba el dueño o el rol del dato en el servidor, en cada petición; los identificadores no sustituyen al permiso | Un usuario pide el pedido de otro usuario, o una ruta de administración sin el rol: 403 o 404 y queda en el registro |
| **Mala configuración** (A02): consola o Actuator abiertos, modo depuración, listado de directorios, cuentas por defecto, CORS con `*` | Configuración mínima por entorno, sin depuración en producción, CORS con orígenes concretos | Pedir las rutas de administración, de salud y de depuración sin sesión: cerradas |
| **Cadena de suministro** (A03): dependencia vulnerable o manipulada | Versiones fijadas, solo dependencias mantenidas, auditoría de vulnerabilidades como orden que se propone y se ejecuta con autorización | La auditoría de dependencias sin vulnerabilidades críticas abiertas |
| **Criptografía débil** (A04): contraseñas con hash rápido, TLS sin verificar, claves en el código | Lo de «Lo que no puede faltar»; nada de algoritmos propios | La búsqueda de secretos y de `verify=False` sin hallazgos |
| **Inyección** (A05): SQL, órdenes del sistema, LDAP, plantillas, expresiones, XSS, cabeceras, registro | Parámetros siempre; ninguna entrada llega a un intérprete (SQL, shell, `eval`, plantilla, expresión) concatenada; salida escapada; saltos de línea saneados en el registro | Comillas, `' OR '1'='1`, `; ls`, `${7*7}`, `<script>` y `\r\n` en cada entrada del inventario: se tratan como texto y no cambian el comportamiento |
| **Diseño inseguro** (A06): reglas de negocio saltables, flujos sin límite | Las reglas de negocio se comprueban en el servidor; los pasos de un flujo no se pueden saltar ni repetir | Repetir una operación (doble envío) o llamar al último paso sin pasar por los anteriores |
| **Fallos de autenticación** (A07): fuerza bruta, relleno de credenciales, sesión que no caduca, sesión fijada | Limitación de intentos, sesión nueva al iniciar sesión, caducidad, mensaje igual para usuario y contraseña incorrectos | 21 intentos fallidos seguidos: la cuenta o el origen quedan limitados; reutilizar una sesión cerrada: rechazada |
| **Integridad de software y datos** (A08): deserialización insegura, actualizaciones sin firma, asignación masiva | No se deserializan datos ajenos con mecanismos que ejecutan código; los DTO de entrada solo traen los campos permitidos | Enviar un campo que no debe poder cambiarse (`rol`, `admin`, `precio`): se ignora o se rechaza |
| **Registro y alertas** (A09): ataques sin rastro o con datos sensibles en el log | Lo de «Registro» en L1; alerta ante ráfagas de fallos | Provocar un acceso denegado y un error: ambos en el registro, sin secretos |
| **Condiciones excepcionales** (A10): errores mal tratados que abren o cuelgan la aplicación | Un error nunca deja pasar (falla cerrado); toda llamada externa con tiempo límite; excepciones registradas y sin traza al usuario | Apagar una dependencia o enviar un dato imposible: error controlado con identificador, sin traza ni acceso concedido |
| **Falsificación de petición** (CSRF, SSRF, redirección abierta) | CSRF con sesión por cookie; una URL que llega de fuera solo se pide o se sigue si está en una lista permitida | Enviar un formulario sin el token; pedir una URL interna (`http://localhost`, `169.254.169.254`) o una redirección a otro dominio: rechazadas |
| **Archivos y rutas** (path traversal, subida maliciosa, XXE, zip slip) | Rutas resueltas dentro de la carpeta permitida; tipos y tamaños limitados y validados por contenido; XML sin entidades externas | `../../etc/passwd`, un `.jsp` renombrado como imagen, un XML con entidad externa, un zip con `../`: rechazados |
| **Denegación de servicio y abuso** | **Limitación de invocaciones** por usuario y origen (respuesta 429 con `Retry-After`), más estrictas en el acceso y en lo caro; tamaño máximo de petición y de archivo; paginación con máximo; tiempos límite; expresiones regulares sin retroceso catastrófico; sin consultas sin acotar | Superar el límite de peticiones y de intentos: 429; un cuerpo mayor del máximo: 413; pedir una página de 100.000 filas: se recorta al máximo |
| **Exposición de datos y cabeceras** | Respuestas con solo los campos necesarios; cabeceras de seguridad activas; caché prohibida para datos privados | Un listado no trae campos internos; la respuesta lleva `Cache-Control: no-store` en lo privado |

- **Los números de la limitación salen del cuestionario** (área «Límites y abuso») y se escriben en el SEG-n con su valor y su unidad. Sin número no hay requisito verificable.
- **Dónde se aplica.** Si hay proxy inverso, balanceador o pasarela, la limitación general va allí; la del acceso y la de lo caro, también en la aplicación, porque el proxy no sabe quién es el usuario ni qué cuesta cada operación.
- **Contra los exploits conocidos:** dependencias al día dentro de la línea mantenida y revisión de vulnerabilidades en cada fase entregable. Una vulnerabilidad crítica conocida sin corregir bloquea el cierre salvo decisión escrita del usuario.

## Cómo se cumple en cada tecnología

### Java con Spring Boot

- Sin `spring-boot-starter-security` no hay aplicación con usuarios: la dependencia entra en la primera tarea. Para acceso corporativo, el starter de cliente o de servidor de recursos OAuth2 con los nombres de Boot 4 (comprobar en la documentación, ver `java-spring.instructions.md`).
- Un bean `SecurityFilterChain` que termina en `anyRequest().authenticated()`. Lo público se lista antes, con su motivo.
- Contraseñas con un `PasswordEncoder` delegante (`PasswordEncoderFactories.createDelegatingPasswordEncoder()`). Nunca `NoOpPasswordEncoder`.
- CSRF activo con sesión por cookie. Solo se desactiva en una API sin estado con token, y el porqué queda escrito.
- Autorización también en los servicios (`@EnableMethodSecurity` y `@PreAuthorize`), no solo por URL.
- Cookie y caducidad de sesión en la configuración de Boot (`server.servlet.session.cookie.*` y `server.servlet.session.timeout`).
- Las cabeceras de seguridad por defecto de Spring Security se dejan activas; desactivar una se justifica.
- Pruebas 401 y 403 con `spring-security-test`.
- **Inyección:** Spring Data con consultas derivadas o `@Query` con parámetros con nombre, `JdbcClient` con parámetros; nunca `+` ni `String.format` en una consulta. Sin `Runtime.exec` ni `ProcessBuilder` con datos externos. Sin SpEL, plantillas ni expresiones construidas con entradas.
- **Entradas y asignación masiva:** DTO con Bean Validation y solo los campos permitidos; nunca la entidad como cuerpo. Sin `ObjectInputStream` sobre datos ajenos. Analizadores XML con las entidades externas y los DOCTYPE desactivados.
- **Límites:** Spring no trae limitación de invocaciones: se usa Bucket4j o la que decida el Ingeniero de diseño (o el proxy), con dependencia autorizada. Tamaño máximo con las propiedades de Boot (`spring.servlet.multipart.max-file-size`, `max-request-size`) y paginación con `Pageable` y un máximo escrito. `RestClient` y el resto de llamadas salientes con destino validado contra una lista permitida (SSRF).
- **CORS:** orígenes concretos; nunca `*` con credenciales. Actuator: solo los endpoints necesarios y protegidos.

### Python

- `python-seguridad.instructions.md` sigue vigente para entradas, SQL, archivos, criptografía y red.
- La autenticación y la sesión son las del framework o las de una librería mantenida; no se escribe una propia. Django ya trae autenticación, CSRF y contraseñas con hash. En FastAPI o Flask, una dependencia o decorador global exige autenticación y solo lo público se exceptúa.
- Cookies `Secure`, `HttpOnly` y `SameSite`; los secretos, de variables de entorno o de un almacén, nunca del código.
- Pruebas 401 y 403 para cada rol.
- **Inyección y exploits:** `eval`, `exec`, `pickle` y `yaml.load` sobre datos ajenos, nunca; consultas con parámetros del controlador o del ORM, no con f-strings; `subprocess` con lista de argumentos. Los cuerpos de entrada, con un modelo validado (Pydantic o formularios de Django) que rechaza los campos que sobran.
- **Límites:** limitación de invocaciones con una librería mantenida del framework (por ejemplo `slowapi` en FastAPI, `Flask-Limiter` en Flask, la limitación de DRF o `django-ratelimit` en Django; comprobar que siguen mantenidas) o en el proxy; tamaño máximo de cuerpo y de archivo; paginación con máximo; todas las llamadas salientes con tiempo límite y destino validado.

### Oracle (PL/SQL, APEX, ORDS)

- **PL/SQL:** variables de enlace. SQL dinámico solo con `DBMS_ASSERT` para los identificadores. La aplicación se conecta con un usuario de mínimo privilegio, distinto del propietario del esquema. Derechos del definidor o del invocador (`AUTHID`) se eligen a propósito y se dejan escritos.
- **APEX 26.1:** esquema de autenticación del proyecto (el corporativo si existe); sin «Open Door Credentials» ni acceso sin autenticación fuera de desarrollo. Esquemas de autorización por rol en páginas, regiones y procesos. Duración máxima e inactividad de sesión y «Embed in Frames» en los atributos de seguridad de la aplicación. **Funciones de IA** (agentes de IA, sus herramientas e informes en lenguaje natural): solo con un SEG-n que diga qué servicio de IA se usa, qué datos le llegan y quién puede usarlas; cada herramienta comprueba la autorización en el paquete y el agente de IA no tiene más permisos que el usuario. El resto, en `oracle-apex.instructions.md`.
- **ORDS:** ningún módulo publicado sin privilegio y rol (`ORDS.DEFINE_PRIVILEGE`); OAuth2 para otros sistemas; solo HTTPS. Ver `oracle-ords.instructions.md`.
- **Inyección:** en APEX, variables de enlace y nunca `&ITEM.` en una consulta; en PL/SQL, `DBMS_ASSERT` y enlace en el SQL dinámico (`EXECUTE IMMEDIATE ... USING`); el escape de salida de APEX, activo. Los parámetros de ORDS llegan enlazados, no concatenados.
- **Límites y abuso:** APEX y ORDS no se deben dar por protegidos contra ráfagas: la limitación de invocaciones y de intentos de acceso va en el proxy inverso o el WAF que declare el proyecto (se comprueba y se deja escrito en el SEG-n); en la base de datos, perfiles de recursos y límites de sesión para el usuario de la aplicación, y paginación con máximo en toda consulta de ORDS.
- **Archivos:** en APEX, los tipos y el tamaño de los archivos subidos se validan por contenido y el tamaño máximo se fija en la aplicación.

### Power Automate (flujos en la nube)

Detalle y razones en `power-automate.instructions.md`.

- **Autenticación y autorización:** el flujo se ejecuta con una cuenta de servicio y conexiones por referencia de conexión; no hay credenciales ni tokens escritos en la definición. Quién puede ver, editar y lanzar el flujo es un requisito: se comparte con grupos y su propietario no es una cuenta personal que pueda desaparecer.
- **Disparador HTTP:** un flujo que otros llaman es un servicio. Declara quién puede llamarlo, valida la entrada (tipo, tamaño, formato) y no devuelve más de lo necesario; se prueba con las entradas hostiles.
- **Secretos y datos:** los secretos vienen de un almacén de secretos o de una variable de entorno de tipo secreto, y las acciones que los manejan, y las que reciben datos personales, marcan entradas y salidas seguras. El historial de ejecuciones es un registro y no debe contener datos sensibles.
- **Inyección:** los textos externos no se concatenan en filtros OData, FetchXML o SQL: se escapan o se validan antes. El contenido de campos y adjuntos se trata como hostil.
- **Límites y abuso:** el flujo no hace más llamadas de las necesarias, los bucles declaran concurrencia y límite, el disparador por recurrencia tiene un intervalo razonable y el ámbito de fallo contempla los errores de saturación. Un flujo que otros llaman declara su propia limitación de invocaciones, o el proxy o la puerta de enlace que lo protege.
- **Destinos:** las llamadas HTTP van por `https`, con autenticación y a una lista cerrada de destinos conocidos; no se llama a una dirección que viene de un dato externo.
- **Registro y auditoría:** el flujo anota quién lo lanzó, qué hizo y el resultado en un lugar que no sea el propio historial de ejecuciones, si el análisis lo exige.
- **Se comprueba con** `tools/check_flujo.py` (credenciales escritas, direcciones de un entorno, ramas de error, HTTP inseguro) y con el guion de pruebas manuales del Probador, que incluye los casos hostiles.

## Qué se comprueba al cerrar cada fase

1. **Prueba de humo.** El Probador arranca la aplicación como la arrancaría el usuario, recorre cada ruta o pantalla del análisis (el home incluido), con el login real si lo hay, y comprueba que responde: ni error 5xx ni pantalla en blanco. Una fase con la aplicación rota no se cierra.
2. **Casos SEG-n de la fase:** sin sesión, 401; sin el rol, 403; un error con mensaje e identificador y sin traza; los eventos de seguridad en el registro. Y los **casos hostiles de la tabla «Ataques que se cubren»** que toquen lo construido en la fase: inyecciones en cada entrada del inventario, acceso a datos ajenos, exceso de invocaciones (429), cuerpos y archivos por encima del máximo (413) y los intentos de acceso fallidos seguidos.
3. **`tools/check_seguridad_codigo.py`:** revisa el código y avisa de lo que se puede ver sin ejecutar (controladores sin Spring Security, contraseñas en el código, secretos en los logs, `System.out`, `verify=False`…). No sustituye a la revisión del Cuestionador.
4. En una fase entregable, el Cuestionador verifica además que cada SEG-n del análisis tiene tarea y prueba.
