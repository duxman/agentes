# PoC · visor-pedidos

- Pregunta: ¿se puede pintar y filtrar una lista de pedidos en una página estática, sin servidor, con los datos embebidos como JSON?
- Éxito: la tabla carga los 4 pedidos, el filtro «uno» deja 2 y el texto «</script>» del pedido P-004 se ve como texto
- Caduca: 2026-12-21
- Datos: ficticios
- Seguridad: L1
- Tecnología: HTML+JSON
- Ayudantes: ninguno
- Estado: cerrada

## Archivos

- `poc-visor/index.html`
- `poc-visor/visor.js`

## Comprobación manual

Abre `poc-visor/index.html` en el navegador. Deben salir 4 filas y «4 de 4 pedidos». Escribe «uno» en el filtro: 2 filas. La fila P-004 muestra «Nota con </script> dentro» como texto.

## Resultado

Se cumple el criterio de éxito. El patrón (datos en `<script type="application/json">`, lógica en un `.js` aparte y pintado con `textContent`) pasa `check_frontend.py` sin errores y no necesita servidor.
- Decisión: repetir
