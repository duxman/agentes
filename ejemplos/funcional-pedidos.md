# Documento funcional: consulta de pedidos para el equipo comercial

- **Estado:** verificado
- **Fecha:** 2026-11-18
- **Versión documentada:** 1.0.0
- **Fuentes:** análisis `analisis-empresarial-seguridad.md`; informe de pruebas de la fase 2
- **Cubre:** fases 1 y 2

## Para qué sirve

Hasta ahora, cuando un comercial quería saber en qué estado estaba un pedido de su cliente, tenía que pedírselo a administración. Esta aplicación le deja consultarlo él mismo, desde la intranet, y ver solo los pedidos de sus propios clientes.

## Qué hace y qué no hace

Permite buscar un pedido por su número y ver su estado. No permite crear, cambiar ni cancelar pedidos: eso sigue haciéndose en el sistema de ventas.

## Quién lo usa

- **El comercial** consulta los pedidos de los clientes de su cartera.
- **El responsable comercial** consulta los de todo su equipo y decide quién tiene acceso a la aplicación.

## Qué se puede hacer

**Consultar un pedido.** El comercial entra con su cuenta de la empresa, escribe el número de pedido (diez cifras) y ve el estado. Si el pedido es de un cliente que no está en su cartera, la aplicación responde como si no existiera, para no revelar que existe, y anota el intento. Si la sesión ha caducado, le pide entrar de nuevo.

**Dar acceso a un comercial.** El responsable elige a la persona en la lista de la empresa y le asigna el rol de comercial. Si la persona no está en el directorio de la empresa, la aplicación se lo dice y no hace nada más.

## Reglas de negocio explicadas

- **Un pedido es del comercial si su cliente está en su cartera el día de la consulta.** Ejemplo: el 1 de marzo un cliente pasa de la cartera de Ana a la de Luis. El 2 de marzo Ana ya no ve sus pedidos y Luis sí. Hace falta porque las carteras cambian y nadie debe ver datos de clientes que ya no atiende.

## Qué datos maneja

Lee los pedidos del sistema de ventas: número, cliente, estado y fechas. No guarda copias de los pedidos. Guarda por su cuenta un registro de accesos (quién consultó qué y cuándo) durante doce meses, porque administración necesita poder revisarlo.

## Quién puede hacer qué y cómo se protege

Solo entra personal de la empresa, desde la intranet o la VPN, con su cuenta corporativa; la aplicación no tiene contraseñas propias. Una sesión inactiva se cierra a los 15 minutos y ninguna dura más de 8 horas. Cada persona puede hacer 100 consultas por minuto; si se pasa, la aplicación le pide esperar. Tras 20 intentos de entrar fallidos en una hora desde el mismo sitio, bloquea ese origen un rato. Se registran los accesos, las consultas, los accesos denegados y los cambios de rol.

## Casos especiales y límites

Si el sistema de ventas no responde, la aplicación lo dice con un mensaje claro y un código para soporte, y no enseña datos antiguos. Un número de pedido que no tenga diez cifras se rechaza antes de buscarlo.

## Preguntas frecuentes

**¿Por qué no veo un pedido que sé que existe?** Porque su cliente no está ahora en tu cartera. Habla con tu responsable.

**¿Puedo consultar pedidos desde casa?** Solo si estás conectado a la VPN de la empresa.

## Limitaciones conocidas

La baja de una persona en el directorio puede tardar hasta un minuto en notarse en la aplicación.

## Glosario

| Término | Significado |
|---|---|
| Cartera | Conjunto de clientes que atiende un comercial |
| VPN | Conexión segura que permite usar la intranet desde fuera de la oficina |

## Trazabilidad

| Sección | Cubre | Casos de prueba |
|---|---|---|
| Qué se puede hacer | RF-1, RF-2, CU-1, CU-2 | PF-1 a PF-6 |
| Quién puede hacer qué y cómo se protege | SEG-2 a SEG-8, SEG-12 | PF-7 a PF-15 |

## Cambios

| Fecha | Cambio |
|---|---|
| 2026-11-18 | Primera versión, con las fases 1 y 2. |
