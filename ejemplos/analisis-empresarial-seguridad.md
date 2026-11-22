# Análisis: consulta de pedidos para el equipo comercial

- **Petición de origen:** usuario, 2026-11-18, en conversación
- **Estado:** aprobado
- **Fecha:** 2026-11-18
- **Nivel de seguridad:** L2
- **Acceso de empresa:** sí

## Objetivo

Que el equipo comercial consulte el estado de los pedidos de sus clientes desde la intranet sin pedirlo a administración. Se sabrá que funciona cuando un comercial vea solo sus pedidos y los encuentre en menos de 3 clics.

## Actores

| ID | Actor | Qué hace con el sistema |
|---|---|---|
| AT-1 | Comercial | Consulta los pedidos de sus clientes |
| AT-2 | Responsable comercial | Consulta los pedidos de todo su equipo y gestiona quién tiene acceso |

## Casos de uso

| ID | Caso de uso | Actor | Flujo principal | Flujos alternativos y errores |
|---|---|---|---|---|
| CU-1 | Consultar un pedido | AT-1 | 1. Entra con su cuenta corporativa. 2. Busca por número de pedido. 3. Ve el estado. | El pedido es de otro comercial: no se muestra y se registra el intento. Sin sesión: se pide el acceso. |
| CU-2 | Dar acceso a un comercial | AT-2 | 1. Elige al usuario. 2. Le asigna el rol. | El usuario no existe en el directorio: se avisa. |

## Requisitos funcionales

| ID | Requisito | Criterio de aceptación | Prioridad | Origen |
|---|---|---|---|---|
| RF-1 | Un comercial ve el estado de un pedido propio. | Dado un pedido de su cartera, cuando lo busca por número, entonces ve su estado. | imprescindible | usuario |
| RF-2 | Un comercial no ve pedidos ajenos. | Dado un pedido de otra cartera, cuando lo busca, entonces no ve el pedido y recibe un mensaje neutro. | imprescindible | usuario |

## Reglas de negocio

| ID | Regla | Valor exacto y límite | Origen |
|---|---|---|---|
| RN-1 | Un pedido es propio si su cliente figura en la cartera del comercial. | Cartera vigente a la fecha de la consulta. | usuario |

## Entradas y datos

| ID | Dato | De dónde llega | Válido | Origen |
|---|---|---|---|---|
| DE-1 | Número de pedido | Formulario de búsqueda | 10 dígitos | usuario |

## Requisitos no funcionales

| ID | Atributo | Requisito medible | Origen |
|---|---|---|---|
| RNF-1 | Rendimiento | Respuesta de la búsqueda en menos de 2 s en el percentil 95 con 200 usuarios | usuario |

## Seguridad

| ID | Área | Decisión | Requisito verificable | Origen |
|---|---|---|---|---|
| SEG-1 | Nivel | L2 | La aplicación cumple los requisitos de ASVS 5.0 hasta el nivel 2. | usuario |
| SEG-2 | Usuarios y exposición | Empleados, solo desde la intranet y la VPN | Dada una petición desde fuera de la intranet y la VPN, cuando llega, entonces no obtiene respuesta. | usuario |
| SEG-3 | Autenticación | Acceso corporativo OIDC, sin contraseñas locales | Dado un usuario sin sesión, cuando pide cualquier ruta, entonces se le redirige al acceso corporativo. | usuario |
| SEG-4 | Autorización | Roles COMERCIAL y RESPONSABLE | Dado un COMERCIAL, cuando pide la gestión de accesos, entonces recibe 403 y queda registrado. | usuario |
| SEG-5 | Sesiones | 15 minutos de inactividad y 8 horas como máximo | Dada una sesión inactiva 15 minutos, cuando pide algo, entonces se le pide acceso de nuevo. | usuario |
| SEG-6 | Datos | Nombres y direcciones de clientes; sin datos de pago | Dado un acceso al detalle de un cliente, cuando se completa, entonces queda en el registro quién y cuándo. | usuario |
| SEG-7 | Secretos y configuración | Variables de entorno por entorno, sin secretos en el repositorio | Dado el repositorio, cuando se revisa, entonces no contiene credenciales. | usuario |
| SEG-8 | Registro y auditoría | Accesos, denegaciones y cambios de rol, conservados 12 meses | Dado un acceso denegado, cuando ocurre, entonces hay un evento con cuándo, dónde, quién y qué. | usuario |
| SEG-9 | Archivos | No hay subida ni descarga de archivos | Dada una petición con un archivo adjunto, cuando llega, entonces se rechaza. | usuario |
| SEG-10 | Integraciones | Lee los pedidos de la base de datos de ventas con un usuario de solo lectura | Dado el usuario de conexión, cuando intenta escribir, entonces la base de datos lo rechaza. | usuario |
| SEG-11 | Entornos y despliegue | Desarrollo, pruebas y producción separados; despliega el equipo de sistemas | Dada una cuenta de prueba, cuando se revisa producción, entonces no existe. | usuario |
| SEG-12 | Límites y abuso | Máximo 100 peticiones por minuto y usuario, 20 intentos de acceso fallidos por hora y origen, cuerpo de petición de 1 MB como máximo y 50 filas por página | Dadas 101 peticiones en un minuto de un mismo usuario, cuando llega la 101, entonces recibe 429 y queda registrado. | usuario |
| SEG-13 | Aislamiento de datos | Cada COMERCIAL ve solo los clientes y secciones que le asigna la tabla de permisos; sin filas, nada; un cambio tiene efecto en 15 minutos como máximo | Dado un COMERCIAL con el cliente X, cuando pide un pedido del cliente Z por su identificador, entonces recibe 404 y queda registrado. | usuario |

## Restricciones

| ID | Restricción | Origen |
|---|---|---|
| RS-1 | Java con Spring Boot y base de datos Oracle existente | usuario |

## Fuera de alcance

Alta o modificación de pedidos.

## Preguntas abiertas

| ID | Pregunta | Bloquea |
|---|---|---|

## Supuestos

| ID | Supuesto | Confirmado |
|---|---|---|

## Glosario

## Cambios
