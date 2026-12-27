---
name: vulnerabilidades
description: Consulta las vulnerabilidades (CVE) del proyecto, dice cuáles corregir y actualiza la tabla del panel en doc/seguridad/vulnerabilidades.md. Usar con /vulnerabilidades o cuando pidan revisar CVE o dependencias vulnerables.
---

# Vulnerabilidades

Se lanza sola, sin revisión ni orquestador. Criterio, fuentes y reglas de honestidad: `.claude/formatos/vulnerabilidades.md` (léelo).

**Entrada:** nada (todo el proyecto), un `CVE-AAAA-NNNNN` o un producto con fabricante y versión. Con un CVE o un producto concreto no hace falta el paso 1.

**Orden de consulta:**

| Para | Fuentes |
|---|---|
| Librerías | OSV (incluye los avisos de GitHub, GHSA) |
| Urgencia | CISA KEV (explotación confirmada) y EPSS (probabilidad) |
| Detalle y CVSS | NVD, cve.org e INCIBE-CERT (incibe-cert.es) |
| ¿Hay exploit público? | GitHub Advisories y Exploit-DB; solo saber si existe, no descargarlo ni ejecutarlo |

No se envía código ni el inventario a agregadores de terceros. **Sin chequeos activos** (escanear puertos, banners o plantillas; Shodan, Censys, crt.sh): solo si el usuario los pide, sobre activos que él indique como propios o autorizados, y primero se enseña qué se haría sin ejecutarlo.

1. Ejecuta:

       python tools/check_vulnerabilidades.py --escribir

2. Lo que la herramienta no lee, compruébalo a mano: lenguaje, framework, base de datos, firmware y SDK, `composer.lock` (`composer audit`), `cpanfile` y `platformio.ini`. Cada CVE sale de una fuente abierta ahora, con su enlace, nunca de memoria.
3. Añade a la tabla lo encontrado a mano: ID, gravedad, descripción, `abierta`, prioridad, columna Paquete **vacía** y el enlace en Nota. Sin el carácter `|` dentro de una celda.
4. Para descartar un aviso (no aplica o está mitigado): estado `descartada` y el motivo en Nota, solo si el usuario lo confirma. Una fila a mano se marca `corregida` cuando lo hayas comprobado.
5. Responde con lo que hay que corregir (AHORA, ANTES DE LIBERAR), lo que queda para planificar y lo no consultado o no comprobable. Por cada aviso: CVE, CVSS (de NVD), EPSS, si está en KEV, rango afectado, versión que corrige, mitigación y las fuentes con la fecha de consulta. Y un **veredicto**: `afectado`, `no afectado` (con la prueba), `versión fuera de rango` o `dato incompleto` (versión o producto ambiguo). Si la herramienta sale con 3, no digas «sin vulnerabilidades».

No subas dependencias ni toques código: se propone la versión y la aplica el programador si el usuario lo pide.
Si existe `tools/panel.py`, `python tools/panel.py` refresca el panel.
