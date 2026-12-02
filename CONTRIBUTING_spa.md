# Contribuir a GitHub Actions Monitor

## Pila tecnológica
- **Lenguaje**: Python 3.11 o superior; el núcleo no necesita paquetes (la vista de terminal, `bin/tui.py`, usa Rich, que es opcional; las pruebas omiten lo que lo necesita si falta).
- **Interfaz**: una página web local (`monitor/assets/static/actions_monitor.html`) servida en `127.0.0.1`, más herramientas de línea de comandos.
- **Fuente de datos**: el cliente oficial de línea de comandos de GitHub, `gh` (llamadas de solo lectura por defecto).

## Pautas
1. **Primero las pruebas**: `python -m unittest discover -s monitor/tests` debe pasar antes de un pull request. Sin conexión: las pruebas nunca llaman a GitHub. Para probar los servicios reales a mano, usa `python tools/manual_check_live.py`.
2. **Ocho idiomas**: todo texto que lea un usuario vive en `monitor/assets/locales/<lang>.json` para en, es, de, fr, it, ja, zh y pt (portugués europeo). Una clave nueva va a los ocho ficheros; las pruebas comprueban que tengan las mismas claves.
3. **Sin secretos**: por defecto el monitor no guarda ningún token (se lo pide a `gh`); el único token opcional vive solo en el almacén seguro del sistema (`secretstore.py`). No añadas código que lea, imprima, registre o escriba credenciales en ningún otro sitio, y no subas nunca un `actions_monitor.json` real.
4. **Seguro por defecto**: todo lo que escribe en GitHub, ejecuta un programa, abre un puerto de red o envía datos fuera está apagado por defecto, tiene su propio interruptor en Ajustes > Avanzado, pide una confirmación propia y escucha en `127.0.0.1` salvo que el modo red esté activo. Una función así trae pruebas que demuestran que se niega sin el interruptor, sin la confirmación y sin el token, y que nada se filtra a un registro.
5. **Pasos pequeños**: un cambio por pull request, con la línea correspondiente en `CHANGELOG.md`.
6. **Imágenes**: edita `docs/architecture.json` o `docs/structure.json` y ejecuta `python tools/make_architecture.py` / `python tools/make_structure.py`; nunca edites el SVG a mano.
7. **Registro de cambios en ocho idiomas**: cada entrada nueva de `monitor/CHANGELOG.md` lleva su traducción en `monitor/docs/CHANGELOG_<spa|deu|fra|ita|jpn|zho|por>.md` (mismas versiones y secciones; una entrada aún sin traducir conserva el texto en inglés bajo un aviso traducido). `python tools/make_help_index.py --check` y la puerta de la versión fallan si falta una versión en una traducción.
8. **Cada versión revisa la ayuda entera**: antes de publicar (en su pull request de versión) lee TODOS los temas de la ayuda - el README del repositorio y sus traducciones (De un vistazo, Qué hace, Estado del proyecto, Tests, Estructura del repositorio, Documentación, Seguridad), cada guía de `monitor/docs/`, las guías rápidas y los README del paquete - y corrige toda cifra, versión, orden, ruta, imagen o lista de funciones que haya quedado vieja, en los ocho idiomas. Los generadores y las pruebas de la ayuda (`tools/make_glance.py`, `tools/make_help_index.py`, `tools/make_screenshots.py`, `monitor/tests/test_190_help_current.py`) solo cogen una parte.
9. **El recuento de tests es el del ejecutor**: la insignia y la fila Tests de los ocho README dicen el número que recoge `pytest --collect-only` (con la etiqueta exacto; el recuento del código fuente es solo el respaldo y dice aproximado). Tras añadir o quitar tests ejecuta `python tools/count_tests.py record` y luego `python tools/make_glance.py`; el workflow `count-tests.yml` de la CI mide lo mismo en GitHub y falla cuando un documento o `docs/test_counts.json` dice otro número.

## Actualizar un panel de estado tras cada versión

`.github/workflows/dashboard-dispatch.yml` se ejecuta cuando el workflow `CI` termina en verde en `main` (solo eventos push). Si el responsable define el secreto opcional del repositorio `ECOSYSTEM_DASHBOARD_DISPATCH_TOKEN`, pide a un repositorio de panel que actualice su tabla de versiones; sin el secreto termina en silencio, no tiene permisos y nunca cambia ni retrasa el CI. La versión de `electro-hobby-3d.project.json` debe ser igual a `tool_version.py` en cada versión; una prueba lo comprueba.

- Lista de comprobación de la ayuda: la ayuda de Ajustes (`cfg.h.<clave>`) de cada ajuste nuevo, la ayuda de la pestaña que cambió, las guías de `monitor/docs/`, los ocho idiomas, el índice de ayuda (`python tools/make_help_index.py`) y el registro de cambios.

## Comprobaciones del CI que cuidan el proceso

- **Pruebas con la red cortada**: `sh tools/run_offline_tests.sh discover -s monitor/tests` ejecuta toda la suite en un espacio de red que solo tiene el bucle local. Una prueba que necesite internet falla ahí.
- **Auditoría de dependencias**: `python tools/audit_dependencies.py` ejecuta `pip-audit` sobre los paquetes que instala el CI. Una supresión de `.github/audit-suppressions.json` necesita `id`, `reason` y `expires` (a 180 días como máximo); una caducada falla, y una muerta también (la vulnerabilidad ya no se encuentra).
- **Humo de fuentes externas**: el workflow `sources-smoke.yml` (semanal) ejecuta `tools/smoke_sources.py` contra la página de estado real, los avisos de seguridad, la descripción de la API REST y la última release, y falla cuando una cambió de formato.
- **Límites**: `tools/limits_check.py` ejecuta el monitor con una cuenta de 120 workflows en un contenedor de un procesador y 512 MB.
- **Orden de la release**: crea la release de GitHub como BORRADOR y empuja la etiqueta `vX.Y.Z`; `release-image.yml` construye y publica la imagen y, solo cuando responde por su etiqueta en las dos plataformas, publica el borrador. La herramienta que la publica crea la release como BORRADOR, sube `github_actions_monitor.zip`, `SHA256SUMS` y `monitor_updater.py`, comprueba que están todos y solo entonces publica (las releases inmutables no admiten ficheros después); con la imagen primero, empuja la etiqueta y `release-image.yml` publica el borrador.

## Trabajar con un asistente de IA

Un cambio escrito con un asistente de IA sigue las mismas normas, y quien lo envía responde de él: lee cada línea, ejecuta las pruebas y no pegues nunca en el asistente un token, un registro con nombres privados ni el contenido de `actions_monitor.json`. Las dos skills que viajan con el monitor (`monitor/skills/external/SKILL.md` para una herramienta que habla con un monitor en marcha, `monitor/skills/internal/SKILL.md` para la IA que lleva dentro) son parte del producto: un ajuste, una ruta o una orden nuevos las actualizan (`python tools/make_skill_refs.py`). Para qué sirve el producto y qué no debe hacer nunca está en `PRODUCT_spa.md`.

## macOS: la marca de cuarentena

Los ficheros no están firmados con un certificado de Apple. Un zip descargado con un navegador lleva la marca de cuarentena y macOS puede negarse a abrir los lanzadores `.command`. Comprueba antes la release (ver `monitor/docs/UPDATE_spa.md`) y después quita la marca de la carpeta que has descomprimido. macOS no se prueba por ahora.

```sh
xattr -dr com.apple.quarantine /path/to/github_actions_monitor
```
