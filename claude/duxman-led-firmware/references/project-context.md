# Contexto del proyecto DUXMAN-LED-FIRMWARE-PLATFORMIO

Instantánea tomada del repositorio en versión `1.0.0-beta1` (2026-11-08). Si el código real
difiere, manda el código real.

## Objetivo

Controlador LED modular para ESP32 con efectos visuales y audio-reactivos, API REST/Serial
idéntica (`/api/v1/`), UI web embebida (LittleFS `data/ui` con fallback embebido) y
sincronización multi-nodo.

Repos relacionados: Android App (`DUXMAN-LED-ANDROID-APP`), Mockup Python
(`DUXMAN-LED-MOCKUP-PYTHON`), monorepo histórico `DUXMAN-LED-NEXT` (deprecado).
Cambios en la API o el esquema de configuración afectan a la app y al mockup.

## Stack

ESP32 + Arduino (platform `espressif32@6.9.0`), FreeRTOS (tareas separadas control/render),
LittleFS, ArduinoJson v7, NeoPixelBus (backend preferente, `DUX_LED_BACKEND=1`), FastLED
(alternativo por entorno), particiones `huge_app.csv`, monitor 115200 con filtro `log2file`.

## Estructura

```
platformio.ini            src_dir=firmware/src, include_dir=firmware/include, test_dir=firmware/test
firmware/src/main.cpp
firmware/src/api/         ApiService (HTTP /api/v1 + puente Serial, OpenAPI embebido)
firmware/src/core/        BuildProfile, ColorUtils, Config, CoreState, HardwareInfo,
                          PaletteRegistry, ReleaseInfo
firmware/src/drivers/     LedDriver (base), LedDriverNeoPixelBus, LedDriverFastLed,
                          LedDriverDigital, CurrentLedDriver.h
firmware/src/effects/     EffectEngine, EffectManager, EffectRegistry, EffectCanvas1D,
                          visual-only/*, audio-reactive/*
firmware/src/services/    Audio, EffectPersistence, Language, PersistenceScheduler, Profile,
                          RenderMetrics, Storage, Sync, UserPalette, VoltageOptimizer,
                          Watchdog, Wifi
firmware/src/i18n/        i18n_en.json, i18n_es.json
firmware/config/release-info.json
data/ui/                  UI servida desde LittleFS
web/                      portal/wiki embebida
monitor/                  filtros del monitor serie
tools/                    flash.ps1, test-api.py/.ps1, wiki-sync.ps1, wiki-check-drift.ps1
doc/                      MEMORIA_PROYECTO.md, RELEASE_CHECKLIST.md, CORE_FULL_*.md,
                          IMPLEMENTACION_EFECTOS_WLED_ROADMAP.md, postman/, wiki/ (espejo local)
graphify-out/             GRAPH_REPORT.md, graph.json, graph.html
.github/                  agents/, instructions/, scripts/update_headers.py, workflows/
```

## Pilares de arquitectura

- `CoreState`: estado central de runtime; valida tipos, rangos, catálogos de efectos/paletas,
  transiciones y colores antes de mutar.
- `StorageService` + `PersistenceSchedulerService`: persistencia en LittleFS con guardado diferido.
- `EffectManager` / `EffectRegistry`: selección y render de efectos (nuevo efecto = clase en
  `visual-only/` o `audio-reactive/` + registro).
- `SyncService`: DDP (LedFx), E1.31/sACN, `cluster_sync` (server/client, reloj de fase, groupMask).
  En modo client con fuente viva se suspenden audio y efectos locales.
- `ApiService`: respuestas de mutación normalizadas con `ok`, `updated` y códigos de error
  previsibles (`invalid_parameter`…), manteniendo campos legacy.
- Perfiles GPIO: integrados (read-only) + hasta 8 de usuario; hasta 4 salidas LED por perfil.

## Entornos PlatformIO

| Entorno | Placa | `DUX_LED_PIN` por defecto | Notas |
|---|---|---|---|
| `esp32c3supermini` | esp32-c3-devkitm-1 | 8 | USB CDC on boot; GPIO8 es strapping y LED integrado en muchas Super Mini |
| `esp32dev` (default) | esp32dev | 5 | GPIO5 es strapping (debe estar alto en arranque) |
| `esp32s3` | esp32-s3-devkitc-1 | 48 | GPIO48 suele ser el RGB integrado |
| `*_neopixelbus` / `*_fastled` | variantes de backend | | |

`build_flags` comunes: `DUX_LED_BACKEND`, `DUX_PROFILE_NAME`, `DUX_LED_PIN`, `DUX_LED_COUNT`,
`DUX_FW_VERSION`, `DUX_FW_DATE`, `DUX_FW_BRANCH` (se repiten por entorno: actualizar todos).

## Versionado y release

- Formato de versión: `X.Y.Z-beta[N]`; tag `vX.Y.Z-...`; cabecera CHANGELOG `## [X.Y.Z-beta] - AAAA-MM-DD`
  (Keep a Changelog: Added / Changed / Fixed).
- En cada commit/release: incrementar versión y fecha en `platformio.ini` (todos los entornos),
  `firmware/config/release-info.json` (`version`, `buildDate`), `README.md`, `CHANGELOG.md`.
- Para no editar esos sitios a mano: `python tools/version.py` (con los sitios declarados en `.agentes/version.json`; estándar genérico de `proceso-comun`) muestra el cambio (simulación) y
  `--write` lo aplica en todos a la vez; `--check` comprueba en CI que coinciden. El CHANGELOG no lo
  escribe: avisa si falta la entrada.
- `.github/scripts/update_headers.py` regenera la cabecera de licencia/versión de los fuentes
  (`duxman-led next - v<version>`, Apache 2.0, ruta, último commit).
- CI `firmware-build-release.yml` compila `esp32c3supermini`, `esp32dev`, `esp32s3` y publica
  3 zips + `SHA256SUMS.txt`. Hay checks de changelog y de drift de la wiki.
- PR: plantilla con tipo de cambio, validación (compila, pruebas, CHANGELOG) y checklist wiki
  (`tools/wiki-check-drift.ps1`).

## Validación disponible

- `pio run -e <env>` / `-t upload` / `-t uploadfs` / `pio device monitor`
- `python tools/test-api.py` (o `.ps1`): suite end-to-end de la API, log en `log/test-api-*.log`
- Colección Postman `doc/postman/DUXMAN-LED-API-F1.postman_collection.json`
- Telemetría serial `[hb] alive ms=... heap=... fps=... avgUs=...` con `debugEnabled=true`
- Endpoints de depuración `/api/v1/marcalog` y `/api/v1/debug/log`

## Riesgos conocidos

Límites de memoria en endpoints con payload grande, dependencia de hardware para validar
timing/render, diferencias entre perfiles C3/ESP32/S3.

## Memoria de decisiones

En este proyecto la memoria de decisiones es `doc/MEMORIA_PROYECTO.md`. Los documentos de tareas van en `doc/tareas/`.
