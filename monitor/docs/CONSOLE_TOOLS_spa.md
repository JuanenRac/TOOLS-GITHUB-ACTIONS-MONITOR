<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](CONSOLE_TOOLS.md) | **🇪🇸 Español** | [🇫🇷 Français](CONSOLE_TOOLS_fra.md) | [🇮🇹 Italiano](CONSOLE_TOOLS_ita.md) | [🇩🇪 Deutsch](CONSOLE_TOOLS_deu.md) | [🇨🇳 简体中文](CONSOLE_TOOLS_zho.md) | [🇯🇵 日本語](CONSOLE_TOOLS_jpn.md) | [🇵🇹 Português](CONSOLE_TOOLS_por.md)

# Herramientas de consola: linter de workflows y vista de consola

Dos herramientas de línea de comandos, opcionales. El monitor no necesita ningún paquete; la vista de consola usa Rich cuando la pides.

## El linter de workflows: `bin/lint_workflows.py`

- `py -3 bin/lint_workflows.py [RUTA ...] [--json] [--fail-on info|warn|bad]` revisa `.github/workflows/*.yml` antes de subir. Sin ruta mira la carpeta actual. Solo abre archivos. `--remote PROPIETARIO/REPO` (repetible) lee los ficheros de workflow de un repositorio desde GitHub con `gh`, sin clon, y dice por qué cuando no puede (SSO sin autorizar, sin acceso).
- `--remote OWNER/REPO --anon` lee un repositorio PÚBLICO (el de un tercero, por ejemplo) sin ninguna credencial, cuando `lint.anonymous_public` está activada (desactivada por defecto): el listado de la carpeta de workflows es una petición anónima y cada fichero viene de `raw.githubusercontent.com`, que no gasta nada de la cuota de tu token. Un fichero que no cambió no se vuelve a leer, uno de más de 256 KiB se salta, un repositorio privado o inexistente dice «no encontrado» (nunca «limpio») y un monitor aislado de la red nunca lee. Nunca se envía una cabecera con un secreto.
- Reglas (cada una se puede apagar y cambiar de gravedad en la pestaña Configuración, subpestaña Linter de workflows): `unpinned_uses` (una acción sin fijar a un SHA de commit completo), `permissions` (sin bloque `permissions:`, o `write-all`), `secrets_in_clear` (algo que parece un token o clave escrito en el archivo), `injection` (texto de un tercero pegado en un script `run:`) y `pr_target` (`pull_request_target` con descarga del código del pull request).
- Reglas opcionales, desactivadas hasta que las actives: `no_timeout` (un job sin `timeout-minutes`), `secrets_inherit` (`secrets: inherit` en una llamada a un workflow reutilizable), `own_action_main` (una acción de tu propia cuenta que sigue `@main`) y `permissions_top` (sin bloque `permissions:` al principio del fichero aunque los jobs tengan el suyo). `unpinned_uses` indica si la acción es tuya o de un tercero (`lint.own_owners`), y `lint.unpinned_own` puede rebajar u ocultar las tuyas.
- Cada hallazgo lleva su regla, categoría, rango de líneas y columnas, gravedad y, aparte, confianza, lo encontrado y lo esperado, un extracto corto (vacío si la línea pudiera contener un secreto) y una huella que sobrevive a los cambios en otras partes del fichero. `--json` lo da todo; `--details` lo muestra, con la forma de arreglar la regla, bajo cada hallazgo. Lo que diga el fichero (el detalle, el tipo, el nombre) se muestra de forma segura en cada formato: el texto y la plantilla escriben como `\uXXXX` los caracteres de control, invisibles o que cambian la dirección, JSON los escribe como escapes y la anotación de GitHub nunca lo lleva. `--details` termina con la página que explica la regla, para que una persona compruebe la afirmación por sí misma; `{link}` la da a una plantilla y la anotación termina con ella.
- La regla informativa `archived_action` (desactivada hasta que la active; necesita GitHub): lista las acciones y flujos reutilizables de GitHub que usan los ficheros cuyo repositorio está **archivado** y, con `lint.maintenance.inactive` activado, los que no reciben cambios desde hace `lint.maintenance.inactive_years` años (2 por defecto). Consulta a GitHub una vez por acción (`--check-actions` y `--inactive-years N` lo hacen desde la línea de comandos; el monitor lee con su propia cuota, como máximo `lint.maintenance.max_calls_per_tick` acciones por análisis, y conserva cada respuesta `lint.maintenance.refresh_seconds`). Solo informa: es siempre de nivel de información, nunca hace fallar `--fail-on` ni cambia el código de salida. Si no se puede llegar a GitHub, las acciones no se juzgan, no se avisa de ellas y la salida dice cuántas no se pudieron leer.
- El código de salida es 1 cuando un hallazgo alcanza `--fail-on` (por defecto `bad`), así que sirve de hook previo al push. Cuando el monitor ve tus clones, añade además una línea al parte diario. Con `--remote`, el código de salida es 2 cuando un repositorio no se pudo leer (no existe o el token no lo ve, SSO sin autorizar, sin red) o su nombre no es `OWNER/REPO`: un repositorio que no se leyó nunca se da por limpio. Lo mismo vale para una carpeta o fichero que nombres y no exista, y para un fichero de workflow que no se pueda leer: se nombra en la salida de errores, los demás se comprueban igualmente y el código de salida es 2.
- Política como código (`lint.policy.enabled`, apagado por defecto): el monitor aplica `config/lint_policy.json` de su propia carpeta, nunca un fichero del repositorio analizado: gravedad y activación por regla, cambios para los repositorios que encajan en un patrón y exenciones con su motivo. Un fichero con cualquier error no se aplica en absoluto y el panel del linter dice por qué. Ejemplo: `monitor/assets/examples/lint_policy.example.json`.
- Un valor que parece un secreto se clasifica sin imprimirlo ni guardarlo nunca: un formato de token conocido o una cadena larga de alta entropía es grave (`bad`), un relleno legible como `placeholder`, `dummy`, `changeme` o `ci` es solo información, cualquier otra cosa es un aviso, y `${{ secrets.X }}`, `${X}` o un valor vacío no es hallazgo. Para silenciar un hallazgo escribe un comentario en su línea o en la anterior: `# monitor-lint: ignore secrets_in_clear porque es un relleno para docker compose config` (un nombre de regla o `all`); o apunta patrones `repositorio:archivo:regla`, con `*`, en el ajuste `lint.ignore`.


## La vista de consola: `bin/tui.py`

- `pip install rich` y después `py -3 bin/tui.py [--port 8765] [--refresh 5] [--once] [--theme dark|light]`. Dibuja una cuadrícula en vivo con lo que corre, los workflows en rojo, la cola de firma y el parte, leídos del monitor en marcha en `127.0.0.1` (no gasta cuota de GitHub).
- Es de solo lectura: no hay tecla que relance, cierre o escriba nada. Sin Rich dice cómo instalarlo y sale con código 3; el monitor y sus pruebas nunca necesitan Rich.
- La aplicación interactiva de terminal `bin/tui_textual.py` (`pip install textual`; añade `--lite` para la edición lite) edita en la pestaña Ajustes los ajustes simples de los grupos que lista, las **listas** (elementos separados por comas: `a, b, c`) y los **mapas de números** (`name=3, other=5`); el servidor vuelve a comprobar cada valor, y las opciones de seguridad solo se cambian en la página.

## Reglas de ataque del linter de workflows

Reglas opcionales sobre ataques reales, todas apagadas hasta que las enciendes en la pestaña Ajustes (subpestaña del linter de workflows) o con `lint.rules.<rule>.enabled`. Solo leen el texto de los ficheros de workflow: no llaman a nada ni escriben nada. Enciende las que te importen y calla un hallazgo concreto con `# monitor-lint: ignore <rule>`.

`--use-settings`: aplica los ajustes de lint de actions_monitor.json (reglas opcionales, listas, exclusiones); sin ella la orden usa los valores por defecto.

`--log FILE`: lee el registro de una ejecución (un fichero, o - para la entrada estándar) con las reglas que leen registros; necesita --use-settings y la regla activada; repítela para varios registros

`--ledger FILE`: fichero donde se recuerdan los commits de las etiquetas y ramas vistas en los registros (la regla mutable_ref_moved lo necesita); sustituye a lint.ledger_file

`--oidc-inventory`: lista, en JSON, los trabajos de los workflows que toman credenciales de la nube por OIDC, con el sujeto que debe aceptar la política de confianza (no se comprueba ni se pregunta nada)

`--make-lock PATH`: imprime el fichero de bloqueo (.github/workflows.lock.json) de los workflows de RUTA: el commit de cada acción sale de su referencia, de los registros dados con --log o, con --resolve, de GitHub

`--resolve`: con --make-lock, pregunta a GitHub el commit y el número de repositorio de las referencias que nada más resuelve (dentro del tope de llamadas; nunca en un equipo aislado)

- `hidden_unicode` (`lint.rules.hidden_unicode.enabled`): caracteres invisibles o bidireccionales en el fichero. Bórralos: el fichero debe leerse igual para una persona que para el corredor.
- `self_hosted_fork` (`lint.rules.self_hosted_fork.enabled`): un corredor autoalojado ejecuta pull requests de forks. Usa un corredor de GitHub para las pull requests, o exige aprobación y usa corredores desechables.
- `cache_poisoning` (`lint.rules.cache_poisoning.enabled`): una clave de caché usa texto que controla un fork. Forma la clave con los ficheros de bloqueo y el sistema, nunca con la rama o el título de una pull request.
- `fork_artifact` (`lint.rules.fork_artifact.enabled`): se usa con privilegios un artefacto de otra ejecución. Trátalo como no fiable: descomprímelo aparte, comprueba su contenido y no lo ejecutes nunca.
- `unsafe_pr_checkout` (`lint.rules.unsafe_pr_checkout.enabled`): allow-unsafe-pr-checkout deja entrar código de una pull request. Quítalo, o lleva el trabajo a una ejecución de pull_request sin secretos.
- `bot_condition` (`lint.rules.bot_condition.enabled`): una condición se fía del nombre de un bot. Comprueba quién abrió la pull request (user.login) y el evento, no el último actor.
- `input_injection` (`lint.rules.input_injection.enabled`): una entrada de la ejecución se pega dentro de un guion. Pasa el valor por env: y entrecomilla la variable en el guion.
- `env_file_write` (`lint.rules.env_file_write.enabled`): un guion escribe GITHUB_ENV o GITHUB_PATH con datos de fuera. Valida el valor antes de escribirlo, o usa una salida del paso.
- `agent_surface` (`lint.rules.agent_surface.enabled`): un agente de IA o su configuración se pueden dirigir desde fuera. Da a los agentes solo texto fiable y no escribas su configuración desde un workflow.
- `checkout_credentials` (`lint.rules.checkout_credentials.enabled`): checkout deja el token en la carpeta del repositorio. Pon persist-credentials: false salvo que un paso posterior tenga que empujar.
- `static_cloud_key` (`lint.rules.static_cloud_key.enabled`): una clave de nube de larga duración en vez de OpenID Connect. Usa role-to-assume con id-token: write y borra la clave guardada.
- `github_app_scope` (`lint.rules.github_app_scope.enabled`): un token de GitHub App con todos los permisos o sin revocar. Pide solo los permisos necesarios (permission-*) y deja que el token se revoque.
- `secret_in_command` (`lint.rules.secret_in_command.enabled`): un secreto se pega dentro de una orden. Pásalo por env: o por la entrada estándar, nunca como texto de la orden.
- `secret_build_arg` (`lint.rules.secret_build_arg.enabled`): un secreto va en un argumento de construcción de una imagen. Los argumentos quedan dentro de la imagen: usa secretos de construcción.
- `context_dump` (`lint.rules.context_dump.enabled`): se vuelcan todos los secretos o un contexto entero. Nombra solo el secreto que necesitas y no serialices nunca un contexto.
- `debug_access` (`lint.rules.debug_access.enabled`): queda abierta una sesión de depuración o una consola remota. Quita el paso o la variable de depuración cuando encuentres el fallo.
- `publish_job` (`lint.rules.publish_job.enabled`): un trabajo publica sin entorno protegido, o compila en el mismo trabajo. Pon un entorno al trabajo que publica y compila en un trabajo sin secretos.
- `pipe_to_shell` (`lint.rules.pipe_to_shell.enabled`): una descarga se ejecuta directamente en un intérprete. Descarga a un fichero, comprueba su resumen o firma y después ejecútalo.
- `unpinned_image` (`lint.rules.unpinned_image.enabled`): una imagen de contenedor sin fijar por resumen. Escribe la imagen como nombre@sha256:... para que una etiqueta movida no la cambie.
- `unlocked_install` (`lint.rules.unlocked_install.enabled`): una instalación que no sigue un fichero de bloqueo. Instala desde el fichero de bloqueo, fija las dependencias a un commit y omite los guiones de instalación.
- `masked_failure` (`lint.rules.masked_failure.enabled`): un fallo queda oculto y la ejecución sigue en verde. Quita continue-on-error o || true, o comprueba el resultado en un paso posterior.
- `write_unused` (`lint.rules.write_unused.enabled`): un trabajo pide permiso de escritura y sus pasos solo leen. Dale solo lectura, o lleva el paso que escribe al trabajo que lo necesita.
- `static_publish_credential` (`lint.rules.static_publish_credential.enabled`): un paquete se publica con una credencial guardada. Usa la publicación de confianza con id-token: write y borra la credencial guardada.
- `unmasked_secret` (`lint.rules.unmasked_secret.enabled`): un secreto se lee campo a campo y sus partes no quedan enmascaradas. Guarda cada valor como un secreto propio, o enmascáralo antes de usarlo.
- `obfuscated_code` (`lint.rules.obfuscated_code.enabled`): se descodifica un texto codificado y se ejecuta. Deja el guion legible en el repositorio y ejecuta ese fichero.
- `with_injection` (`lint.rules.with_injection.enabled`): texto de fuera se pega en una entrada que la acción ejecuta. Pasa el valor por env: y entrecomilla la variable.
- `privilege_escalation` (`lint.rules.privilege_escalation.enabled`): un paso abre en la máquina más acceso del que necesita. Evita --privileged, el socket de Docker, el modo 777 y sudo sin contraseña.
- `secret_egress` (`lint.rules.secret_egress.enabled`): un paso con un secreto envía datos a otro equipo. Comprueba que el equipo es el tuyo y el esperado; no des secretos a los pasos que lo llaman.
- `fork_code_with_secrets` (`lint.rules.fork_code_with_secrets.enabled`): una ejecución con privilegios trae una pull request a un trabajo con secretos. Separa el trabajo: compila la pull request sin secretos y úsalos en otro trabajo.
- `moving_pr_ref` (`lint.rules.moving_pr_ref.enabled`): el checkout sigue una referencia de pull request que puede moverse tras la aprobación. Trae el SHA exacto del commit revisado.
- `no_concurrency` (`lint.rules.no_concurrency.enabled`): un workflow que publica no tiene grupo de concurrencia. Añade un grupo de concurrencia para que dos publicaciones no se solapen.
- `deprecated_runner_syntax` (`lint.rules.deprecated_runner_syntax.enabled`): se usa una orden de workflow retirada o insegura. Escribe en GITHUB_OUTPUT, GITHUB_STATE, GITHUB_ENV o GITHUB_PATH.
- `adhoc_install` (`lint.rules.adhoc_install.enabled`): se instala un paquete por su nombre, sin versión ni manifiesto. Decláralo en un manifiesto con la versión bloqueada, o fija la versión.
- `tainted_output` (`lint.rules.tainted_output.enabled`): un guion usa una salida que lleva texto de fuera. Pasa la salida por env: y entrecomilla la variable.
- `build_of_fork_code` (`lint.rules.build_of_fork_code.enabled`): se compila o ejecuta con privilegios el código de una pull request. Compílalo en una ejecución de pull_request, que no tiene secretos.
- `mutable_remote_code` (`lint.rules.mutable_remote_code.enabled`): un guion lee un fichero de una rama o de la última publicación. Usa la URL de un commit o de una versión y comprueba su resumen.
- `unsigned_release` (`lint.rules.unsigned_release.enabled`): se publica una versión sin firma ni atestación. Firma los ficheros o añade una atestación de compilación.
- `app_key_in_pr` (`lint.rules.app_key_in_pr.enabled`): la clave privada de una GitHub App está al alcance de una ejecución de pull request. Guarda la clave en un entorno protegido al que las pull requests no lleguen.
- `sha_without_version` (`lint.rules.sha_without_version.enabled`): una acción fijada a un commit sin nota de versión. Añade la versión como comentario tras el SHA del commit.
- `broad_trigger` (`lint.rules.broad_trigger.enabled`): el disparador arranca con más eventos de los que necesita. Limítalo con branches o types.
- `unknown_needs` (`lint.rules.unknown_needs.enabled`): un trabajo espera o lee un trabajo que no existe. Nombra en needs un trabajo que exista y añade a needs todo trabajo que se lea.
- `unknown_step_ref` (`lint.rules.unknown_step_ref.enabled`): una expresión lee un paso que no está en el trabajo. Pon ese id al paso o corrige el nombre en la expresión.
- `duplicate_step_id` (`lint.rules.duplicate_step_id.enabled`): dos pasos de un trabajo tienen el mismo id. Da a cada paso su propio id.
- `invalid_cron` (`lint.rules.invalid_cron.enabled`): una programación que GitHub no puede cumplir tal como está escrita. Usa cinco campos válidos y deja al menos cinco minutos entre ejecuciones.
- `outdated_action` (`lint.rules.outdated_action.enabled`): una acción popular en una versión que usa un Node retirado. Pasa a una versión mayor actual de la acción.
- `typosquat_action` (`lint.rules.typosquat_action.enabled`): el propietario o el nombre de la acción se diferencia en una letra de uno popular. Comprueba el propietario y el nombre letra a letra antes de fiarte.
- `forbidden_action` (`lint.rules.forbidden_action.enabled`): una acción que tus listas no permiten. Usa una acción permitida o añádela a lint.actions.allowed tras revisarla. (`lint.actions.allowed`, `lint.actions.forbidden`)
- `cache_write_privileged` (`lint.rules.cache_write_privileged.enabled`): una ejecución con privilegios o que publica escribe en la caché. Ahí solo lee la caché (cache-mode: read o lookup-only: true), o no la uses.
- `unnamed_definition` (`lint.rules.unnamed_definition.enabled`): un workflow o un trabajo sin nombre. Ponle un nombre que diga lo que hace.
- `dynamic_vars` (`lint.rules.dynamic_vars.enabled`): el nombre de una variable se construye al ejecutar. Nombra cada variable que lees en vez de indexar vars.
- `escalation_pair` (`lint.rules.escalation_pair.enabled`): un evento que puede lanzar cualquiera, con permiso de escritura y un secreto guardado a la vez. Sepáralo: la parte abierta sin secretos ni escritura, la privilegiada tras una aprobación.
- `dependabot_exec` (`lint.rules.dependabot_exec.enabled`): Dependabot puede ejecutar código de los paquetes que actualiza. Pon insecure-external-code-execution en deny.
- `repo_jacking` (`lint.rules.repo_jacking.enabled`): el propietario de la acción ya no existe o el repositorio cambió de nombre. Comprueba quién responde hoy con ese nombre y fija el repositorio real a un commit.
- `ref_version_mismatch` (`lint.rules.ref_version_mismatch.enabled`): el commit fijado no es la versión que dice su comentario. Fija el commit de esa etiqueta o corrige el comentario.
- `impostor_commit` (`lint.rules.impostor_commit.enabled`): el commit fijado no está en una etiqueta, punta de rama ni en la rama principal. Puede existir solo en un fork: fija el commit de una etiqueta publicada.
- `false_green` (`lint.rules.false_green.enabled`): un verde que puede mentir: una orden, una opción o un trabajo final que ignora el fallo. Deja que el fallo llegue al resultado del paso, o lee el resultado de los trabajos que necesita.
- `artifact_retention` (`lint.rules.artifact_retention.enabled`): un workflow que publica guarda sus artefactos el tiempo por defecto. Pon retention-days en cada artefacto que subas.
- `image_registry` (`lint.rules.image_registry.enabled`): un workflow que publica envía o inicia sesión en un registro de imágenes no permitido. Usa un registro permitido o añade este a lint.allowed_registries.
- `workflow_owners` (`lint.rules.workflow_owners.enabled`): ningún propietario de código revisa los cambios de los workflows. Da un propietario a .github/ en CODEOWNERS y exige su revisión.
- `bot_automerge` (`lint.rules.bot_automerge.enabled`): un workflow fusiona las PR de un bot sin esperar las comprobaciones ni limitar la actualización. Usa auto-merge con comprobaciones obligatorias, nunca --admin, y limítalo por tipo de actualización.
- `moving_tag` (`lint.rules.moving_tag.enabled`): una acción se nombra con una etiqueta o rama que se mueve por diseño. Fíjala a un commit o, al menos, a una versión publicada.
- `tag_pin` (`lint.rules.tag_pin.enabled`): todo por digest: una acción no está fijada a un commit. Fíjala a un commit; apunta en lint.tag_required las acciones que exigen etiqueta.
- `package_registry` (`lint.rules.package_registry.enabled`): un gestor de paquetes del repositorio tiene un ajuste de registro inseguro. Usa https, toma los tokens del entorno y un solo índice.
- `package_lifecycle` (`lint.rules.package_lifecycle.enabled`): un fichero del repositorio ejecuta código al instalar los paquetes. Revisa qué ejecuta e instala sin scripts donde puedas.
- `package_cooldown` (`lint.rules.package_cooldown.enabled`): el gestor de paquetes toma una versión nada más publicarse. Pon una antigüedad mínima de publicación en su configuración.
- `lockfile_integrity` (`lint.rules.lockfile_integrity.enabled`): falta un fichero de bloqueo o un paquete suyo no tiene suma de comprobación. Guarda un lockfile con suma para cada paquete, descargado por https.
- `versioned_binary` (`lint.rules.versioned_binary.enabled`): hay un binario compilado guardado en el repositorio. Compílalo en CI o apúntalo en lint.allowed_binaries con su sha256.
- `sts_policy` (`lint.rules.sts_policy.enabled`): una política de octo-sts es demasiado amplia, concede escritura o falta para un workflow que la pide. Pon un subject exacto, concede lo justo y guarda una política por cada identidad usada.
- `self_repository` (`lint.rules.self_repository.enabled`): un workflow llama a su propio repositorio por nombre completo y referencia. Usa la forma local ./ruta para ejecutar el mismo commit.
- `dependabot_cooldown` (`lint.rules.dependabot_cooldown.enabled`): Dependabot propone versiones nada más publicarse. Añade un cooldown a cada ecosistema de dependabot.yml.
- `evil_merge` (`lint.rules.evil_merge.enabled`): un commit de fusión cambia un fichero en el que no había conflicto. Mira qué añadió la fusión y lleva los cambios reales a un commit revisado.
- `compromised_action` (`lint.rules.compromised_action.enabled`): una acción que se sabe que fue comprometida. Fíjala a un commit revisado por ti o sustitúyela, y rota los secretos que sus ejecuciones pudieron leer.
- `advisory_action` (`lint.rules.advisory_action.enabled`): la versión de una acción tiene un aviso de seguridad publicado. Pasa a la versión corregida que indica el aviso y rota los secretos si lo pide.
- `composite_action` (`lint.rules.composite_action.enabled`): una acción compuesta usa, por dentro, una acción sin fijar. Elige una acción que fije lo que usa o pídeselo a su autor.
- `fresh_action` (`lint.rules.fresh_action.enabled`): una versión de una acción publicada hace pocos días. Espera a que pase el periodo de enfriamiento y fíjala por commit.
- `missing_action` (`lint.rules.missing_action.enabled`): la referencia no contiene ninguna acción, o el repositorio de la acción se movió. Pon el propietario y repositorio actuales y una referencia que tenga action.yml.
- `lint.scripts.enabled`: con `hidden_unicode` activa, se leen también los scripts que ejecutan los workflows y los de `.github`.
- `no_actions_updates` (`lint.rules.no_actions_updates.enabled`): nada mantiene al día las actions del repositorio. Añade una entrada github-actions en .github/dependabot.yml, o usa Renovate.
- `unknown_key` (`lint.rules.unknown_key.enabled`): una clave que GitHub no conoce en ese sitio. Revisa la ortografía y la sangría de la clave.
- `invalid_matrix` (`lint.rules.invalid_matrix.enabled`): una matriz que GitHub no puede expandir. Da a cada eje una lista no vacía y excluye solo ejes que existan.
- `invalid_glob` (`lint.rules.invalid_glob.enabled`): un filtro de rama o ruta que no puede casar tal como está. Corrige el patrón; no combines un filtro con su forma -ignore ni uses solo negaciones.
- `action_metadata` (`lint.rules.action_metadata.enabled`): el action.yml de tu propia action está incompleto o anticuado. Ponle name, description y un runs.using admitido; cada paso run de una action compuesta necesita shell.
- `context_unavailable` (`lint.rules.context_unavailable.enabled`): un contexto que GitHub no ofrece en esa clave. Lleva el valor a una clave donde exista el contexto, o pásalo por env u outputs.
- `unknown_function` (`lint.rules.unknown_function.enabled`): una función que GitHub no tiene, o no en esa clave. Revisa el nombre; las funciones de estado van en if: y hashFiles en los pasos.
- `lint.evaluate.enabled`: las condiciones y valores de matrix escritos en el fichero quitan avisos de inyección imposibles.
- `unreachable_job` (`lint.rules.unreachable_job.enabled`): un job que ningún evento del workflow puede arrancar. Corrige su if: o el job del que depende, o bórralo.
- `attack_path` (`lint.rules.attack_path.enabled`): alguien de fuera tiene un camino desde un disparador hasta secretos, un token con escritura o tu runner. Rompe un eslabón: pon una puerta al job, no tomes su contenido o no dejes nada que alcanzar.
- `lint.simulate.enabled`: los avisos tras una puerta que alguien de fuera no puede pasar solo informan.
- `--questions` muestra por cada job quién puede arrancarlo, de quién toma contenido y si corre, marcando probado, supuesto o desconocido.
- `reusable_call` (`lint.rules.reusable_call.enabled`): una llamada a un workflow reutilizable no coincide con lo que este declara. Pasa solo entradas y secretos declarados, pasa los obligatorios y llama a un fichero con workflow_call.
- `undeclared_reference` (`lint.rules.undeclared_reference.enabled`): un workflow lee una entrada o un secreto que no declara. Decláralo en workflow_call o workflow_dispatch, o corrige el nombre.
- `unknown_with` (`lint.rules.unknown_with.enabled`): with: pasa una entrada que la action no declara. Usa una entrada de las que declara el action.yml de esa action.
- `--uses` muestra un registro por cada `uses:` (forma, ref, cómo está fijado, nota de versión). Lee el fichero por líneas: no ve un `uses:` hecho con anclas o mapas en una línea.
- `lint.local_actions.enabled`: las actions compuestas que usan los workflows se leen con las reglas activas.
- `lint.actions_table.enabled`: `config/lint_actions.json` = `{"version": 1, "oldest_major": {"owner/name": 3}}`.
- `actionlint` (`lint.rules.actionlint.enabled`): hallazgo de actionlint (instalado en este equipo). Sigue la explicación del código de actionlint.
- `zizmor` (`lint.rules.zizmor.enabled`): hallazgo de zizmor (instalado en este equipo). Sigue la explicación del código de zizmor.
- `shellcheck` (`lint.rules.shellcheck.enabled`): hallazgo de shellcheck (instalado en este equipo). Sigue la explicación del código de shellcheck.
- `--startup` ayuda con una ejecución que no arrancó (STARTUP_FAILURE): corren solo las reglas de validez, todas activas.
- `lint.strict_config.enabled`: las entradas de seguridad mal escritas y los patrones no válidos o desbocados se nombran en vez de descartarse.
- `image_index_digest` (`lint.rules.image_index_digest.enabled`): el digest de la imagen es el de una plataforma, no el del índice de su etiqueta. Fija el digest del índice (el de la etiqueta) para que cada arquitectura encuentre su imagen.
- `image_stale_digest` (`lint.rules.image_stale_digest.enabled`): la etiqueta de la imagen apunta ahora a otra imagen, o el registro ya no tiene ese digest. Vuelve a leer el digest de la etiqueta y actualiza la fijación, o elige una imagen que siga existiendo.
- `executed_sha` (`lint.rules.executed_sha.enabled`): una ejecución descargó una acción por etiqueta o rama: el registro dice qué commit ejecutó de verdad. Fija la acción al commit indicado, con la versión como comentario, y revisa ese commit una vez.
- `mutable_ref_moved` (`lint.rules.mutable_ref_moved.enabled`): una etiqueta o rama se resolvió a otro commit distinto del de la última vez que se leyó una ejecución. Trátalo como un posible ataque: compara los dos commits, fija el que revisaste y rota los secretos que esas ejecuciones pudieron leer.
- `unresolved_action` (`lint.rules.unresolved_action.enabled`): una ejecución no encontró una acción: el registro dice por qué (una referencia que no existe, un repositorio que se movió o desapareció). Pon el propietario y repositorio actuales (el registro o GitHub dicen adónde fue) y una referencia que exista; si desapareció, sustituye la acción.
- `oidc_exchange` (`lint.rules.oidc_exchange.enabled`): una ejecución no pudo canjear su token OIDC con la nube: el registro dice qué proveedor y qué tipo de fallo. Revisa tres cosas a la vez: id-token: write en el trabajo, la audiencia y el sujeto de la política de confianza (el registro muestra el que se envió).
- `oidc_identity` (`lint.rules.oidc_identity.enabled`): un trabajo toma credenciales de la nube por OIDC con un sujeto que es solo una rama o una pull request, no un entorno. Dale al trabajo un entorno con revisores obligatorios y haz que la política de confianza acepte solo repo:PROPIETARIO/REPO:environment:NOMBRE.
- `oidc_untrusted_action` (`lint.rules.oidc_untrusted_action.enabled`): una acción de terceros se ejecuta en un trabajo que puede pedir el token de identidad de la nube sin estar fijada por commit o sin un propietario de tu confianza. Nombra la acción por su commit completo y anota su propietario en lint.cloud_trust_owners cuando la hayas revisado; no se bloquea nada, lo demás solo se avisa.
- `oidc_subject` (`lint.rules.oidc_subject.enabled`): un trabajo toma credenciales de la nube por OIDC en un fichero que también se ejecuta con un evento que inician personas ajenas, o con el permiso del token dado a todo el fichero. Da id-token: write solo al trabajo que lo necesita, ponlo detrás de un entorno y deja fuera del fichero que toma credenciales de la nube los eventos que inician personas ajenas.
- `phone_home_action` (`lint.rules.phone_home_action.enabled`): una acción envía datos de la ejecución a un servicio de su autor. Asegúrate de que ese destino sea una decisión tuya: lee qué envía y anota las acciones que aceptas en lint.phone_home_allowed. Las copias de acciones que se mantienen al día con un original moviendo sus etiquetas van en `lint.phone_home_mirrors`: una referencia a una de ellas que no sea un commit se avisa con el tipo `mirror`.
- `workflow_lockfile` (`lint.rules.workflow_lockfile.enabled`): falta el fichero de bloqueo de los workflows, o no coincide con lo que usan los workflows. Crea .github/workflows.lock.json con lint-workflows --make-lock, revísalo en una pull request y renuévalo cuando cambie una acción.
  Clases (`kind`): `no_token_permission`, `trust_denied`, `provider_missing`, `audience_mismatch`, `permission_denied`, `token_expired`; el proveedor (aws, azure, gcp, octo-sts) y el sujeto que envió la ejecución van en el detalle.


## Acciones que envían datos (tabla incluida de `phone_home_action`)

| Acción | Host | Qué se envía | Licencia | Fuente |
|---|---|---|---|---|
| `step-security/harden-runner` | stepsecurity.io | lo que la ejecución hace en la red y en sus ficheros, para la página Insights del servicio | Apache-2.0 | https://github.com/step-security/harden-runner |
| `codecov/codecov-action` | codecov.io | los informes de cobertura y los datos del commit | MIT | https://github.com/codecov/codecov-action |
| `coverallsapp/github-action` | coveralls.io | los datos de cobertura de las pruebas | MIT | https://github.com/coverallsapp/github-action |
| `getsentry/action-release` | sentry.io | la versión y, si se pide, los mapas de código fuente | Apache-2.0 | https://github.com/getsentry/action-release |
| `ossf/scorecard-action` | securityscorecards.dev | los resultados del análisis, solo con `publish_results: true` | Apache-2.0 | https://github.com/ossf/scorecard-action |

La licencia es la que GitHub indica para el repositorio de la acción; la fuente es su página. La tabla es una lista de casos conocidos, no un análisis: de una acción que no está no se dice que sea limpia.


**Un repositorio que no has escrito tú.** `actionlint`, `zizmor` y `shellcheck` se buscan solo en las carpetas absolutas del PATH, nunca en la carpeta actual ni dentro del repositorio (en Windows solo `.exe`), no reciben ningún token ni otra credencial, ignoran los ficheros de configuración del repositorio y solo se encienden por su nombre (`--select`) o en los ajustes, no con `--init`. git se ejecuta con los programas de la configuración local apagados. Un enlace que sale de la carpeta no se entrega a nada. Se rechaza una expresión cuyas repeticiones pueden coger el mismo texto (`\s*\s*x`, `.*a.*b`). La regla `pr_target` ve también `"on":` entre comillas, `refs/pull/N/merge` y `git fetch`/`gh pr checkout` de la pull request. Una lectura que falla, y una regla encendida que no pudo ejecutarse (modo aislado o sin `--check-actions`), dan el veredicto `unknown` y código de salida 2 (la regla informativa `archived_action` solo dice lo que no pudo leer). Una referencia que GitHub no enseña a este token es `not_visible`; el fichero de bloqueo avisa además de `sha_moved` (la etiqueta o rama significa hoy otro commit) y `ref_gone`.

## Fichero de bloqueo de workflows (`workflow_lockfile`)

El fichero es `.github/workflows.lock.json` (JSON, como máximo 512 KiB). `lint-workflows --make-lock RUTA` imprime uno; guárdalo en el repositorio y revísalo como código. El formato de este fichero es provisional y propio hasta que exista uno oficial.

```json
{"format": 1, "locked_at": "YYYY-MM-DD", "actions": {"owner/action@v4": {"sha": "<40 hex>", "repo_id": 123456}}}
```

`format` es 1. `locked_at` es el día en que se hizo o renovó. Cada clave de `actions` es el texto de `uses:` tal como está escrito (en minúsculas; con la ruta de una acción en una carpeta y de un workflow reutilizable). `sha` es el commit que significaba la referencia. `repo_id` (opcional) es el número del repositorio: sobrevive a un cambio de nombre y cambia cuando otra persona borra el repositorio y lo vuelve a crear.

La regla señala: `missing` (hay acciones externas y no hay fichero), `unreadable`, `unlocked` (un `uses:` que no está en el fichero), `sha_moved`, `ref_gone`, `sha_mismatch` (una referencia que es un commit dice otro commit), `bad_entry`, `stale` (más antiguo que `lint.lock_max_age_days`), `unowned` (CODEOWNERS no cubre el fichero) y, preguntando a GitHub dentro de `lint.online.max_calls`, `repo_changed` o `repo_gone` (el número del repositorio no es el del fichero).

## Regla `container_input_name`: entradas con guion en una acción de contenedor

Opcional (`lint.rules.container_input_name.enabled`, apagada por defecto, gravedad `warn`). Para un repositorio que tiene una acción que se ejecuta en un contenedor (`runs.using: docker` en `action.yml`) busca la trampa de las entradas con guion: GitHub pasa `fail-on-findings` al programa como `INPUT_FAIL-ON-FINDINGS`, con los guiones, así que un script que lee `INPUT_FAIL_ON_FINDINGS` nunca ve el valor (y un modo que solo avisa deja de funcionar sin ruido). El hallazgo nombra el script, la línea y la entrada; también se nombra la forma de shell `$INPUT_FAIL-ON-FINDINGS` porque el shell corta el nombre en el guion. Lee el valor con `printenv` o desde el entorno de tu lenguaje.

## Seguridad del linter

Las expresiones que escribes se rechazan si pasan de 200 caracteres, repiten un grupo ya repetido, repiten una alternativa, usan referencias atrás o tienen más de cinco repeticiones. El monitor avisa de una entrada mal escrita de `lint.ignore`. Un fichero de workflow que es un enlace hacia fuera de la carpeta analizada no se lee.

## Sensibilidad y confianza

`--sensitivity auditor` (por defecto) lo muestra todo, `pedantic` omite la confianza baja, `regular` omite además la información. `--min-confidence medium` fija un mínimo. En el fichero de política: `sensitivity`, `min_confidence`.

## Ignorar y filtrar

`--ignore ci.yml:unpinned_uses:6` omite un sitio, `--exclude-path 'release*'` unos ficheros, `--exclude-message 'actions/'` hallazgos por su texto. La línea de comentario `# monitor-lint: ignore-file no_timeout` silencia una regla en todo el fichero.

## Línea base

Adopta el linter sin ruido: `--write-baseline lint_baseline.json` una vez y después `--baseline lint_baseline.json`. Un hallazgo se reconoce aunque el fichero se edite en otro sitio.

## Exenciones seguras

En el fichero de política, `"never_suppress": ["secrets_in_clear"]` mantiene visible una regla digan lo que digan comentarios, exenciones o filtros, y `"exempt_topics"` lista topics. Prueba antes una exención: `--preview-ignore ':release*:*'`.

## Grupos de reglas

Los grupos son `supply_chain`, `permissions`, `secrets`, `injection`, `triggers`, `reliability` y `maintenance`. Ejemplo: `--group secrets --breakdown`.

Más opciones de `lint_workflows.py`: `--check-with` (comprueba with: contra el action.yml de las actions; lee por gh los de terceros (como mucho 20 llamadas)); `--never-suppress RULE` (una regla que ningún filtro ni línea base puede ocultar); `--exempt-topic TOPIC` (con --remote: saltar los repositorios que tienen este topic); `--skip-group GROUP` (omitir este grupo de reglas).

## Primeros pasos

`--list-rules` muestra todas las reglas; `--select injection --select pr_target` ejecuta solo esas; `--repos-file repos.txt` lee varios repositorios; `--init lint_policy.json` escribe una primera política.

## Formatos de salida

`--format github` dentro de un workflow anota las líneas. `--template '{file}:{line} {rule}'` compone tu propia línea. `--policy-schema > lint_policy.schema.json` ayuda al editor.

## Resumen y pull requests

`--summary` explica la pasada. En la comprobación de un PR: `--changed-from origin/main`. Si git no puede comparar, el código de salida es 2, nunca un resultado limpio.

## De dónde salen los ficheros

`--root-aware` permite ejecutar el linter desde una subcarpeta. `--branches main --branches release` lee también esas ramas (git local, sin red); un hallazgo lista sus `branches`. Un ancla `&nombre` se juzga en su propia línea y sus usos `*nombre` salen en `alias_lines`.

## Quién puede iniciar un workflow y diferencias entre informes

Clases: `outsider`, `privileged`, `scheduled`, `manual`, `code`. `--trigger-class privileged` muestra solo workflows iniciados por esos eventos. `--report hoy.json` y luego `--explain-diff ayer.json hoy.json` dice qué cambió y por qué.

## Tus propias reglas

Activa `lint.policy.enabled` y `lint.rules.custom.enabled`, y en `config/lint_policy.json`: `"custom": [{"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "Fija la imagen del runner."}]`. El patrón es una expresión simple sobre una línea; uno arriesgado se rechaza con su motivo. Una IA nunca interpreta las reglas.

## Veredicto y modo solo asesor

`--decision` imprime `clear` (nada llega a aviso), `review` (avisos), `block` (un hallazgo grave) o `unknown` (algo no se leyó, así que no se afirma nada). `--advisory` lo imprime y termina siempre con 0: úsalo mientras adoptas el linter.

## Fuzzing del lector de workflows

`py -3 tools/fuzz_lint.py --seed 1234 --rounds 300` repite siempre las mismas entradas raras y se detiene con la semilla y la ronda del primer fallo. Un fuzzer guiado por cobertura usa `fuzz_one(data)`; sus ficheros están en `.clusterfuzzlite/`.

Una línea de miles de espacios se lee en tiempo lineal: el fuzzing descubrió que la búsqueda de `uses:` tardaba segundos con ella.
