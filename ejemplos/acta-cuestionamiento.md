# Memoria de decisiones (extracto de ejemplo)

### Acta de cuestionamiento · 2026-11-18 · Guardar la sesión en la base de datos

Decisión cuestionada: guardar las sesiones de usuario en una tabla de la base de datos de ventas.
Problema que resuelve: que la sesión sobreviva al reinicio del servidor y se comparta entre dos instancias.
Mejor argumento a favor: la base de datos ya existe, tiene copia de seguridad y no añade una pieza nueva que mantener.
Porqués: dos instancias previstas (documentado en RNF-2); sin pieza nueva (razonado); la carga de sesiones es baja (supuesto).
Alternativas: A (la propuesta) · B sesiones en memoria con afinidad en el proxy · C almacén de sesiones aparte · no hacer nada (una sola instancia)

Intentos de refutación: apagar la base de datos y comprobar si se pierde el acceso a todos (sí, pasa: objeción 1); 200 usuarios con renovación de sesión en cada petición (la carga es asumible); cierre de sesión en una instancia y uso en otra (resiste: la fila se borra); sesión robada y reutilizada tras el cierre (resiste: la fila se invalida).

| # | Gravedad | Criterio | Objeción | Solución propuesta (coste · gana · pierde) | Qué la resolvería | Réplica | Estado | Decisión sobre la solución |
|---|---|---|---|---|---|---|---|---|
| 1 | Importante | Errores y fallo | Si la base de datos cae, nadie puede ni iniciar sesión, ni siquiera ver la página de error | Caché de sesiones válidas en memoria 60 s con la base de datos como respaldo (media jornada; mantiene el acceso en caídas cortas; la baja de una sesión tarda hasta 60 s) | Una prueba con la base de datos parada durante 30 s | Aceptada con 30 s | resuelta | adoptada con 30 s de caché |
| 2 | Menor | Simplicidad | La tabla guarda datos de más del usuario | Guardar solo el identificador de usuario y los roles (30 minutos; menos datos expuestos; un acceso más para el nombre) | Revisar las columnas de la tabla | — | abierta | |

Descartadas por falta de solución: ninguna.
Veredicto: se sostiene con condiciones (caché de 30 s en caídas; solo identificador y roles en la fila)
Sin verificar: la carga real con 200 usuarios; se medirá en la fase 2.
Verificación de cierre: pendiente
Decide: el usuario.
