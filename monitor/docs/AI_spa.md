<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](AI.md) | **🇪🇸 Español** | [🇫🇷 Français](AI_fra.md) | [🇮🇹 Italiano](AI_ita.md) | [🇩🇪 Deutsch](AI_deu.md) | [🇨🇳 简体中文](AI_zho.md) | [🇯🇵 日本語](AI_jpn.md) | [🇵🇹 Português](AI_por.md)

# El asistente de IA del centinela

Opcional y **apagado por defecto**. Un modelo de lenguaje puede resumir el parte diario, clasificar alertas, explicar un run fallido, redactar notas de release y responder una pregunta sobre un repositorio. Todo lo que escribe se muestra como propuesta sin verificar.

## Proveedores

- `ollama`: un modelo en este equipo (solo `127.0.0.1`; nada sale del equipo).
- `openai-compatible`: cualquier servicio con un endpoint de chat estilo OpenAI. Sirve también para Gemini (su endpoint compatible con OpenAI) y para OpenAI: pon `base_url`, `model` y el NOMBRE de la variable que guarda la clave.
- `anthropic`: la API Messages de Anthropic (`https://api.anthropic.com`, cabeceras `x-api-key` y `anthropic-version`). El modelo lo eliges tú; no hay ninguno fijo.
- `copilot`: `gh copilot` con tu propio acceso de GitHub (sin clave en el monitor), solo respuesta de texto y sin herramientas. Gasta solicitudes premium de tu plan Copilot. Ejecuta `gh copilot` una vez a mano para que se instale la CLI.
- La clave nunca se guarda: se pone el NOMBRE de una variable de entorno. Los tres proveedores remotos ENVÍAN datos de tus repositorios a un tercero.


## Los iconos de IA de la barra

La barra de arriba a la derecha muestra dos iconos: el chip es la IA integrada en el monitor y las ondas son una herramienta de IA externa que lee el monitor. Una insignia dice el estado sin depender del color: una marca de verificación es activa, una barra oblicua (con el dibujo discontinuo) es inactiva y un triángulo es un error (la IA integrada está configurada pero no responde). Pase el ratón para ver el estado exacto; pulse el icono, o Intro o Espacio cuando tenga el foco, para abrir su propio grupo en la sección de IA de los ajustes (el chip lleva al proveedor y al modelo, las ondas al feed que leen las herramientas de IA externas; el grupo se desplaza a la vista, parpadea y su primer control recibe el foco).

## Qué puede ver

- Toda entrada se limpia: se quitan los caracteres de control, se tachan los secretos por patrón, se limita la longitud, el contenido va entre delimitadores aleatorios y se declara dato no fiable. La respuesta se corta y sus enlaces se neutralizan.
- El mismo limpiador único (tokens, claves, credenciales dentro de direcciones, correos, direcciones IP, tu carpeta personal) sirve a este asistente, al feed para IAs, a los endpoints y al gancho. Funciona por patrones: reduce el riesgo, no es una garantía. Una llamada a un proveedor nunca sigue una redirección (la clave pasaría a otra dirección) y no usa las variables de proxy del entorno: un servidor de este equipo se llama directamente y uno remoto solo pasa por el proxy con `network.use_proxy`.
- En la pestaña Configuración eliges los tipos de evento que puede analizar (`build`, `codeql`, `report`), los repositorios que puede ver (vacío = los que vigila el monitor), el idioma de las respuestas, el límite diario de llamadas y los límites de tamaño. Un botón prueba la conexión y la página muestra las llamadas de hoy.


## Proponer y ejecutar acciones

- Nivel 3 (`ai.actions.enabled`): un comando de la respuesta solo se conserva si coincide con la LISTA CERRADA: `gh run rerun N --failed`, `gh run rerun N`, `gh issue close N` y `act -W ARCHIVO -j JOB` (este último solo se muestra). El comando mostrado se reconstruye con las piezas comprobadas, nunca se copia del modelo; el repositorio y el número de run o issue deben ser ya vigilados por el monitor.
- Nivel 4 (`ai.actions.execute`, interruptor propio, apagado): cada propuesta tiene un botón de confirmar; un diálogo muestra el comando completo y nada se ejecuta hasta que aceptes. Se ejecuta con tu propio `gh` y sin shell, como mucho `ai.actions.max_per_hour` por hora, cada intento va al registro local que muestra la página, y tras dos fallos seguidos las acciones se bloquean hasta que las desbloquees.
- No están en la lista, a propósito: borrar ramas, cerrar o fusionar pull requests, nada sobre secretos o ajustes.

## Modelos del proveedor

El nombre del modelo es texto libre, pero el monitor puede leer la lista de modelos del proveedor y comprobar el nombre con ella. Los modelos y las versiones cambian a menudo, así que el monitor no trae ninguna lista de modelos: los ejemplos de los preajustes pueden estar desfasados.

- **La lista.** Ajustes, pestaña *IA externa*, bloque *Modelos y datos por modelo*: *Cargar los modelos del proveedor* lee la lista (`/models` de un servidor al estilo OpenAI, la lista equivalente de la API de Anthropic, `/api/tags` de Ollama) con una petición de solo lectura. La clave va en una cabecera, se lee de su variable de entorno y nunca se guarda. Busca en la lista y elige un modelo con *Usar este modelo*. La lista se guarda y la acotan `ai.catalog.ttl_minutes` y `ai.catalog.max_requests_per_day`. Con `ai.catalog.enabled` encendido (apagado por defecto) el monitor además avisa cuando el modelo configurado ya no aparece en la lista (retirado o renombrado); apagado, solo tú lanzas la lectura.
- **Datos por modelo.** La ventana de contexto, el precio de entrada y de salida por millón de tokens y si admite herramientas se rellenan solo con lo que devuelve el proveedor; lo que no dice queda como *desconocido* (nunca se inventa una cifra). Puedes escribir tus propios valores; los tuyos mandan. Con `ai.catalog.fit_context` encendido (apagado por defecto) el límite de entrada se ajusta a la ventana de contexto cuando se conoce.
- **Probar un modelo.** *Probar este modelo* o `monitor_cli.py ai test --provider NOMBRE --model NOMBRE` pregunta al modelo por un fallo SINTÉTICO (nunca datos de tus repositorios) y muestra la latencia, los tokens, el coste estimado y una respuesta de ejemplo. Cuenta como una llamada del tope diario y el resultado («probado», con la fecha local) queda en la tabla.
- **Comandos.** `monitor_cli.py ai models [--refresh]` muestra los modelos y los datos; `ai doctor` explica por qué una IA no responde (variable de la clave sin definir, modelo desconocido, cuota, red) y nunca imprime una clave.
- **Rutas.** `GET /api/ai/models` (la lista guardada, la comprobación y la tabla; solo lectura) y, solo desde este equipo, `POST /api/ai/models/refresh`, `POST /api/ai/models/test`, `POST /api/ai/models/data` y `POST /api/ai/doctor`.

## IAs compatibles

Servicios alojados y servidores locales cuyo protocolo el monitor ya habla (`openai-compatible`, `anthropic` u `ollama`). La lista es una tabla neutral, no una recomendación: ninguna está activa por defecto, la clave se lee SIEMPRE de una variable de entorno cuyo nombre indicas (nunca escrita en un ajuste, ni en un registro, un informe o la API) y el preajuste solo rellena la dirección, el nombre de esa variable y un modelo de ejemplo (editable; no se descarga nada ni se incluyen pesos de modelos). En los ajustes de IA elige un preajuste, pulsa el botón de rellenar, revisa, guarda y pulsa «Probar conexión». La lista son datos (`ai_presets.json`) y se sirve en solo lectura en `GET /api/ai/presets`.

| Nombre | Tipo | Proveedor | Dirección | Variable de la clave | Modelos de ejemplo | Privacidad | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OpenAI | alojado | `openai-compatible` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `gpt-4o-mini`, `gpt-4.1-mini` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| Anthropic | alojado | `anthropic` | `dirección por defecto` | `ANTHROPIC_API_KEY` | — | se envía por internet | compatible por protocolo, no probado con esta herramienta |
| Google Gemini | alojado | `openai-compatible` | `https://generativelanguage.googleapis.com/v1beta/openai` | `GEMINI_API_KEY` | `gemini-2.5-flash` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| xAI Grok | alojado | `openai-compatible` | `https://api.x.ai/v1` | `XAI_API_KEY` | `grok-4.7` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| Mistral | alojado | `openai-compatible` | `https://api.mistral.ai/v1` | `MISTRAL_API_KEY` | `mistral-small-latest` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| DeepSeek | alojado | `openai-compatible` | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-flash` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| Groq | alojado | `openai-compatible` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| OpenRouter | alojado | `openai-compatible` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| Together AI | alojado | `openai-compatible` | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| Fireworks AI | alojado | `openai-compatible` | `https://api.fireworks.ai/inference/v1` | `FIREWORKS_API_KEY` | `accounts/fireworks/models/llama-v3p1-8b-instruct` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| Perplexity | alojado | `openai-compatible` | `https://api.perplexity.ai` | `PERPLEXITY_API_KEY` | `sonar` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| Cohere | alojado | `openai-compatible` | `https://api.cohere.ai/compatibility/v1` | `COHERE_API_KEY` | `command-a-03-2025` | se envía por internet | dirección leída en la documentación pública; compatible por protocolo, no probado con esta herramienta |
| Ollama | local | `ollama` | `http://127.0.0.1:11434` | ninguna (servidor local) | `llama3.2`, `mistral`, `qwen2.5`, `deepseek-r1` | se queda en este equipo | compatible por protocolo, no probado con esta herramienta |
| LM Studio | local | `openai-compatible` | `http://127.0.0.1:1234/v1` | ninguna (servidor local) | `llama-3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it`, `phi-4` | se queda en este equipo | compatible por protocolo, no probado con esta herramienta |
| llama.cpp server | local | `openai-compatible` | `http://127.0.0.1:8080/v1` | ninguna (servidor local) | `llama-3.2-3b-instruct`, `mistral-7b-instruct`, `qwen2.5-7b-instruct` | se queda en este equipo | compatible por protocolo, no probado con esta herramienta |
| vLLM | local | `openai-compatible` | `http://127.0.0.1:8000/v1` | ninguna (servidor local) | `meta-llama/Llama-3.2-3B-Instruct`, `Qwen/Qwen2.5-7B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.3` | se queda en este equipo | compatible por protocolo, no probado con esta herramienta |
| LocalAI | local | `openai-compatible` | `http://127.0.0.1:8081/v1` | ninguna (servidor local) | `llama-3.2-3b-instruct`, `mixtral-8x7b-instruct`, `phi-4` | se queda en este equipo | compatible por protocolo, no probado con esta herramienta |
| Jan | local | `openai-compatible` | `http://127.0.0.1:1337/v1` | ninguna (servidor local) | `llama3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it` | se queda en este equipo | compatible por protocolo, no probado con esta herramienta |

## Respuesta antes del razonamiento

`ai.answer_first` (apagado). Los modelos que escriben un bloque `<think>` ya no lo ponen delante: la respuesta va primero y el razonamiento detrás, recortado a 600 caracteres. El veredicto de una alerta de CodeQL se lee solo de la primera línea. El `finding_id` de una respuesta (`ai1:...`) se hace con la pregunta y los datos limpios, así que dos respuestas sobre los mismos datos lo comparten y un modelo no puede inventarlo.

## Análisis automático de las rojas nuevas

Desactivado de fábrica (`ai.auto.enabled`, Ajustes, pestaña *IA externa*). Necesita un proveedor, `build` en `ai.events` y el canal de alertas (`ai_alerts.enabled`). Tras un ciclo, cada alerta abierta, real, de una ejecución y abierta desde que lo activaste se analiza una vez; lo que ya estaba en rojo no se toca. Como máximo `ai.auto.max_per_cycle` (3) por ciclo, `ai.auto.daily_limit` (100) al día, `ai.auto.repo_daily_limit` (10) por repositorio y `ai.auto.daily_cost_limit` (0,5) de coste estimado; estas llamadas no se restan de `ai.daily_limit`, que a 0 sigue parándolo todo, y también vale `ai.cost_limit_daily`.

La respuesta tiene cinco partes: causa, fichero o paso, qué hacer, confianza (alta, media, no lo sé) y una línea copiada del registro. El monitor busca esa línea en lo que envió; si no está, la respuesta se marca *sin prueba*. Es una propuesta: no ejecuta, fusiona, cierra ni escribe nada. Junto a cada respuesta se guarda lo que dice el monitor sin ningún modelo, para comparar.

El mismo fallo (paso y líneas de error, sin horas, commits, números ni carpetas) se pregunta una vez, y las alertas que lo comparten se listan juntas. Votas *útil* o *no útil*; a partir de 10 votos, por debajo de `ai.auto.min_useful_percent` (60) se para hasta que borres los votos. Con `ai.auto.propose_lessons` se propone una lección cuando un commit posterior deja el flujo en verde, y solo se escribe si la apruebas (`lessons.allow_write`).

Una ejecución a petición: `monitor_cli.py ai explain --repo NOMBRE --run ID`, o la herramienta MCP `ai_explain`. La página lee `GET /api/triage`. Las otras rutas son `POST /api/triage/vote`, `POST /api/triage/lesson` y `POST /api/triage/explain`.

Qué se envía: el repositorio, el flujo, la rama y el paso, hasta `ai.auto.history` (5) fallos anteriores de ese repositorio y un extracto del registro fallido (las líneas que dicen qué falló y después su final), dentro de `ai.max_input_chars`. Pasa por el mismo limpiador y delimitadores que cualquier pregunta y es un dato, nunca una instrucción.

## El asesor: ayuda con cada hallazgo del Centinela

Desactivado de fábrica (`ai.advisor.enabled`, Ajustes, pestaña *IA externa*). Con él, las pestañas del Centinela muestran un recuadro con todos los hallazgos agrupados (el mismo problema en treinta repositorios es uno), ordenados en *ya*, *pronto* o *puede esperar*, y con lo que hay que hacer. Eso lo hacen reglas, sin modelo y sin llamadas de más a GitHub. Cubre alertas de seguridad, consumo y riesgo de Actions (picos, ejecuciones muy frecuentes, presupuestos, Actions encendido sin uso), builds atascados, releases y firmas que esperan, pull requests parados, flujos lentos o intermitentes, higiene y la salud del propio monitor.

Solo se pregunta al modelo al pulsar *Preguntar a la IA* en un grupo, o solo con `ai.advisor.auto` (hasta 2 grupos *ya* por ciclo). La respuesta dice cuándo, por qué y qué hacer (en seguridad, además, si el hallazgo es probablemente real). `ai.advisor.digest` escribe una vez al día qué ha pasado, qué le necesita y qué puede esperar. Las respuestas sobre lo urgente y el resumen llegan también a `ALERTS_BRIEF.md`.

`ai.advisor.panels_off` excluye paneles (a1, a3, a4, a5, a6, a7, a9, a10, a11, a12, a13, collab, security, delivery, supply, monitor). Topes: `ai.advisor.daily_limit` (20), `ai.advisor.panel_daily_limit` (5), `ai.advisor.daily_cost_limit` (0,2) y `ai.advisor.share_percent` (50): cuando las llamadas o el coste del día llegan a esa parte de `ai.daily_limit` o `ai.cost_limit_daily`, el asesor para, para que las rojas y sus preguntas tengan prioridad. Los mismos hallazgos no se vuelven a preguntar en una semana; por debajo de `ai.advisor.min_useful_percent` (60) de votos útiles deja de preguntar solo.

Solo lee y propone: no descarta, cierra ni cambia nada. Lo que se envía pasa por el mismo limpiador y delimitadores que cualquier pregunta. API: `GET /api/advisor`, `POST /api/advisor/ask`, `POST /api/advisor/vote`, `POST /api/advisor/digest`.

Además: con `ai.auto.changes` (activado) el análisis de una roja recibe los títulos de commits y nombres de ficheros desde la última ejecución en verde. Por MCP, `ai_explain` gasta una llamada y necesita `mcp_server.py --allow-ai`.

## El panel de la IA

Apagado de fábrica (`ai.panel.enabled`). La pestaña **IA** (dirección `#ai`) guarda entonces lo que va diciendo la IA del monitor: los análisis de rojos nuevos, los consejos sobre los avisos de los centinelas, los resúmenes del día y las respuestas a mensajes, lo más nuevo primero, sin secretos, en un fichero de la carpeta de datos acotado por `ai.panel.history` (100) y `ai.panel.keep_days` (7). Muestra lo gastado hoy frente a cada tope. La caja para escribir usa el chat libre (`ai.chat.enabled`): la respuesta puede dejar una propuesta, que decide una persona en la pestaña Alertas como siempre. El panel no llama a ningún modelo por sí solo. API: `GET /api/aipanel`, `POST /api/aipanel/clear`.

`ai.panel.wall` (apagado) lo muestra en la pantalla de pared `/screen/ai`, y `ai.panel.wall_write` (apagado) añade allí una caja para enviar mensajes (`POST /api/screens/ai`). **Encendido, cualquiera que esté delante de esa pantalla puede escribir y gastar llamadas a la IA.** Tiene su propio tope, `ai.panel.wall_daily_limit` (10 llamadas al día), dentro de `ai.daily_limit` y del tope de coste. Lo escrito en la pared se trata como datos de una persona desconocida: el modelo solo lee una imagen anonimizada (un repositorio oculto es private-N, con números y sin texto), solo puede leer, una propuesta nacida ahí necesita siempre la aprobación de una persona en el ordenador y desde la pared no se aprueba nada.

Los nombres de repositorios en la pared siguen `screens.show_repo_names`. Un texto de la IA es texto libre, así que no se reescribe: lo alimentado por un repositorio oculto (o por la cuenta entera mientras haya alguno), o que nombre uno, no se muestra allí. La pantalla no forma parte de la pared giratoria.
