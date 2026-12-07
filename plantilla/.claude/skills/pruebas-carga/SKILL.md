---
name: pruebas-carga
description: Pruebas de carga y de API con JMeter, Locust o Postman. Usar para medir rendimiento o generar colecciones desde OpenAPI.
---

# Pruebas de carga

Solo contra local o un entorno de pruebas. Nunca producción ni sistemas ajenos.

**Con especificación OpenAPI:**

    python tools/generar_pruebas_api.py http://localhost:8000/openapi.json --solo-lectura

Genera en `pruebas/api/` una colección de Postman y un plan de JMeter. Revisa los valores de ejemplo. Solo comprueba códigos de respuesta: añade a mano las comprobaciones de contenido y las llamadas encadenadas. Sin `--solo-lectura` también crea y borra datos.

    jmeter -n -t pruebas/api/plan-carga.jmx -Jusuarios=20 -Jrampa=30 -Jvueltas=10 -l resultados.jtl

**Sin JMeter:** Locust, instalado en `.venv` (`pip install locust`, y dilo), con el escenario en `pruebas/carga/locustfile.py`:

    locust -f pruebas/carga/locustfile.py --headless -u 20 -r 2 -t 2m --host http://localhost:8000

**Cómo medir**
- Primero un usuario, para ver que el escenario funciona; después la carga objetivo.
- Datos y volumen parecidos a los reales: con una tabla vacía todo va rápido.
- Anota máquina, versión, usuarios y duración junto a las cifras, en `doc/pruebas/carga-<fecha>.md`.
