<!-- =============================================================================
TOOLS-GITHUB-ACTIONS-MONITOR
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/GITHUB_ACTIONS_MONITOR_BANNER.svg" alt="GitHub Actions Monitor" width="100%">
</p>

# GitHub Actions Monitor

<p align="center">
  <a href="README.md">🇺🇸 English</a> |
  <b>🇪🇸 Español</b> |
  <a href="README_fra.md">🇫🇷 Français</a> |
  <a href="README_ita.md">🇮🇹 Italiano</a> |
  <a href="README_deu.md">🇩🇪 Deutsch</a> |
  <a href="README_zho.md">🇨🇳 简体中文</a> |
  <a href="README_jpn.md">🇯🇵 日本語</a> |
  <a href="README_por.md">🇵🇹 Português</a>
</p>

<p align="center">
  <a href="https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases/latest"><img src="https://img.shields.io/github/v/release/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR?label=version&color=2EE6A6" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL-3.0-or-later">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB.svg" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Dependencies-none-2EE6A6.svg" alt="No dependencies">
  <img src="https://img.shields.io/badge/Languages-8-FFB300.svg" alt="8 languages">
  <img src="https://img.shields.io/badge/Tests-7107_passing-brightgreen.svg" alt="7107 tests (exact)">
</p>

> Vigila los workflows de todos tus repositorios y te dice, en una página local, qué está en rojo, qué está atascado y qué te espera.

**GitHub Actions Monitor** es un programa pequeño que se ejecuta en tu propio ordenador. Pregunta a GitHub, con tu propio acceso de `gh`, por las últimas ejecuciones de cada workflow de tus repositorios, decide qué está de verdad en rojo, avisa de lo importante (seguridad, higiene, versiones listas para publicar, cuota) y lo muestra en una página web que solo abre tu equipo. No necesita más que Python y `gh`, por defecto no guarda ningún token y solo lee.

## Qué es

- **Un vigilante que corre en tu ordenador**: lee tus repositorios con tu propio acceso de `gh` y dice qué está en rojo, atascado o esperándote.
- **Una página local** en `127.0.0.1`, más línea de órdenes y vista de terminal. Solo necesita Python y `gh`.
- **Dos ediciones**: *Lite* solo mira las ejecuciones. *Complete* tiene todo lo demás de esta página.
- **Solo lectura salvo que decidas otra cosa**: los centinelas solo leen. Las formas de escribir están en [Qué puede escribir en GitHub](#writes).
- **Tuyo**: los datos se quedan en tu ordenador. Todo lo que los envíe fuera (notificaciones, IA, exportaciones) lo enciendes tú.

## Qué hace

Cómo leerlo: todo es **solo de Complete** salvo que diga *ambas ediciones*. **Apagado** significa que no hace nada hasta que lo enciendas.

### Vigilar

- **Rojo o no, una sola regla** (ambas ediciones): la última ejecución terminada de cada workflow en la rama por defecto. Las canceladas u omitidas nunca tapan un fallo anterior.
- **La página** (ambas ediciones): en marcha, en cola, historial y gráficas, desde un móvil hasta 4K, en ocho idiomas, con Acerca de y Ayuda sin conexión.
- **Pantallas murales (apagadas) y quiosco (apagado)**: general, flota, ahora mismo y centinelas; hasta tres pantallas de la página ([SCREENS](monitor/docs/SCREENS_spa.md)).
- **Cuotas** (ambas ediciones): minutos facturables, cuota de la API, concurrencia y jobs cerca del límite de 6 horas.
- **Línea de órdenes** (algunas órdenes también en Lite): `bin/monitor_cli.py` (`status`, `alerts`, `doctor`, `score`) con `--json` y códigos de salida estables ([CLI](monitor/docs/CLI_spa.md)).

### Centinelas y alertas

- **CI** (encendido): las comprobaciones de ejecuciones y workflows, alertas de seguridad, higiene, versiones listas para publicar y compilaciones pendientes de firma.
- **Collab, Security, cadena de suministro y Delivery** (cada uno apagado): incidencias y pull requests que necesitan a una persona; Dependabot, escaneo de código y de secretos y reglas de rama ([guía](monitor/docs/SENTINEL_SECURITY_spa.md)); acciones sin fijar y permisos amplios ([guía](monitor/docs/SENTINEL_SUPPLY_spa.md)); versiones y etiquetas. Lo que no se pudo leer se nombra, nunca cuenta como correcto.
- **Analizador de workflows**: acciones fijadas y permisos, más reglas opcionales sobre ataques reales, cada una apagada hasta que la actives; un hallazgo se puede silenciar en el propio fichero ([guía](monitor/docs/CONSOLE_TOOLS_spa.md)).
- **Una lista de alertas** con filtro por origen y silencios que terminan solos.
- **CI externa** (apagada, solo lectura): Buildbot, GitLab CI, Jenkins y Azure Pipelines. Probada solo contra servidores simulados; Jenkins y Azure son experimentales y tienen su propio interruptor ([guía](monitor/docs/EXTERNAL_CI_spa.md)).
- **Postura** (apagada, solo lectura): cómo están protegidos los repositorios y la organización, relacionado con OWASP y CIS. No es una certificación; las comprobaciones de organización solo se han probado con respuestas inventadas ([guía](monitor/docs/POSTURE_spa.md)).

### Entender

- **Puntuación** (encendida): de 0 a 100 con letra y tendencia, o «datos insuficientes» ([SCORE](monitor/docs/SCORE_spa.md)).
- **Salud** de cada repositorio y del equipo, primero los que necesitan a una persona ([HEALTH](monitor/docs/HEALTH_spa.md)).
- **Analítica** (encendida): duraciones, cola, pasos, workflows inestables y más lentos. **Comparar periodos** (apagado).
- **Informes** a petición, o programados (apagado) ([guía](monitor/docs/REPORT_SCHEDULE_spa.md)). TXT, PDF o JSON de una pestaña.
- **Fallos y lecciones** (encendido, local): un libro de fallos y un resumen antes de subir cambios ([LESSONS](monitor/docs/LESSONS_spa.md)).
- **Descargas y tráfico** (apagado): historial local con CSV; las visitas y clonados piden permiso de escritura ([TRAFFIC](monitor/docs/TRAFFIC_spa.md)).
- **Ejecuciones en curso en directo** (apagado): árbol de ejecución, trabajos y pasos con cronómetros, dependencias y cola; registros al terminar cada trabajo ([FOLLOW](monitor/docs/FOLLOW_spa.md)).
- **Flota por función y grupo**; APIs de lectura CCTray y de seguridad (apagadas) ([guía](monitor/docs/FLEET_APIS_spa.md)).

<a name="writes"></a>

### Qué puede escribir en GitHub

Los centinelas y las vistas solo leen. Esto sí escribe:

- **Acciones de la página** (apagadas): relanzar, cancelar, cerrar, fusionar, aprobar, activar o lanzar un workflow. Solo las acciones que permitas, y **cada una se confirma** tras mostrar lo que se enviará ([guía](monitor/docs/COLLABORATION_spa.md)).
- **Órdenes propuestas por la IA** (apagado): una persona aprueba cada una.
- **Órdenes por lotes que escribes tú**: `dispatch --go`, `dispatch --real` y `finalize --execute`.
- **Automáticas, sin confirmación cada vez** (cada una apagada): un relanzamiento de una ejecución que terminó por la infraestructura (`teamwork.auto_rerun`, requiere además las acciones encendidas); pedir a GitHub que reenvíe entregas de webhook perdidas (`webhook.redeliver.enabled`); los webhooks temporales del transporte WebSocket.
- **Mantener vivas las programaciones** (apagado) solo propone; no se envía nada hasta que confirmes. No probado en un repositorio real.

Las acciones nuevas de las vistas de colaboración solo se han probado con respuestas inventadas.

### Avisar

- **Notificaciones** (apagadas): Telegram, Discord, Slack, Matrix, MQTT, ntfy, Teams, correo, Apprise o una dirección local; por usuario en el modo equipo. Probadas contra servidores simulados ([guía](monitor/docs/NOTIFICATIONS_spa.md)).
- **Salidas** (apagadas): `ci_red.json`, métricas Prometheus y JSON para Grafana.
- **Webhook de entrada** (apagado): eventos firmados actualizan un repositorio al momento.
- **API de lectura v1**: se abre sola cuando el monitor funciona como servicio, cerrada para una persona ([guía](monitor/docs/API_V1_spa.md)).

### IA (opcional)

- **Asistente, resúmenes y chat** (apagados): un modelo local o la API de un proveedor. La clave se queda en una variable de entorno.
- **Análisis de las rojas nuevas** y **asesor** (cada uno desactivado): el modelo dice causa, sitio y qué hacer en cada fallo real nuevo, y aconseja sobre lo que encuentran los centinelas, dentro de sus propios topes; nunca descarta ni cambia nada ([guía](monitor/docs/AI_spa.md)).
- **Panel de la IA** (desactivado): una pestaña con lo que dice la IA (rojos, consejos, resúmenes, respuestas) y lo gastado frente a sus topes, si se quiere en una pantalla de pared, donde escribir tiene su propio interruptor ([guía](monitor/docs/AI_spa.md)).
- **Propuestas**: la IA sugiere y las personas deciden; nunca ejecuta una orden sola ([guía](monitor/docs/ASSISTANT_spa.md)).
- **Para IAs externas**: un servidor MCP que arrancas tú (solo lectura por defecto; planificar una acción por MCP está apagado y aun así una persona la confirma en el monitor), un flujo de avisos, un flujo en directo y dos skills ([SKILLS](monitor/docs/SKILLS_spa.md)).

### Equipos, móviles y servicio

- **Varias cuentas**, un proceso cada una; ficheros o SQLite ([ACCOUNTS](monitor/docs/ACCOUNTS_spa.md), [STORAGE](monitor/docs/STORAGE_spa.md)).
- **Modo equipo** (apagado): usuarios y roles. **Modo de red** (apagado): entrar desde otro dispositivo, con token.
- **Móvil** (apagado): instalar la página como app y emparejarla con un código QR. Una app nativa de Android **no está disponible**: su repositorio solo tiene el armazón.
- **Servicio**: imagen oficial de Docker, Compose y una unidad de systemd ([guía](monitor/docs/DEPLOYMENT_spa.md)).
- **Demo pública**: una copia estática con datos inventados que puedes construir; nada la publica solo.

### Ampliar, verificar y cumplir

- **Complementos** (apagados): dos oficiales y los firmados de otras personas. Una firma no es un aislamiento, y en Windows y macOS un complemento conserva el acceso a la red ([guía](monitor/docs/PLUGINS_spa.md)).
- **Secretos** (apagado): el token de GitHub en el llavero del sistema, o leído de Vault, SOPS, Bitwarden o un almacén de secretos en la nube. Probado solo contra servidores simulados y un Vault de desarrollo.
- **Cumplimiento** (apagado): modo estricto de solo lectura (rechaza toda escritura en GitHub), política de red, informe, retención, conservación legal y registro de acciones firmado o exportado. El registro en sí está encendido. No es una certificación ([guía](monitor/docs/COMPLIANCE_spa.md)).
- **Releases firmadas**: desde la 2.2.0 el actualizador comprueba la firma. Una 2.1.x instalada no la comprueba en ese primer salto ([UPDATE](monitor/docs/UPDATE_spa.md)).
- **Aviso de versión nueva** (encendido): nunca instala solo.

## Qué ahorra

Usar el monitor en lugar de revisar Actions a mano ahorra tiempo. Es una **estimación, no una medición**: cerca del **85-95 % del tiempo que se dedica a vigilar el CI y a clasificar los fallos** y, como consecuencia, cerca del **15-25 % de la productividad global de un equipo** que trabaja con muchos repositorios. Supone que, sin el monitor, alguien abre la pestaña Actions de cada repositorio para ver qué está en rojo y lee cada registro fallido para encontrar la causa, que hay fallos cada semana y que vigilar y clasificar ocupa entre una sexta parte y un tercio del tiempo de trabajo (las dos cifras solo concuerdan con esa suposición). Con pocos repositorios, o si hoy nadie vigila a mano, el ahorro es mucho menor.

| Tarea | Sin el monitor | Con el monitor | Ahorro estimado |
| --- | --- | --- | --- |
| Vigilar cada flujo de trabajo de cada repositorio | Abrir una y otra vez la pestaña Actions de cada repositorio | Una página y una lista de alertas que se actualizan solas | 85-95 % |
| Decidir qué está de verdad en rojo | Comparar ejecuciones a ojo (las canceladas y omitidas esconden fallos) | Una sola regla: la última ejecución terminada de cada flujo en la rama por defecto | 85-95 % |
| Encontrar la causa de una ejecución fallida | Abrir la ejecución, el trabajo y el registro | La alerta ya nombra el flujo y el fallo, con las lecciones que le corresponden | 85-95 % |
| Enterarse a tiempo de un fallo | Notarlo más tarde, o cuando alguien avisa | Alertas, notificaciones y un resumen para las herramientas de IA | 85-95 % |
| No repetir un error conocido, seguridad, higiene y versiones listas | Depende de la memoria y de revisiones manuales | Biblioteca de lecciones y centinelas | Sin cuantificar |

Método, supuestos y cómo medirlo en tu propio uso: [`monitor/docs/PRODUCTIVITY_spa.md`](monitor/docs/PRODUCTIVITY_spa.md).

## De un vistazo

| | |
|---|---|
| **Versión** | **2.2.6** · [todas las versiones](https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases) |
| **Necesita** | Python 3.11+ y la CLI de GitHub (`gh auth login`); nada más (la vista de consola usa el paquete opcional `rich`) |
| **Se abre** | en una página de `127.0.0.1` solamente, en ocho idiomas |
| **Escribe en GitHub** | nunca desde un centinela; las acciones de la página y de la IA y las órdenes por lotes piden tu confirmación; hay unas pocas automáticas, todas apagadas ([lista](#writes)) |
| **Exporta** | `ci_red.json`, métricas Prometheus y JSON para Grafana (todo apagado hasta que lo actives) |

<!-- glance:begin -->

**Medido hoy** (v2.2.6)

| | |
|---|---|
| **Madurez** | functional |
| **Tests** | 7107 tests, exacto, contado por el ejecutor de tests (`python -m unittest discover -s monitor/tests`) |
| **Ajustes** | 1366 ajustes, todos con ayuda |
| **Idiomas** | 8 (inglés, español, alemán, francés, italiano, japonés, chino y portugués) |
| **Probado en el CI en** | ubuntu, windows, Python 3.11, 3.13 |

## Estado del proyecto

Cada línea es una parte de este repositorio y la luz dice hasta dónde llega hoy: lo que pueden mostrar los tests y el CI y lo que se ha ejecutado de verdad, no lo planeado.

🟢 Hecho y verificado · 🟡 Funciona, con límites conocidos · 🟠 Hecho en parte o sin verificar todavía · 🔴 Sin hacer o sin funcionar

| Área | Estado | Qué significa aquí |
|---|---|---|
| Monitor y página | 🟢 | Funciona cada día con una cuenta real; los tests corren en el CI en Ubuntu y Windows. |
| Centinela (A1..A13) | 🟢 | Funciona cada día con una cuenta real; sus niveles y filas se prueban con fixtures. |
| Notificaciones | 🟡 | Probadas contra servidores simulados; no todos los canales se han probado con el servicio real. |
| Conexión con una IA y MCP | 🟡 | El flujo, el estado, el flujo en directo, el hook y las herramientas MCP se prueban con un servidor real y un cliente simulado; ningún usuario independiente los ha usado todavía. |
| Edición lite | 🟡 | Probada en el CI y comparte los canales y ajustes de la completa; poco uso real hasta ahora. |
| GitHub App, panel central y modo Bajo | 🟠 | Nuevo: probado con servidores y ficheros simulados; todavía no ha funcionado mucho tiempo con el servicio real. |
| Puntuación de cada cuenta | 🟡 | Probada con series sintéticas, datos de prueba y servidores simulados; todavía no se ha vigilado durante semanas en cuentas reales. |
| Imagen de Docker y modo servicio | 🟡 | La imagen se construye y se prueba en la CI (sin root, de solo lectura, con un acceso revocado); aún poco tiempo como servicio de larga duración. |
| Modo equipo y varias cuentas | 🟡 | Probado con procesos reales y usuarios simulados; un equipo real no lo ha usado durante mucho tiempo. |
| Almacenamiento (ficheros y SQLite) | 🟡 | Probado con los dos soportes y las migraciones entre ellos; una base de datos de meses todavía no ha pasado por una actualización. |
| Linux y macOS | 🟠 | Linux se prueba solo en el CI; macOS no se prueba en el CI por ahora; el uso diario es en Windows. |

<!-- glance:end -->

## Arquitectura

<p align="center"><img src="images/architecture.svg" alt="Arquitectura" width="640"></p>

## Empieza aquí: ¿qué edición?

| Si quieres... | Arranque | Puerto |
|---|---|---|
| ver lo que corre y lo que falla, nada más (**empieza aquí**) | `MONITOR_LITE_GITHUB_ACTIONS` | 8766 |
| toda la cuenta vigilada por ti: alertas, releases, firma, preparación, analítica | `MONITOR_GITHUB_ACTIONS` (con el [centinela](monitor/docs/SENTINEL_spa.md)) | 8765 |

La ventana de consola dice cuál corre, en su título y en su primera línea. ¿Aún dudas? `python bin/actions_monitor.py --demo` abre la página con datos inventados y `--doctor` comprueba tu instalación. [Tus primeros cinco minutos](monitor/docs/FIRST_STEPS_spa.md)

## Inicio rápido

1. Instala Python 3.11 o superior y la [CLI de GitHub](https://cli.github.com/), y ejecuta `gh auth login`.
2. Descarga este repositorio (o el zip de la última release) y abre la carpeta `monitor`.
3. Arráncalo: en Windows `MONITOR_GITHUB_ACTIONS.bat`, en Linux `./MONITOR_GITHUB_ACTIONS.sh`, en macOS doble clic en `MONITOR_GITHUB_ACTIONS.command`, o `python bin/actions_monitor.py` en cualquier sistema.
4. Abre la dirección que imprime (`http://127.0.0.1:<puerto>`). En el primer arranque crea `actions_monitor.json` a partir del ejemplo.
5. Abre **Ajustes** para indicar tu cuenta de GitHub, los ecosistemas (grupos de repositorios por prefijo de nombre) y lo demás.

> ¿Actualizas desde una versión anterior a la 1.5.0? [`monitor/docs/MIGRATING_spa.md`](monitor/docs/MIGRATING_spa.md)

## La edición lite

Un segundo producto, más sencillo, en el mismo paquete: la página de lo que corre y lo que falla, sin el centinela. Es para quien solo quiere vigilar sus runs.

|  | Completa | Lite |
|---|---|---|
| Arranque | `MONITOR_GITHUB_ACTIONS` (`.bat` / `.sh` / `.command`) | `MONITOR_LITE_GITHUB_ACTIONS` (los mismos tres) |
| Puerto | 8765 | 8766 |
| Pestañas | Ahora, Centinela, Gráficas, Repositorios, Historial, Configuración | Ahora, Gráficas, Repositorios, Historial, una Configuración corta |
| Cabecera | todos los recuadros, preparación, firma | en curso, en cola, fallos y éxitos de 24 h, minutos de cómputo, issues, rojos en main, repositorios, cuota, conexión |
| Centinela (alertas, releases, cola de firma, preparación, linter) | sí | no: ni siquiera se importa |
| Analítica, notificaciones, webhook, IA, salidas Prometheus / Grafana | sí; la analítica encendida, el resto apagado hasta que lo enciendas | no: esas rutas responden 404 |
| Configuración | `actions_monitor.json` | `actions_monitor_lite.json` (se crea en el primer arranque; el centinela va apagado) |
| Archivos de estado | `etag_cache.json`, `analytics_history.json`... | los mismos nombres con el sufijo `_lite` |

[`monitor/docs/LITE_spa.md`](monitor/docs/LITE_spa.md)

## Capturas

### La página

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_now_light.png"><img src="docs/screenshots/web_now_dark.png" alt="Ahora" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_menu_groups_light.png"><img src="docs/screenshots/web_menu_groups_dark.png" alt="El menú con grupos: Vigilar, Centinelas, Equipo, Informes y aprendizaje" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_palette_light.png"><img src="docs/screenshots/web_palette_dark.png" alt="La paleta de Ctrl+K: un cuadro de búsqueda para cualquier pestaña, repositorio o acción" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_update_notice_light.png"><img src="docs/screenshots/web_update_notice_dark.png" alt="La ventana que anuncia una versión nueva" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_ci_light.png"><img src="docs/screenshots/web_sentinel_ci_dark.png" alt="Centinela: CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_external_ci_light.png"><img src="docs/screenshots/web_external_ci_dark.png" alt="Fuentes de CI externas: qué dice cada una y por qué no se pudo leer alguna" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_collab_light.png"><img src="docs/screenshots/web_sentinel_collab_dark.png" alt="Centinela: colaboración" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_delivery_light.png"><img src="docs/screenshots/web_sentinel_delivery_dark.png" alt="Centinela de entrega: lo que está construido y aún no entregado" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_supply_light.png"><img src="docs/screenshots/web_sentinel_supply_dark.png" alt="Centinela de la cadena de suministro: acciones sin fijar y permisos amplios" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_security_light.png"><img src="docs/screenshots/web_sentinel_security_dark.png" alt="Centinela de seguridad con hallazgos" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_posture_light.png"><img src="docs/screenshots/web_posture_dark.png" alt="Informe de postura de repositorios y organización frente a OWASP y CIS" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compliance_light.png"><img src="docs/screenshots/web_compliance_dark.png" alt="Informe de cumplimiento de la instalación: cada línea comprobada o declarada" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_collaboration_light.png"><img src="docs/screenshots/web_collaboration_dark.png" alt="Vistas de colaboración: lo que espera a una persona y lo que se podría hacer" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_roles_groups_light.png"><img src="docs/screenshots/web_roles_groups_dark.png" alt="Flota por rol de workflow y por grupo" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_traffic_light.png"><img src="docs/screenshots/web_traffic_dark.png" alt="Descargas y tráfico: treinta días de descargas, visitas y clones de cada repositorio" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_follow_light.png"><img src="docs/screenshots/web_follow_dark.png" alt="Vista en tiempo real: las ejecuciones en curso, trabajo a trabajo y paso a paso, con su cronómetro" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_screen_group.png" alt="Pantalla de pared de un grupo" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_proposals_light.png"><img src="docs/screenshots/web_proposals_dark.png" alt="Propuestas de la IA que decide una persona" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_assistant_chat_light.png"><img src="docs/screenshots/web_assistant_chat_dark.png" alt="Chat con la IA, con herramientas de solo lectura y las fuentes que leyó" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_extensions_light.png"><img src="docs/screenshots/web_extensions_dark.png" alt="Extensiones: qué se ejecuta, con qué permisos y qué está aislado" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_trend_light.png"><img src="docs/screenshots/web_sentinel_trend_dark.png" alt="Tendencia diaria: una línea por cada cifra" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_fleet_light.png"><img src="docs/screenshots/web_fleet_dark.png" alt="Flota: todos los repositorios de un vistazo" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_reports_light.png"><img src="docs/screenshots/web_reports_dark.png" alt="Informes" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_report_dialog_light.png"><img src="docs/screenshots/web_report_dialog_dark.png" alt="Guardar el informe de una pestaña: TXT, PDF o JSON, con la ventana Guardar como del navegador" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_theme_midnight.png" alt="Toda la página con otro tema (Midnight)" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_1080p.png" alt="Pantalla de pared: general" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_now_1080p.png" alt="Pantalla de pared: ahora" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_sentinels_1080p.png" alt="Pantalla de pared: centinelas" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_rotate.png" alt="Pantalla de pared que gira sola por las tres pantallas" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_midnight.png" alt="Pantalla de pared con el logo de la organización y su propio tema" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_alerts_light.png"><img src="docs/screenshots/web_alerts_dark.png" alt="Alertas: todos los centinelas en una lista, con silencios locales" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_light.png"><img src="docs/screenshots/web_sentinel_dark.png" alt="Centinela" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_queue_light.png"><img src="docs/screenshots/web_sentinel_queue_dark.png" alt="Cola de firma (lo más urgente primero)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_analytics_light.png"><img src="docs/screenshots/web_sentinel_analytics_dark.png" alt="A12 · Analítica: duraciones, tiempo en cola, pasos y workflows inestables" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_saved_light.png"><img src="docs/screenshots/web_sentinel_saved_dark.png" alt="Tiempo ahorrado: una estimación en minutos por semana, tarea por tarea, en el análisis del centinela de CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_charts_light.png"><img src="docs/screenshots/web_charts_dark.png" alt="Gráficas" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compare_light.png"><img src="docs/screenshots/web_compare_dark.png" alt="Comparar periodos: este periodo frente al anterior" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_repositories_light.png"><img src="docs/screenshots/web_repositories_dark.png" alt="Repositorios" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_team_light.png"><img src="docs/screenshots/web_team_dark.png" alt="Equipo: la salud de los repositorios, ordenada" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_history_light.png"><img src="docs/screenshots/web_history_dark.png" alt="Historial" width="92%"></picture></p>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_about_light.png"><img src="docs/screenshots/web_about_dark.png" alt="Acerca de" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_updater.png" alt="El actualizador: todas las versiones publicadas, para pasar a cualquiera de ellas" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_updates_light.png"><img src="docs/screenshots/web_updates_dark.png" alt="Menú Sistema, Actualizaciones: versión instalada y disponible" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_help_light.png"><img src="docs/screenshots/web_help_dark.png" alt="Ayuda, con búsqueda y sin conexión" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_basic_light.png"><img src="docs/screenshots/web_settings_basic_dark.png" alt="Ajustes · Básico: plan, cuotas y descubrimiento" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_now_light.png"><img src="docs/screenshots/web_network_now_dark.png" alt="El modo red: la barra roja persistente" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_notices_light.png"><img src="docs/screenshots/web_network_notices_dark.png" alt="La barra del pie: el aviso más importante y la ventana con todos" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_settings_light.png"><img src="docs/screenshots/web_network_settings_dark.png" alt="Configuración · el modo red con su aviso y el nombre del proxy HTTPS" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_all_light.png"><img src="docs/screenshots/web_accounts_all_dark.png" alt="Todas las cuentas: una tarjeta por cuenta" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_one_light.png"><img src="docs/screenshots/web_accounts_one_dark.png" alt="La página de una cuenta, con el selector" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_live_light.png"><img src="docs/screenshots/web_accounts_live_dark.png" alt="Vista En vivo: el receptor de webhook y el modo de trabajo" width="92%"></picture></p>

<details><summary><b>Configuración, subpestaña a subpestaña</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_interface_light.png"><img src="docs/screenshots/web_settings_interface_dark.png" alt="Configuración · Este navegador" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_general_light.png"><img src="docs/screenshots/web_settings_general_dark.png" alt="Configuración · General" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_polling_light.png"><img src="docs/screenshots/web_settings_polling_dark.png" alt="Configuración · Actualización y límites" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_cache_light.png"><img src="docs/screenshots/web_settings_cache_dark.png" alt="Configuración · Lecturas y caché" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_quota_light.png"><img src="docs/screenshots/web_settings_quota_dark.png" alt="Configuración · Cuota" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_sentinel_light.png"><img src="docs/screenshots/web_settings_sentinel_dark.png" alt="Configuración · Centinela" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_surface_light.png"><img src="docs/screenshots/web_settings_surface_dark.png" alt="Configuración · Comprobaciones de superficie (A10)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_readiness_light.png"><img src="docs/screenshots/web_settings_readiness_dark.png" alt="Configuración · Preparación (A11)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_paths_light.png"><img src="docs/screenshots/web_settings_paths_dark.png" alt="Configuración · Carpetas y ficheros" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_outputs_light.png"><img src="docs/screenshots/web_settings_outputs_dark.png" alt="Configuración · Salidas para otras herramientas" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_ai_light.png"><img src="docs/screenshots/web_settings_ai_dark.png" alt="Configuración · IA externa para el centinela" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_webhook_light.png"><img src="docs/screenshots/web_settings_webhook_dark.png" alt="Configuración · Webhook de entrada" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_notify_light.png"><img src="docs/screenshots/web_settings_notify_dark.png" alt="Configuración · Notificaciones" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_analytics_light.png"><img src="docs/screenshots/web_settings_analytics_dark.png" alt="Configuración · Analítica" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_lint_light.png"><img src="docs/screenshots/web_settings_lint_dark.png" alt="Configuración · Linter de workflows" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_console_light.png"><img src="docs/screenshots/web_settings_console_dark.png" alt="Configuración · Vista de consola" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_advanced_light.png"><img src="docs/screenshots/web_settings_advanced_dark.png" alt="Configuración · Avanzado (opcional)" width="92%"></picture></p>

</details>

<details><summary><b>Herramientas de consola</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_read_report_light.png"><img src="docs/screenshots/console_read_report_dark.png" alt="read_report.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_migrate_state_light.png"><img src="docs/screenshots/console_migrate_state_dark.png" alt="migrate_state.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_plan_light.png"><img src="docs/screenshots/console_plan_dark.png" alt="gha_dispatch_all.py plan" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_lint_light.png"><img src="docs/screenshots/console_lint_dark.png" alt="lint_workflows.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_tui_light.png"><img src="docs/screenshots/console_tui_dark.png" alt="tui.py" width="92%"></picture></p>

</details>

<details><summary><b>La edición lite</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_now_light.png"><img src="docs/screenshots/web_lite_now_dark.png" alt="lite · Ahora" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_charts_light.png"><img src="docs/screenshots/web_lite_charts_dark.png" alt="lite · Gráficas" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_history_light.png"><img src="docs/screenshots/web_lite_history_dark.png" alt="lite · Historial" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_settings_light.png"><img src="docs/screenshots/web_lite_settings_dark.png" alt="lite · Configuración" width="92%"></picture></p>

</details>

Cada imagen sigue el tema claro u oscuro de tu página de GitHub.

*Datos de demostración: los repositorios y nombres de las imágenes son inventados.*

## Ajustes

Todo vive en `actions_monitor.json` (se crea desde `monitor/assets/examples/actions_monitor.example.json`). La pestaña **Ajustes** edita solo una lista fija de claves, validadas, con copia de seguridad antes de cada guardado; los tokens y secretos nunca se muestran ni se escriben en ese fichero. Los ecosistemas, los objetivos de compilación y los perfiles de lotes son ficheros aparte a los que apuntas (`ecosystems_file`, `targets_file`, `profiles_file`), con plantillas neutras `*.example.json`. Referencia completa: [`monitor/docs/SETTINGS_spa.md`](monitor/docs/SETTINGS_spa.md).

## Salidas para Grafana y paneles

Todo apagado por defecto, solo local (`127.0.0.1`) y sin token adicional. Al activarlo en Ajustes obtienes `/metrics` (formato Prometheus), `/api/outputs/grafana.json` y `/api/outputs/dashboard.json`, además de un panel de Grafana importable en [`monitor/docs/grafana`](monitor/docs/grafana). Detalles: [`monitor/docs/OUTPUTS_spa.md`](monitor/docs/OUTPUTS_spa.md). El formato de `ci_red.json`: [`monitor/docs/CI_RED_SCHEMA_spa.md`](monitor/docs/CI_RED_SCHEMA_spa.md).

## Seguridad

- **Solo este equipo** por defecto: escucha en `127.0.0.1` y rechaza otro `Host` u `Origin`. El modo de red (apagado) pide un token de acceso en cada petición; es HTTP sin cifrar salvo que añadas TLS, así que no lo expongas nunca a Internet.
- **Sin token guardado** por defecto: usa tu propio `gh`. Guardar un token en el monitor es opcional y está apagado.
- **Escritura en GitHub**: exactamente los casos de [Qué puede escribir en GitHub](#writes). El modo estricto de solo lectura los rechaza todos.
- **Modo equipo** (apagado): acceso, roles, bloqueos y auditoría de los accesos ([DEPLOYMENT](monitor/docs/DEPLOYMENT_spa.md), [ACCOUNTS](monitor/docs/ACCOUNTS_spa.md)).
- **Límites**: los complementos de otras personas son programas en los que confías; el ocultado no reconoce todos los secretos; no hay cifrado en reposo.

## Pruebas

No necesitan red ni paquetes adicionales:

```
python -m unittest discover -s monitor/tests
```

## Estructura del repositorio

<p align="center"><img src="images/repository-structure.svg" alt="Estructura del repositorio" width="100%"></p>

```
TOOLS-GITHUB-ACTIONS-MONITOR/
├── monitor/                            el programa
├── docs/                               arquitectura, capturas, hoja de ruta
├── tools/                              dibujos, guías y demo
├── deploy/                             imagen, compose, systemd
├── images/                             banner y dibujos
├── .github/                            CI y formularios
├── CHANGELOG.md                        cambios por versión
├── LICENSE NOTICE AUTHORS              licencias y autoría
├── CONTRIBUTING.md SECURITY.md         cómo ayudar, informar
├── SUPPORT.md CODE_OF_CONDUCT.md       soporte y conducta
└── monitor/
    ├── MONITOR_GITHUB_ACTIONS.*        los lanzadores (doble clic)
    ├── MONITOR_LITE_GITHUB_ACTIONS.*   la edición lite (sin centinela)
    ├── BATCH_GITHUB_ACTIONS.*          el menú de compilaciones por lotes
    ├── src/                            el paquete importable
    ├── assets/                         ejemplos, la página, idiomas
    ├── bin/                            los comandos cortos (read_report, monitor_cli ...)
    ├── tests/                          tests sin red
    ├── docs/                           guías, inicios rápidos, esquemas, Grafana
    ├── skills/                         las dos skills para IAs
    └── tools/                          scripts de versión y migración
```

## Documentación

- [`monitor/docs/SETTINGS_spa.md`](monitor/docs/SETTINGS_spa.md): todos los ajustes
- [`monitor/docs/OUTPUTS_spa.md`](monitor/docs/OUTPUTS_spa.md): métricas, Grafana y exportaciones
- [`monitor/docs/CI_RED_SCHEMA_spa.md`](monitor/docs/CI_RED_SCHEMA_spa.md): el formato de ci_red.json
- [`monitor/docs/CI_RED_BRIDGE_spa.md`](monitor/docs/CI_RED_BRIDGE_spa.md): llevar ci_red.json a un panel
- [`monitor/docs/WEBHOOK_spa.md`](monitor/docs/WEBHOOK_spa.md): el webhook de entrada
- [`monitor/docs/CHATOPS_spa.md`](monitor/docs/CHATOPS_spa.md): comandos de chat de solo lectura para Slack y Discord
- [`monitor/docs/SOUNDS_spa.md`](monitor/docs/SOUNDS_spa.md): un sonido para cada tipo de evento
- [`monitor/docs/UPDATE_spa.md`](monitor/docs/UPDATE_spa.md): el actualizador: pasar a otra versión y migrar la configuración
- [`monitor/docs/OPS_spa.md`](monitor/docs/OPS_spa.md): Operar la instalación: copia de seguridad completa, restauración, copia programada, purga bajo demanda, el doctor y sus códigos de salida, appliance con systemd y Docker
- [`monitor/docs/LITE_spa.md`](monitor/docs/LITE_spa.md): La edición lite
- [`monitor/docs/COMPLETE_INDIVIDUAL_spa.md`](monitor/docs/COMPLETE_INDIVIDUAL_spa.md): Edición completa para una persona
- [`monitor/docs/COMPLETE_SERVICE_spa.md`](monitor/docs/COMPLETE_SERVICE_spa.md): Edición completa como servicio
- [`monitor/docs/COMPLETE_TEAM_spa.md`](monitor/docs/COMPLETE_TEAM_spa.md): Edición completa para un equipo
- [`monitor/docs/API_spa.md`](monitor/docs/API_spa.md): La API para clientes
- [`monitor/docs/API_V1_spa.md`](monitor/docs/API_V1_spa.md): La API de lectura v1, paso a paso
- [`monitor/docs/ASSISTANT_spa.md`](monitor/docs/ASSISTANT_spa.md): El asistente: preguntas fijas de solo lectura a tu IA
- [`monitor/docs/NOTIFICATIONS_spa.md`](monitor/docs/NOTIFICATIONS_spa.md): notificaciones y el contrato de los adaptadores

- [`monitor/docs/SKILLS_spa.md`](monitor/docs/SKILLS_spa.md): las dos skills para IA, cómo se hacen y cómo instalarlas
- [`monitor/docs/SCREENS_spa.md`](monitor/docs/SCREENS_spa.md): tamaños, orientación y varias pantallas
- [`monitor/docs/LESSONS_spa.md`](monitor/docs/LESSONS_spa.md): el libro de fallos, la biblioteca de lecciones y el resumen antes de subir cambios
- [`monitor/docs/AI_spa.md`](monitor/docs/AI_spa.md): el asistente de IA: proveedores, seguridad y acciones
- [`monitor/docs/ANALYTICS_spa.md`](monitor/docs/ANALYTICS_spa.md): analítica, lecturas condicionales y conexión perdida
- [`monitor/docs/CONSOLE_TOOLS_spa.md`](monitor/docs/CONSOLE_TOOLS_spa.md): el linter de workflows y la vista de consola
- [`monitor/docs/DEPLOYMENT_spa.md`](monitor/docs/DEPLOYMENT_spa.md): ejecutarlo como servicio (la imagen oficial, Compose, systemd), tras un proxy, cuando GitHub revoca el acceso, permisos
- [`monitor/docs/LAYOUT_spa.md`](monitor/docs/LAYOUT_spa.md): las carpetas del monitor, el traslado desde la 1.8.1 y el mapa para las IA
- [`monitor/docs/QUICKSTART_es.txt`](monitor/docs/QUICKSTART_es.txt): primeros pasos, en ocho idiomas
- [`monitor/docs/FIRST_STEPS_spa.md`](monitor/docs/FIRST_STEPS_spa.md): tus primeros cinco minutos
- [`monitor/docs/SENTINEL_spa.md`](monitor/docs/SENTINEL_spa.md): el centinela y sus comprobaciones A1-A13
- [`monitor/docs/COLLAB_spa.md`](monitor/docs/COLLAB_spa.md): el centinela Collab, la pestaña Alertas y los silencios
- [`monitor/docs/SENTINEL_SECURITY_spa.md`](monitor/docs/SENTINEL_SECURITY_spa.md): El centinela de seguridad: Dependabot, análisis de código, secretos, protección de ramas, permisos de los flujos y CODEOWNERS, y lo que no pudo comprobar
- [`monitor/docs/SENTINEL_SUPPLY_spa.md`](monitor/docs/SENTINEL_SUPPLY_spa.md): El centinela de cadena de suministro: acciones sin fijar, ramas móviles, permisos de flujo amplios o ausentes y pull_request_target con descarga, y lo que no pudo leer
- [`monitor/docs/SENTINEL_DELIVERY_spa.md`](monitor/docs/SENTINEL_DELIVERY_spa.md): El centinela de entrega: entradas sin publicar, etiquetas sin versión, versiones sin notas ni ficheros, versiones que no coinciden y fijaciones por detrás de un contrato compartido, y lo que no pudo leer
- [`monitor/docs/AUDIT_LOG_spa.md`](monitor/docs/AUDIT_LOG_spa.md): El registro de acciones: quién cambió qué, la cadena de hashes, quién lo lee y los ajustes
- [`monitor/docs/HEALTH_spa.md`](monitor/docs/HEALTH_spa.md): La salud de un repositorio y del equipo: de qué se compone, la pestaña Equipo, los enlaces directos y la API
- [`monitor/docs/REPORT_SCHEDULE_spa.md`](monitor/docs/REPORT_SCHEDULE_spa.md): Informes programados: la puntuación, lo que ha cambiado, los repositorios que necesitan a una persona y las alertas abiertas en HTML y Markdown, el horario y los ficheros
- [`monitor/docs/CLI_spa.md`](monitor/docs/CLI_spa.md): la línea de comandos como cliente del monitor
- [`monitor/docs/CLI_OPERATOR_spa.md`](monitor/docs/CLI_OPERATOR_spa.md): la línea de comandos para el operador: formatos, watch, completions y códigos de salida
- [`monitor/docs/KIOSK_spa.md`](monitor/docs/KIOSK_spa.md): el monitor en una TV o una pared
- [`monitor/docs/ACCOUNTS_spa.md`](monitor/docs/ACCOUNTS_spa.md): varias cuentas, un proceso para cada una
- [`monitor/docs/QUOTAS_spa.md`](monitor/docs/QUOTAS_spa.md): cuotas y planes de GitHub
- [`monitor/docs/MODES_spa.md`](monitor/docs/MODES_spa.md): modos de trabajo: normal, rápido y turbo
- [`monitor/docs/EXTERNAL_CI_spa.md`](monitor/docs/EXTERNAL_CI_spa.md): Fuentes de CI externas, solo lectura: Buildbot, GitLab CI, Jenkins, Azure Pipelines
- [`monitor/docs/PLUGINS_spa.md`](monitor/docs/PLUGINS_spa.md): Complementos (apagados por defecto), sus paquetes, el aislamiento y leer el token de un almacén de secretos
- [`monitor/docs/POSTURE_spa.md`](monitor/docs/POSTURE_spa.md): Postura de repositorios y organización, solo lectura
- [`monitor/docs/COMPLIANCE_spa.md`](monitor/docs/COMPLIANCE_spa.md): Cumplimiento: solo lectura estricto, política de red, informe, retención y retención legal, registro de acciones firmado y exportado
- [`monitor/docs/TRAFFIC_spa.md`](monitor/docs/TRAFFIC_spa.md): Descargas y tráfico
- [`monitor/docs/FOLLOW_spa.md`](monitor/docs/FOLLOW_spa.md): Ejecuciones en curso, seguidas en directo
- [`monitor/docs/ECOSYSTEM_TOOLS_spa.md`](monitor/docs/ECOSYSTEM_TOOLS_spa.md): Las herramientas que rodean al monitor y hasta dónde se soporta cada una
- [`monitor/docs/EDITIONS_spa.md`](monitor/docs/EDITIONS_spa.md): Completa y Lite: qué hay en cada edición
- [`monitor/docs/COLLABORATION_spa.md`](monitor/docs/COLLABORATION_spa.md): Vistas de colaboración y acciones opcionales en GitHub
- [`monitor/docs/FLEET_APIS_spa.md`](monitor/docs/FLEET_APIS_spa.md): Flota por rol y grupo, APIs CCTray y de seguridad, huella de informes, sitio de demostración
- [`monitor/docs/AI_CONNECTION_spa.md`](monitor/docs/AI_CONNECTION_spa.md): Conectar una herramienta de IA: todo lo que dice el monitor, como señales, en el resumen, el endpoint, las herramientas MCP y el hook
- [`monitor/docs/AI_SETUP_PROMPT_spa.md`](monitor/docs/AI_SETUP_PROMPT_spa.md): Configurar el monitor con una IA: un prompt para pegar en tu asistente de IA que lo instala, te pregunta qué quieres y escribe la configuración
- [`monitor/docs/QUOTA_spa.md`](monitor/docs/QUOTA_spa.md): Más cuota, menos gasto: modo Bajo, el panel central, una GitHub App y cómo compartir la cuota
- [`monitor/docs/EXTRAS_spa.md`](monitor/docs/EXTRAS_spa.md): Extras opcionales: el registro del paso fallido y un token de solo lectura de la GitHub App
- [`monitor/docs/SCORE_spa.md`](monitor/docs/SCORE_spa.md): La puntuación de una cuenta: partes, estados, API, la ficha de la cabecera, la alerta y los ajustes
- [`monitor/docs/COMPARE_spa.md`](monitor/docs/COMPARE_spa.md): Comparar periodos: este periodo frente al anterior, las cifras, el filtro de calendario, los estados sin número, la API, el comando y los ajustes
- [`monitor/docs/STORAGE_spa.md`](monitor/docs/STORAGE_spa.md): Almacenamiento y retención: ficheros o SQLite, copia de seguridad, migración y qué se conserva
- [`monitor/docs/ADVANCED_spa.md`](monitor/docs/ADVANCED_spa.md): Funciones avanzadas (todas apagadas por defecto)
- [`monitor/docs/AI_ALERTS_spa.md`](monitor/docs/AI_ALERTS_spa.md): Avisos para IAs: el feed, el resumen, el hook y el stream
- [`monitor/docs/AUDIT_PACKAGE_spa.md`](monitor/docs/AUDIT_PACKAGE_spa.md): Paquete para el auditor
- [`monitor/docs/LARGE_ACCOUNTS_spa.md`](monitor/docs/LARGE_ACCOUNTS_spa.md): Cuentas grandes: cientos de repositorios
- [`monitor/docs/ORGANIZATIONS_spa.md`](monitor/docs/ORGANIZATIONS_spa.md): Organizaciones y cuentas grandes
- [`monitor/docs/PRODUCTIVITY_spa.md`](monitor/docs/PRODUCTIVITY_spa.md): lo que ahorra el monitor: una estimación, sus supuestos y cómo medirlo

## Contribuir

Lee [CONTRIBUTING.md](CONTRIBUTING.md). Informa de fallos e ideas con los formularios de incidencias; los problemas de seguridad, como se describe en [SECURITY.md](SECURITY.md).

## Autoría

Escrito por **JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## Licencia

El código es GPL-3.0-or-later; la documentación es CC BY-SA 4.0. Consulta [LICENSE](LICENSE) y [NOTICE](NOTICE).
