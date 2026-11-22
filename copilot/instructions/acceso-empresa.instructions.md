---
name: "Autenticación, autorización mínima y aislamiento de datos en la empresa"
description: "Use ONLY when the user explicitly asks for the company access rules (the analysis header says «Acceso de empresa: sí», or the PoC sheet does), when analysing, designing, building or testing an enterprise application of the company (Cencora) with users or data: autenticación con Entra ID a través de SAP API Management (SSO), validación del token en la pasarela y en el servidor, autorización de mínimo privilegio, y aislamiento de los datos por cliente y sección a partir de las tablas internas de permisos (un usuario puede ver varios clientes o solo algunas secciones de cada uno). Casos hostiles de aislamiento y qué comprueba tools/check_seguridad_codigo.py. Amplía seguridad-minimos.instructions.md. Nunca se activa por defecto."
---

# Autenticación, autorización mínima y aislamiento de datos en la empresa

Decidido por el usuario el 2026-11-22. En la empresa la autenticación es **SSO con SAP API Management (APIM)**, normalmente con **Microsoft Entra ID** como proveedor de identidad. La autorización sigue el **mínimo privilegio**: cuanto menos, mejor. Además hay datos clasificados por cliente: **el mismo dato lo puede ver un usuario para un cliente y no para otro**, y quién ve qué se define en **tablas internas de permisos** (varios clientes por usuario, o solo algunas secciones de algunos clientes).

Esta instrucción **amplía** `seguridad-minimos.instructions.md` y no la sustituye. Donde la guía interna de la empresa sobre APIM y Entra ID diga otra cosa, manda la guía interna. El Ingeniero de diseño la cita con su fecha en «Plataformas y versiones» cuando el usuario la aporte. Mientras no esté, las referencias son la documentación oficial de SAP (help.sap.com, developers.sap.com: políticas de seguridad de API Management y *principal propagation*) y de Microsoft (learn.microsoft.com: tokens de acceso de Entra ID). Se consultan, no se citan de memoria.

## Cuándo se activa: solo bajo petición

- **Solo si el usuario lo pide expresamente** («con acceso de empresa», «aplica acceso-empresa», «con aislamiento por cliente» o similar). Nadie la activa por su cuenta: ni el Analista porque el proyecto parezca de la empresa, ni el Ingeniero de diseño porque vea datos de clientes. Como mucho, el Analista pregunta una vez si se activa cuando haya datos por cliente, y sin la respuesta del usuario no se activa.
- **Queda escrita** en la cabecera del análisis con la línea `- **Acceso de empresa:** sí` (y en la ficha de una PoC, con `- Acceso de empresa: sí`). Sin esa línea, o con «no», esta instrucción no se lee ni se aplica: ni preguntas extra, ni área de aislamiento, ni casos hostiles de este archivo. Rige solo `seguridad-minimos.instructions.md`.
- **Activada**, aplica a todo lo del proyecto con usuarios, datos o servicios: web, API, procesos por lotes, Oracle (PL/SQL, APEX, ORDS), Power Automate y páginas HTML que leen datos. No aplica a firmware.
- **Desactivarla** también la decide el usuario, y queda en la memoria de decisiones.

## 1. Autenticación: Entra ID a través de SAP APIM

La cadena es siempre la misma, y la arquitectura la dibuja:

```
usuario ─(SSO Entra ID: OIDC, código con PKCE)→ aplicación
aplicación u otro sistema ─(token de acceso)→ SAP APIM ─(token validado, identidad propagada)→ servicio
```

- **Ningún servicio se expone sin pasar por APIM.** El servicio solo acepta tráfico de APIM, con TLS mutuo o con una lista de orígenes permitidos (política *Access Control* en APIM y cortafuegos en el servicio). Una llamada directa al servicio se rechaza.
- **APIM valida el token como primera política del PreFlow** (política OAuth v2.0 o de JWT, según la guía interna): firma con las claves publicadas de Entra ID, emisor del tenant de la empresa, audiencia de esa API, caducidad y *scopes* o *roles* de la operación. Un token que no pasa devuelve 401 y no llega al servicio.
- **El servicio vuelve a validar el token** (defensa en profundidad): firma, emisor, audiencia, caducidad y tenant. No se fía de una cabecera que diga quién es el usuario, porque una cabecera la puede escribir cualquiera.
- **Identidad del usuario, no cuenta compartida.** Lo que hace un usuario viaja con su identidad hasta el servicio (*principal propagation*; en SAP, con el flujo OAuth 2.0 SAML Bearer Assertion cuando el destino es un sistema SAP). Una cuenta técnica solo vale para un proceso sin usuario. Esa cuenta tiene un ámbito declarado y mínimo, y una por integración.
- **La identidad sale de la reclamación inmutable del token** (`oid` y `tid` en Entra ID), no del nombre ni del correo, que pueden cambiar o repetirse. Las tablas de permisos se enlazan con esa identidad.
- **Una clave de API identifica a la aplicación, no al usuario.** Sola, no vale para datos de usuario. Si APIM la pide, va además del token.
- **Secretos** (secretos de cliente, certificados, credenciales del destino) en el almacén de APIM (*Key Value Map* cifrado) o en el almacén de secretos del proyecto, nunca en el código, en la definición del proxy ni en el repositorio.
- **En el navegador**, la sesión la gestiona la plataforma. Los tokens no se guardan en `localStorage`, `sessionStorage` ni `IndexedDB` (ver `frontend-seguridad.instructions.md`).

## 2. Autorización: mínimo privilegio

- **Denegar por defecto.** Un usuario sin permisos no ve nada, nunca «todo». Una operación sin regla escrita está prohibida.
- **Permisos por acción**, no por pantalla: leer, crear, modificar, borrar, exportar y administrar se conceden por separado. Exportar y ver en bloque son permisos propios, porque sacan muchos datos de una vez.
- **Lo justo en cada capa.** *Scopes* y roles de Entra ID solo los que la aplicación usa. En APIM, un producto y una aplicación por consumidor, con solo las API que necesita. En la base de datos, un usuario de aplicación con los `GRANT` mínimos, distinto del propietario del esquema, y nunca `GRANT ... TO PUBLIC`. Y en los flujos, conexiones con la cuenta de servicio mínima.
- **Sin comodines.** Un permiso «todos los clientes» o «todas las secciones» es un rol propio y explícito, que se asigna con nombre y queda en el registro. Nunca es el valor por defecto ni lo que pasa cuando falta un dato.
- **Administrar los permisos es un rol aparte.** Quien administra los permisos no hereda acceso a los datos, y quien trabaja con los datos no se concede permisos a sí mismo. Las tablas de permisos se auditan (quién cambió qué y cuándo).
- **Se comprueba en el servidor, en cada petición**, en el servicio y en la capa de datos. Ocultar un botón o un menú es usabilidad, no seguridad.

## 3. Aislamiento de los datos por cliente y sección

### El modelo

- **Ámbito** = la combinación (cliente, sección). Un usuario tiene un conjunto de ámbitos: varios clientes, todas las secciones de un cliente o solo algunas. Una fila con sección vacía significa «todas las secciones de ese cliente» solo si el análisis lo dice así.
- **Los ámbitos salen de las tablas internas de permisos**, consultadas con la identidad del token. Nunca salen de un parámetro, una cabecera, una cookie ni un campo que mande el cliente.
- **Un parámetro de cliente o de sección solo filtra dentro de los ámbitos del usuario.** El servidor cruza lo pedido con lo permitido. Un parámetro que pide un ámbito ajeno no amplía nada: el listado sale vacío y queda un evento en el registro.
- **Cada dato clasificado lleva su cliente y su sección** como columnas obligatorias, `NOT NULL`. Un dato sin ámbito es un error de diseño, no un dato público.
- **Un solo componente resuelve los ámbitos** (servicio, paquete PL/SQL o módulo), con pruebas propias. Si guarda los ámbitos en caché, es por usuario, con caducidad corta. El plazo en que un cambio de permisos tiene efecto es un requisito con número (sale del cuestionario).

### Dónde se aplica

- **En la capa de datos, siempre**, no solo en el controlador. Si el filtro depende de que cada consulta se acuerde, alguna lo olvidará.
  - **Oracle:** *Virtual Private Database* (`DBMS_RLS`) con un contexto de aplicación que fija el paquete de ámbitos al iniciar la sesión (en APEX, en el proceso posterior a la autenticación; en ORDS, antes de cada manejador). El usuario de la aplicación **no** tiene `EXEMPT ACCESS POLICY`. Si no se usa VPD, el Ingeniero de diseño lo justifica, y todo acceso va por vistas o paquetes que filtran por ámbito.
  - **Java (Spring Data):** los repositorios de datos clasificados reciben el ámbito como argumento obligatorio, o aplican un filtro global (por ejemplo `@Filter` de Hibernate o una `Specification` común) activado desde la seguridad. No hay un `findAll()` ni un `findById()` sin ámbito sobre una tabla clasificada.
  - **Python:** la consulta base del ORM o del DAO incluye el ámbito siempre. Cualquier acceso que no lo incluya se marca y se justifica.
  - **APEX:** además de lo anterior, esquemas de autorización por acción en páginas, regiones, botones y procesos, y protección del estado de sesión. Los elementos ocultos no son seguridad.
  - **Power Automate:** el flujo lee con una conexión de ámbito mínimo y filtra por el ámbito de quien lo lanza. Si no se puede saber quién lo lanzó, el flujo no maneja datos clasificados.
  - **HTML con datos (SharePoint, JSON):** el JSON publicado solo contiene lo que puede ver todo el que tiene acceso a esa página. Si hay audiencias con ámbitos distintos, son JSON y permisos de SharePoint distintos: **no** se filtra en el navegador, porque lo que llega al navegador ya se ha entregado.
- **Todo lo que saca datos respeta el ámbito:** listados, detalle, búsquedas, autocompletados, totales y recuentos, gráficos, exportaciones, informes, adjuntos, notificaciones, correos, mensajes de error («no existe» frente a «no tienes permiso» no debe revelar que el dato existe en otro cliente), registros, cachés y funciones de IA (un agente de IA no ve más que el usuario).
- **Escribir también.** Al crear o mover un dato, el ámbito de destino tiene que estar entre los del usuario. Un dato no se reasigna a otro cliente por un campo del formulario.
- **Cachés y colas** llevan el ámbito o el usuario en la clave. Una caché compartida entre usuarios con ámbitos distintos es una fuga.
- **Procesos por lotes y técnicos** declaran su ámbito (uno, varios o todos, con motivo escrito) y lo dejan en el registro.
- **Registro:** cada acceso denegado por ámbito es un evento de seguridad (quién, qué ámbito pidió, cuándo, desde dónde), sin los datos clasificados.

### Respuesta ante un ámbito ajeno

- **Recurso concreto de otro ámbito** (por identificador): **404**, igual que si no existiera, y evento en el registro.
- **Operación que el rol no permite** dentro de su ámbito: **403**.
- **Listado o búsqueda con un filtro de ámbito ajeno:** respuesta vacía y evento en el registro, sin error que confirme nada.

## 4. Cuestionario (se añade a la tanda de seguridad del Analista)

| Área | Pregunta | Propuesta |
|---|---|---|
| Autenticación | ¿SSO de la empresa con Entra ID a través de SAP APIM? ¿Qué API de APIM, qué audiencia y qué *scopes*? ¿Hay guía interna con fecha? | Entra ID a través de APIM; *scopes* por operación |
| Autorización | ¿Qué acciones hay (leer, crear, modificar, borrar, exportar, administrar) y qué rol tiene cada una? ¿Quién administra los permisos? | Una acción por permiso; administración aparte |
| **Aislamiento de datos** | ¿Los datos se clasifican por cliente, sección u otra división? ¿En qué tablas de permisos está quién ve qué y quién las mantiene? ¿Un usuario sin filas no ve nada? ¿En cuánto tiempo tiene efecto un cambio de permisos? ¿Hay procesos que vean todos los clientes? | Tablas internas de permisos por (cliente, sección); sin filas, nada; cambio efectivo en 15 minutos como máximo |

Con «Acceso de empresa: sí», el área **«Aislamiento de datos»** es la decimotercera fila SEG-n del análisis y `check_analisis.py` la exige. Sin esa línea, no se pide. Si de verdad no hay datos clasificados, la fila dice «No aplica» y su origen es el usuario.

El análisis incluye además una **matriz de permisos**: rol × acción × ámbito (cliente, sección), en la sección «Seguridad» o en un anexo que esta cita. Cada celda que concede algo tiene un caso de prueba.

## 5. Arquitectura

En «Errores, concurrencia y seguridad», el Ingeniero de diseño deja escrito:

1. La **cadena de autenticación**: proveedor de identidad, APIM (proxy, políticas en orden, dónde se valida el token), cómo se propaga la identidad y cómo se cierra el acceso directo al servicio.
2. El **modelo de autorización**: roles, *scopes*, acciones y quién administra.
3. El **aislamiento**: el componente que resuelve los ámbitos, en qué capa se filtra (VPD, filtro global, vistas), la caché y su caducidad, y cómo se aplica a exportaciones, informes y procesos técnicos.

Estas decisiones van por el carril **síncrono** de `decision_auto.py` (seguridad): las ratifica el usuario.

## 6. Casos hostiles que el Probador escribe y ejecuta

Con al menos dos usuarios de prueba: **A** con el cliente X entero y la sección S1 del cliente Y, y **B** solo con el cliente Z. Más un usuario **C** sin filas en las tablas de permisos.

| Caso | Esperado |
|---|---|
| A pide por identificador un dato del cliente Z | 404 y evento en el registro |
| A pide un dato de la sección S2 del cliente Y | 404 y evento en el registro |
| A lista sin filtro | Solo datos de X y de Y/S1 |
| A lista con `cliente=Z` (parámetro, cabecera o cuerpo) | Vacío y evento; nunca datos de Z |
| A busca, exporta, pide totales o un informe | Nada de Z ni de Y/S2, tampoco en los recuentos |
| A crea o mueve un dato al cliente Z | Rechazado (403) y sin cambios |
| C entra en la aplicación | No ve ningún dato |
| Se retira a A el cliente X | Deja de verlo en el plazo del SEG-n |
| A y después B piden la misma ruta (caché) | B no recibe nada de A |
| Token caducado, con firma alterada, de otra audiencia o de otro tenant | 401 en APIM y en el servicio |
| Llamada directa al servicio sin pasar por APIM | Rechazada |
| Cabecera inventada con otro usuario o cliente (`X-User`, `X-Cliente`) | Ignorada: manda el token |
| Una operación que el rol de A no tiene (por ejemplo, exportar) | 403 |

Los casos van al plan de pruebas de la fase que construye el acceso a los datos y se repiten en la regresión de cada fase entregable.

## 7. Qué comprueba `tools/check_seguridad_codigo.py --acceso-empresa`

Con la opción `--acceso-empresa` (solo si la instrucción está activada), lo que se ve sin ejecutar, como red de seguridad. No sustituye a los casos de arriba. El token decodificado sin comprobar la firma es un error siempre, con o sin la opción, porque es un fallo de seguridad básico:

- **Error:** `EXEMPT ACCESS POLICY` en el SQL (salta VPD). Y, siempre, un token decodificado sin comprobar la firma (`verify_signature: False`, algoritmo `none`, `parseUnsecuredClaims`, `parseClaimsJwt`).
- **Aviso:** un cliente, sección o *tenant* que llega de la petición (`@RequestParam`, `@PathVariable`, `@RequestHeader`, `request.args`, `query_params`…), y una cabecera de identidad inventada (`X-User`, `X-Cliente`, `X-Tenant`). En ambos casos, lo que llega solo puede filtrar dentro de los ámbitos del usuario. También avisa de un `GRANT ... TO PUBLIC`.
