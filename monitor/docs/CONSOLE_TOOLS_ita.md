<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](CONSOLE_TOOLS.md) | [🇪🇸 Español](CONSOLE_TOOLS_spa.md) | [🇫🇷 Français](CONSOLE_TOOLS_fra.md) | **🇮🇹 Italiano** | [🇩🇪 Deutsch](CONSOLE_TOOLS_deu.md) | [🇨🇳 简体中文](CONSOLE_TOOLS_zho.md) | [🇯🇵 日本語](CONSOLE_TOOLS_jpn.md) | [🇵🇹 Português](CONSOLE_TOOLS_por.md)

# Strumenti da console: linter dei workflow e vista console

Due strumenti a riga di comando, facoltativi. Il monitor in sé non richiede alcun pacchetto; la vista console usa Rich quando la richiedi.

## Il linter dei workflow: `bin/lint_workflows.py`

- `py -3 bin/lint_workflows.py [PERCORSO ...] [--json] [--fail-on info|warn|bad]` controlla `.github/workflows/*.yml` prima del push. Senza percorso guarda la cartella corrente. Apre solo file. `--remote PROPRIETARIO/REPO` (ripetibile) legge i file di workflow di un repository da GitHub con `gh`, senza clone, e dice perché quando non può (SSO non autorizzato, nessun accesso).
- `--remote OWNER/REPO --anon` legge un repository PUBBLICO (di terzi, per esempio) senza alcuna credenziale, quando `lint.anonymous_public` è attiva (disattivata per impostazione predefinita): l'elenco della cartella dei workflow è una richiesta anonima e ogni file arriva da `raw.githubusercontent.com`, che non consuma nulla della quota del tuo token. Un file invariato non viene riletto, un file oltre 256 KiB viene saltato, un repository privato o inesistente dice «non trovato» (mai «pulito») e un monitor isolato dalla rete non legge mai. Non viene mai inviata un'intestazione con un segreto.
- Regole (ognuna si può spegnere e cambiare di gravità nella scheda Impostazioni, sotto-scheda Linter dei workflow): `unpinned_uses` (una action non fissata a un SHA di commit completo), `permissions` (nessun blocco `permissions:`, o `write-all`), `secrets_in_clear` (ciò che sembra un token o una chiave scritti nel file), `injection` (testo di terzi incollato in uno script `run:`) e `pr_target` (`pull_request_target` con checkout del codice della pull request).
- Regole opzionali, spente finché non le attivi: `no_timeout` (un job senza `timeout-minutes`), `secrets_inherit` (`secrets: inherit` nella chiamata di un workflow riutilizzabile), `own_action_main` (un'azione del tuo account che segue `@main`) e `permissions_top` (nessun blocco `permissions:` in cima al file anche se i job hanno il proprio). `unpinned_uses` dice se l'azione è tua o di terzi (`lint.own_owners`), e `lint.unpinned_own` può abbassare o nascondere le tue.
- Ogni rilievo riporta regola, categoria, intervallo di righe e colonne, gravità e, a parte, affidabilità, ciò che è stato trovato e ciò che è atteso, un breve estratto (vuoto se la riga potesse contenere un segreto) e un'impronta che resiste alle modifiche in altri punti del file. `--json` dà tutto; `--details` lo mostra, con la correzione, sotto ogni rilievo. Ciò che dice il file (il dettaglio, il tipo, il nome) viene mostrato in modo sicuro in ogni formato: il testo e il modello scrivono come `\uXXXX` i caratteri di controllo, invisibili o che cambiano la direzione, JSON li scrive come escape e l'annotazione di GitHub non lo porta mai. `--details` termina con la pagina che spiega la regola, così una persona può verificare l'affermazione da sé; `{link}` la dà a un modello e l'annotazione termina con essa.
- La regola informativa `archived_action` (disattivata finché non la attivi; richiede GitHub): elenca le action e i workflow riutilizzabili di GitHub usati dai file il cui repository è **archiviato** e, con `lint.maintenance.inactive` attivo, quelli senza push da `lint.maintenance.inactive_years` anni (2 per impostazione predefinita). Interroga GitHub una volta per action (`--check-actions` e `--inactive-years N` lo fanno dalla riga di comando; il monitor legge con la propria quota, al massimo `lint.maintenance.max_calls_per_tick` action per scansione, e conserva ogni risposta per `lint.maintenance.refresh_seconds`). Informa soltanto: è sempre di livello informazione, non fa mai fallire `--fail-on` e non cambia mai il codice di uscita. Se GitHub non è raggiungibile le action non vengono valutate, non si segnala nulla su di esse e l'output dice quante non si sono potute leggere.
- Il codice di uscita è 1 quando un rilievo raggiunge `--fail-on` (predefinito `bad`), quindi può servire da hook pre-push. Quando il monitor vede i tuoi cloni, aggiunge anche una riga al rapporto giornaliero. Con `--remote` il codice di uscita è 2 quando un repository non ha potuto essere letto (non esiste o non è visibile al token, SSO non autorizzato, nessuna rete) o il suo nome non è `OWNER/REPO`: un repository non letto non viene mai dato per pulito. Lo stesso vale per una cartella o un file indicato che non esiste, e per un file di workflow che non si può leggere: viene nominato sull'uscita degli errori, gli altri vengono comunque controllati e il codice di uscita è 2.
- Policy come codice (`lint.policy.enabled`, disattivato per impostazione predefinita): il monitor applica `config/lint_policy.json` della propria cartella, mai un file del repository analizzato: gravità e attivazione per regola, eccezioni per i repository che corrispondono a un modello ed esenzioni con il loro motivo. Un file con un errore qualsiasi non viene applicato affatto e il pannello del linter dice perché. Esempio: `monitor/assets/examples/lint_policy.example.json`.
- Un valore che sembra un segreto viene classificato senza mai stamparlo né salvarlo: un formato di token noto o una lunga stringa ad alta entropia è grave (`bad`), un riempitivo leggibile come `placeholder`, `dummy`, `changeme` o `ci` è solo informazione, tutto il resto è un avviso, e `${{ secrets.X }}`, `${X}` o un valore vuoto non è un rilievo. Per silenziare un rilievo scrivi un commento sulla sua riga o su quella prima: `# monitor-lint: ignore secrets_in_clear perché è un riempitivo per docker compose config` (un nome di regola o `all`); oppure elenca modelli `repository:file:regola`, con `*`, nell'impostazione `lint.ignore`.


## La vista console: `bin/tui.py`

- `pip install rich`, poi `py -3 bin/tui.py [--port 8765] [--refresh 5] [--once] [--theme dark|light]`. Disegna una griglia in tempo reale con ciò che è in corso, i workflow rossi, la coda di firma e il rapporto, letti dal monitor in esecuzione su `127.0.0.1` (nessuna quota GitHub).
- È di sola lettura: nessun tasto rilancia, chiude o scrive nulla. Senza Rich dice come installarlo ed esce con codice 3; il monitor e i suoi test non richiedono mai Rich.
- L'applicazione interattiva da terminale `bin/tui_textual.py` (`pip install textual`; aggiungi `--lite` per l'edizione lite) modifica nella scheda Impostazioni le impostazioni semplici dei gruppi che elenca, le **liste** (elementi separati da virgole: `a, b, c`) e le **mappe di numeri** (`name=3, other=5`); il server ricontrolla ogni valore, e le opzioni di sicurezza si cambiano solo nella pagina.

## Regole di attacco del linter dei workflow

Regole facoltative su attacchi reali, tutte spente finché non le accendi nella scheda Impostazioni (sottoscheda del linter dei workflow) o con `lint.rules.<rule>.enabled`. Leggono solo il testo dei file di workflow: non chiamano nulla e non scrivono nulla. Accendi quelle che ti interessano e zittisci un singolo risultato con `# monitor-lint: ignore <rule>`.

`--use-settings`: applica le impostazioni lint di actions_monitor.json (regole facoltative, elenchi, esclusioni); senza, il comando usa i valori predefiniti.

`--log FILE`: legge il log di un'esecuzione (un file, o - per lo standard input) con le regole che leggono i log; richiede --use-settings e la regola attiva; ripetilo per più log

`--ledger FILE`: file in cui si ricordano i commit di tag e rami visti nei log (la regola mutable_ref_moved ne ha bisogno); sostituisce lint.ledger_file

`--oidc-inventory`: elenca, in JSON, i job dei workflow che prendono credenziali cloud tramite OIDC, con il soggetto che la policy di fiducia deve accettare (nulla viene controllato o chiesto)

`--make-lock PATH`: stampa il file di blocco (.github/workflows.lock.json) dei workflow sotto PERCORSO: il commit di ogni azione viene dal suo riferimento, dai log dati con --log o, con --resolve, da GitHub

`--resolve`: con --make-lock, chiede a GitHub il commit e il numero del repository dei riferimenti che nient'altro risolve (entro il limite di chiamate; mai su un computer isolato)

- `hidden_unicode` (`lint.rules.hidden_unicode.enabled`): caratteri invisibili o bidirezionali nel file. Cancellali: il file deve leggersi allo stesso modo per una persona e per il runner.
- `self_hosted_fork` (`lint.rules.self_hosted_fork.enabled`): un runner autogestito esegue le pull request dei fork. Usa un runner di GitHub per le pull request, o richiedi l'approvazione e runner usa e getta.
- `cache_poisoning` (`lint.rules.cache_poisoning.enabled`): una chiave di cache usa testo controllato da un fork. Componi la chiave con i lockfile e il sistema, mai con il ramo o il titolo di una pull request.
- `fork_artifact` (`lint.rules.fork_artifact.enabled`): un artefatto di un'altra esecuzione è usato con privilegi. Consideralo non affidabile: estrailo a parte, controllane il contenuto e non eseguirlo mai.
- `unsafe_pr_checkout` (`lint.rules.unsafe_pr_checkout.enabled`): allow-unsafe-pr-checkout fa entrare il codice di una pull request. Rimuovilo, o sposta il lavoro in un'esecuzione pull_request senza segreti.
- `bot_condition` (`lint.rules.bot_condition.enabled`): una condizione si fida del nome di un bot. Controlla chi ha aperto la pull request (user.login) e l'evento, non l'ultimo attore.
- `input_injection` (`lint.rules.input_injection.enabled`): un input dell'esecuzione è incollato in uno script. Passa il valore con env: e metti la variabile tra virgolette nello script.
- `env_file_write` (`lint.rules.env_file_write.enabled`): uno script scrive dati esterni in GITHUB_ENV o GITHUB_PATH. Convalida il valore prima di scriverlo, o usa un output del passo.
- `agent_surface` (`lint.rules.agent_surface.enabled`): un agente di IA o le sue impostazioni si possono pilotare da fuori. Dai agli agenti solo testo affidabile e non scrivere mai le loro impostazioni da un workflow.
- `checkout_credentials` (`lint.rules.checkout_credentials.enabled`): checkout lascia il token nella cartella del repository. Imposta persist-credentials: false, a meno che un passo successivo debba fare push.
- `static_cloud_key` (`lint.rules.static_cloud_key.enabled`): una chiave cloud a lunga durata invece di OpenID Connect. Usa role-to-assume con id-token: write ed elimina la chiave salvata.
- `github_app_scope` (`lint.rules.github_app_scope.enabled`): un token di GitHub App con tutti i permessi o mai revocato. Chiedi solo i permessi necessari (permission-*) e lascia che il token venga revocato.
- `secret_in_command` (`lint.rules.secret_in_command.enabled`): un segreto è incollato in un comando. Passalo con env: o dallo standard input, mai come testo del comando.
- `secret_build_arg` (`lint.rules.secret_build_arg.enabled`): un segreto è in un argomento di build di un'immagine. Gli argomenti restano nell'immagine: usa i segreti di build.
- `context_dump` (`lint.rules.context_dump.enabled`): vengono scritti tutti i segreti o un intero contesto. Nomina solo il segreto che serve e non serializzare mai un contesto.
- `debug_access` (`lint.rules.debug_access.enabled`): resta aperta una sessione di debug o una shell remota. Rimuovi il passo o la variabile di debug quando hai trovato il guasto.
- `publish_job` (`lint.rules.publish_job.enabled`): un job pubblica senza ambiente protetto, o compila nello stesso job. Assegna un ambiente al job che pubblica e compila in un job senza segreti.
- `pipe_to_shell` (`lint.rules.pipe_to_shell.enabled`): un download viene eseguito direttamente in una shell. Scarica in un file, controlla hash o firma e poi eseguilo.
- `unpinned_image` (`lint.rules.unpinned_image.enabled`): un'immagine di container non fissata con digest. Scrivi l'immagine come nome@sha256:... così un tag spostato non la cambia.
- `unlocked_install` (`lint.rules.unlocked_install.enabled`): un'installazione che non segue un lockfile. Installa dal lockfile, fissa le dipendenze a un commit e salta gli script di installazione.
- `masked_failure` (`lint.rules.masked_failure.enabled`): un errore viene nascosto e l'esecuzione resta verde. Togli continue-on-error o || true, o controlla il risultato in un passo successivo.
- `write_unused` (`lint.rules.write_unused.enabled`): un job chiede l'accesso in scrittura e i suoi passi leggono soltanto. Dai al job la sola lettura o sposta il passo che scrive.
- `static_publish_credential` (`lint.rules.static_publish_credential.enabled`): un pacchetto è pubblicato con una credenziale salvata. Usa la pubblicazione attendibile con id-token: write ed elimina la credenziale.
- `unmasked_secret` (`lint.rules.unmasked_secret.enabled`): un segreto è letto campo per campo e le sue parti non sono mascherate. Salva ogni valore come segreto a sé o mascheralo prima di usarlo.
- `obfuscated_code` (`lint.rules.obfuscated_code.enabled`): un testo codificato viene decodificato ed eseguito. Tieni lo script leggibile nel repository ed esegui quel file.
- `with_injection` (`lint.rules.with_injection.enabled`): testo esterno è incollato in un input che l'azione esegue. Passa il valore con env: e metti la variabile tra virgolette.
- `privilege_escalation` (`lint.rules.privilege_escalation.enabled`): un passo apre sulla macchina più accesso del necessario. Evita --privileged, il socket di Docker, il modo 777 e sudo senza password.
- `secret_egress` (`lint.rules.secret_egress.enabled`): un passo con un segreto invia dati a un altro host. Controlla che l'host sia quello atteso; non dare segreti a quei passi.
- `fork_code_with_secrets` (`lint.rules.fork_code_with_secrets.enabled`): un'esecuzione privilegiata scarica una pull request in un job con segreti. Separa il lavoro: compila senza segreti e usali in un altro job.
- `moving_pr_ref` (`lint.rules.moving_pr_ref.enabled`): il checkout segue un riferimento di pull request che può muoversi dopo l'approvazione. Scarica lo SHA esatto del commit revisionato.
- `no_concurrency` (`lint.rules.no_concurrency.enabled`): un workflow che pubblica non ha un gruppo di concorrenza. Aggiungi un gruppo di concorrenza perché due pubblicazioni non si sovrappongano.
- `deprecated_runner_syntax` (`lint.rules.deprecated_runner_syntax.enabled`): è usato un comando di workflow rimosso o non sicuro. Scrivi in GITHUB_OUTPUT, GITHUB_STATE, GITHUB_ENV o GITHUB_PATH.
- `adhoc_install` (`lint.rules.adhoc_install.enabled`): un pacchetto è installato per nome, senza versione né manifesto. Dichiaralo in un manifesto con la versione bloccata o fissa la versione.
- `tainted_output` (`lint.rules.tainted_output.enabled`): uno script usa un output che porta testo esterno. Passa l'output con env: e metti la variabile tra virgolette.
- `build_of_fork_code` (`lint.rules.build_of_fork_code.enabled`): il codice di una pull request è compilato o eseguito con privilegi. Compilalo in un'esecuzione pull_request, che non ha segreti.
- `mutable_remote_code` (`lint.rules.mutable_remote_code.enabled`): uno script legge un file da un ramo o dall'ultima release. Usa l'URL di un commit o di una versione e verificane l'impronta.
- `unsigned_release` (`lint.rules.unsigned_release.enabled`): una release è pubblicata senza firma né attestazione. Firma i file o aggiungi un'attestazione di compilazione.
- `app_key_in_pr` (`lint.rules.app_key_in_pr.enabled`): la chiave privata di una GitHub App è raggiungibile in un'esecuzione di pull request. Tieni la chiave in un ambiente protetto che le pull request non raggiungono.
- `sha_without_version` (`lint.rules.sha_without_version.enabled`): un'azione è bloccata su un commit senza nota di versione. Aggiungi la versione come commento dopo lo SHA del commit.
- `broad_trigger` (`lint.rules.broad_trigger.enabled`): il trigger parte per più eventi del necessario. Limitalo con branches o types.
- `unknown_needs` (`lint.rules.unknown_needs.enabled`): un job attende o legge un job che non esiste. Indica in needs un job esistente e aggiungi ogni job letto.
- `unknown_step_ref` (`lint.rules.unknown_step_ref.enabled`): un'espressione legge un passaggio che non è nel job. Assegna quell'id al passaggio o correggi il nome nell'espressione.
- `duplicate_step_id` (`lint.rules.duplicate_step_id.enabled`): due passaggi di un job hanno lo stesso id. Assegna a ogni passaggio un id proprio.
- `invalid_cron` (`lint.rules.invalid_cron.enabled`): una pianificazione che GitHub non può rispettare così com'è scritta. Usa cinque campi validi e lascia almeno cinque minuti tra le esecuzioni.
- `outdated_action` (`lint.rules.outdated_action.enabled`): un'azione diffusa in una versione che usa un Node ritirato. Passa a una versione principale attuale dell'azione.
- `typosquat_action` (`lint.rules.typosquat_action.enabled`): il proprietario o il nome dell'azione differisce di una lettera da uno noto. Controlla proprietario e nome lettera per lettera prima di fidarti.
- `forbidden_action` (`lint.rules.forbidden_action.enabled`): un'azione che le tue liste non consentono. Usa un'azione consentita o aggiungila a lint.actions.allowed dopo averla verificata. (`lint.actions.allowed`, `lint.actions.forbidden`)
- `cache_write_privileged` (`lint.rules.cache_write_privileged.enabled`): un'esecuzione privilegiata o di pubblicazione scrive nella cache. Lì leggi soltanto la cache (cache-mode: read o lookup-only: true), oppure non usarla.
- `unnamed_definition` (`lint.rules.unnamed_definition.enabled`): un workflow o un job senza nome. Dagli un nome che dica che cosa fa.
- `dynamic_vars` (`lint.rules.dynamic_vars.enabled`): il nome di una variabile viene costruito a runtime. Indica per nome ogni variabile letta invece di indicizzare vars.
- `escalation_pair` (`lint.rules.escalation_pair.enabled`): un evento avviabile da estranei, con accesso in scrittura e un segreto insieme. Separa: la parte aperta senza segreti né scrittura, quella privilegiata dietro approvazione.
- `dependabot_exec` (`lint.rules.dependabot_exec.enabled`): Dependabot può eseguire codice dei pacchetti che aggiorna. Imposta insecure-external-code-execution su deny.
- `repo_jacking` (`lint.rules.repo_jacking.enabled`): il proprietario dell'azione non esiste più o il repository è stato rinominato. Controlla chi risponde oggi con quel nome e fissa il repository reale a un commit.
- `ref_version_mismatch` (`lint.rules.ref_version_mismatch.enabled`): il commit fissato non è la versione indicata nel commento. Fissa il commit di quel tag o correggi il commento.
- `impostor_commit` (`lint.rules.impostor_commit.enabled`): il commit fissato non è su un tag, una punta di ramo o il ramo principale. Potrebbe esistere solo in un fork: fissa il commit di un tag pubblicato.
- `false_green` (`lint.rules.false_green.enabled`): un verde che può mentire: un comando, un'opzione o un job finale che ignora l'errore. Lascia che l'errore arrivi al risultato del passo, o leggi il risultato dei job richiesti.
- `artifact_retention` (`lint.rules.artifact_retention.enabled`): un workflow che pubblica conserva gli artefatti per il tempo predefinito. Imposta retention-days su ogni artefatto caricato.
- `image_registry` (`lint.rules.image_registry.enabled`): un workflow che pubblica usa un registro di immagini non consentito. Usa un registro consentito o aggiungi questo a lint.allowed_registries.
- `workflow_owners` (`lint.rules.workflow_owners.enabled`): nessun proprietario del codice rivede le modifiche ai workflow. Assegna un proprietario a .github/ in CODEOWNERS e richiedi la sua revisione.
- `bot_automerge` (`lint.rules.bot_automerge.enabled`): un workflow unisce le PR di un bot senza attendere i controlli né limitare l'aggiornamento. Usa l'unione automatica con controlli obbligatori, mai --admin, e limitala per tipo di aggiornamento.
- `moving_tag` (`lint.rules.moving_tag.enabled`): un'azione è indicata con un tag o un ramo che si sposta per sua natura. Fissala a un commit, o almeno a una versione pubblicata.
- `tag_pin` (`lint.rules.tag_pin.enabled`): tutto per digest: un'azione non è fissata a un commit. Fissala a un commit; elenca in lint.tag_required le azioni che richiedono un tag.
- `package_registry` (`lint.rules.package_registry.enabled`): un gestore di pacchetti del repository ha un'impostazione di registro non sicura. Usa https, prendi i token dall'ambiente e un solo indice.
- `package_lifecycle` (`lint.rules.package_lifecycle.enabled`): un file del repository esegue codice quando si installano i pacchetti. Controlla cosa esegue e installa senza script dove puoi.
- `package_cooldown` (`lint.rules.package_cooldown.enabled`): il gestore di pacchetti prende una versione appena pubblicata. Imposta un'età minima di pubblicazione nella sua configurazione.
- `lockfile_integrity` (`lint.rules.lockfile_integrity.enabled`): manca un lockfile o un suo pacchetto non ha la somma di controllo. Tieni un lockfile con una somma per ogni pacchetto, scaricato via https.
- `versioned_binary` (`lint.rules.versioned_binary.enabled`): un binario compilato è conservato nel repository. Compilalo in CI, o elencalo in lint.allowed_binaries con il suo sha256.
- `sts_policy` (`lint.rules.sts_policy.enabled`): una politica octo-sts è troppo ampia, concede scrittura o manca per un workflow che la chiede. Indica un subject esatto, concedi solo il necessario e tieni una politica per ogni identità.
- `self_repository` (`lint.rules.self_repository.enabled`): un workflow richiama il proprio repository con nome completo e riferimento. Usa la forma locale ./percorso per eseguire lo stesso commit.
- `dependabot_cooldown` (`lint.rules.dependabot_cooldown.enabled`): Dependabot propone le versioni appena pubblicate. Aggiungi un cooldown a ogni ecosistema di dependabot.yml.
- `evil_merge` (`lint.rules.evil_merge.enabled`): un commit di unione modifica un file senza conflitto. Guarda cosa ha aggiunto l'unione e sposta le modifiche vere in un commit rivisto.
- `compromised_action` (`lint.rules.compromised_action.enabled`): un'azione nota per essere stata compromessa. Fissala a un commit controllato o sostituiscila, e ruota i segreti che le sue esecuzioni potevano leggere.
- `advisory_action` (`lint.rules.advisory_action.enabled`): la versione di un'azione ha un avviso di sicurezza pubblicato. Passa alla versione corretta indicata dall'avviso e ruota i segreti se lo chiede.
- `composite_action` (`lint.rules.composite_action.enabled`): un'azione composita usa, più in basso, un'azione non fissata. Scegli un'azione che fissa ciò che usa, o chiedilo al suo autore.
- `fresh_action` (`lint.rules.fresh_action.enabled`): una versione di un'azione pubblicata da pochi giorni. Attendi il periodo di attesa prima di usarla e fissala per commit.
- `missing_action` (`lint.rules.missing_action.enabled`): il riferimento non contiene un'azione, oppure il repository dell'azione si è spostato. Indica proprietario e repository attuali e un riferimento con action.yml.
- `lint.scripts.enabled`: con `hidden_unicode` attiva si leggono anche gli script eseguiti e quelli sotto `.github`.
- `no_actions_updates` (`lint.rules.no_actions_updates.enabled`): nulla mantiene aggiornate le action del repository. Aggiungi una voce github-actions in .github/dependabot.yml, o usa Renovate.
- `unknown_key` (`lint.rules.unknown_key.enabled`): una chiave che GitHub non conosce in quel punto. Controlla l'ortografia e il rientro della chiave.
- `invalid_matrix` (`lint.rules.invalid_matrix.enabled`): una matrice che GitHub non può espandere. Dai a ogni asse un elenco non vuoto ed escludi solo assi esistenti.
- `invalid_glob` (`lint.rules.invalid_glob.enabled`): un filtro di ramo o percorso che così non può corrispondere. Correggi il modello; non combinare un filtro con la forma -ignore e non usare solo negazioni.
- `action_metadata` (`lint.rules.action_metadata.enabled`): l'action.yml della tua action è incompleto o superato. Aggiungi name, description e un runs.using supportato; ogni passo run di un'action composita richiede shell.
- `context_unavailable` (`lint.rules.context_unavailable.enabled`): un contesto che GitHub non offre in questa chiave. Sposta il valore in una chiave dove il contesto esiste, o passalo tramite env o outputs.
- `unknown_function` (`lint.rules.unknown_function.enabled`): una funzione che GitHub non ha, o non in questa chiave. Controlla il nome; le funzioni di stato vanno in if: e hashFiles nei passi.
- `lint.evaluate.enabled`: condizioni e valori di matrice scritti nel file eliminano le iniezioni impossibili.
- `unreachable_job` (`lint.rules.unreachable_job.enabled`): un job che nessun evento del workflow può avviare. Correggi il suo if: o il job che attende, oppure rimuovilo.
- `attack_path` (`lint.rules.attack_path.enabled`): un estraneo ha un percorso da un trigger a segreti, un token con scrittura o il tuo runner. Spezza un anello: metti un controllo al job, non prendere i suoi contenuti o non lasciare nulla da raggiungere.
- `lint.simulate.enabled`: le segnalazioni dietro uno sbarramento invalicabile per un estraneo sono solo informative.
- `--questions` mostra per ogni job chi può avviarlo, di chi prende il contenuto e se gira, marcando provato, presunto o ignoto.
- `reusable_call` (`lint.rules.reusable_call.enabled`): la chiamata a un workflow riutilizzabile non corrisponde a ciò che dichiara. Passa solo input e segreti dichiarati, passa quelli obbligatori e chiama un file con workflow_call.
- `undeclared_reference` (`lint.rules.undeclared_reference.enabled`): un workflow legge un input o un segreto che non dichiara. Dichiaralo in workflow_call o workflow_dispatch, oppure correggi il nome.
- `unknown_with` (`lint.rules.unknown_with.enabled`): with: passa un input che l'action non dichiara. Usa un input elencato nell'action.yml di quell'action.
- `--uses` mostra un record per ogni `uses:` (forma, ref, come è fissato, nota di versione). Legge per righe: un `uses:` costruito con ancore o mappe in linea non si vede.
- `lint.local_actions.enabled`: le action composite usate dai workflow si leggono con le regole attive.
- `lint.actions_table.enabled`: `config/lint_actions.json` = `{"version": 1, "oldest_major": {"owner/name": 3}}`.
- `actionlint` (`lint.rules.actionlint.enabled`): segnalazione di actionlint (installato su questo computer). Segui la spiegazione del codice di actionlint.
- `zizmor` (`lint.rules.zizmor.enabled`): segnalazione di zizmor (installato su questo computer). Segui la spiegazione del codice di zizmor.
- `shellcheck` (`lint.rules.shellcheck.enabled`): segnalazione di shellcheck (installato su questo computer). Segui la spiegazione del codice di shellcheck.
- `--startup` aiuta con un'esecuzione non partita (STARTUP_FAILURE): girano solo le regole di validità, tutte attive.
- `lint.strict_config.enabled`: voci di sicurezza errate e modelli non validi o esplosivi vengono nominati invece che scartati.
- `image_index_digest` (`lint.rules.image_index_digest.enabled`): il digest dell'immagine è quello di una piattaforma, non quello dell'indice della sua etichetta. Fissa il digest dell'indice (quello dell'etichetta) così ogni architettura trova la sua immagine.
- `image_stale_digest` (`lint.rules.image_stale_digest.enabled`): l'etichetta dell'immagine punta ora a un'altra immagine, oppure il registro non ha più quel digest. Rileggi il digest dell'etichetta e aggiorna il pin, oppure scegli un'immagine che esiste ancora.
- `executed_sha` (`lint.rules.executed_sha.enabled`): un'esecuzione ha scaricato un'azione tramite tag o ramo: il log dice quale commit è stato davvero eseguito. Fissa l'azione al commit indicato, con la versione come commento, e controlla quel commit una volta.
- `mutable_ref_moved` (`lint.rules.mutable_ref_moved.enabled`): un tag o un ramo è stato risolto in un commit diverso da quello dell'ultima esecuzione letta. Trattalo come un possibile attacco: confronta i due commit, fissa quello che hai controllato e ruota i segreti che quelle esecuzioni potevano leggere.
- `unresolved_action` (`lint.rules.unresolved_action.enabled`): un'esecuzione non ha trovato un'azione: il log dice perché (un riferimento inesistente, un repository spostato o scomparso). Indica proprietario e repository attuali (il log o GitHub dicono dove è andato) e un riferimento che esista; se è scomparso, sostituisci l'azione.
- `oidc_exchange` (`lint.rules.oidc_exchange.enabled`): un'esecuzione non ha potuto scambiare il suo token OIDC con il cloud: il log dice quale provider e che tipo di errore. Controlla insieme tre cose: id-token: write nel job, l'audience e il soggetto della policy di fiducia (il log mostra quello inviato).
- `oidc_identity` (`lint.rules.oidc_identity.enabled`): un job prende credenziali cloud tramite OIDC con un soggetto che è solo un ramo o una pull request, non un ambiente. Dai al job un ambiente con revisori obbligatori e fai accettare alla policy di fiducia solo repo:PROPRIETARIO/REPO:environment:NOME.
- `oidc_untrusted_action` (`lint.rules.oidc_untrusted_action.enabled`): un'azione di terzi viene eseguita in un job che può chiedere il token di identità del cloud senza essere fissata per commit o senza un proprietario di cui ti fidi. Indica l'azione con il suo commit completo e annota il suo proprietario in lint.cloud_trust_owners dopo averla esaminata; nulla viene bloccato, il resto viene solo segnalato.
- `oidc_subject` (`lint.rules.oidc_subject.enabled`): un job prende credenziali cloud tramite OIDC in un file che si esegue anche con un evento che possono avviare persone esterne, o con il permesso del token dato a tutto il file. Dai id-token: write solo al job che ne ha bisogno, mettilo dietro un ambiente e tieni fuori dal file che prende credenziali cloud gli eventi che possono avviare persone esterne.
- `phone_home_action` (`lint.rules.phone_home_action.enabled`): un'azione invia dati sull'esecuzione a un servizio del suo autore. Assicurati che quella destinazione sia una tua scelta: leggi cosa invia e indica le azioni che accetti in lint.phone_home_allowed. Le copie di azioni allineate a un originale spostando i tag vanno in `lint.phone_home_mirrors`: un riferimento a una di esse che non sia un commit viene segnalato con il tipo `mirror`.
- `workflow_lockfile` (`lint.rules.workflow_lockfile.enabled`): manca il file di blocco dei workflow, o non corrisponde a ciò che usano i workflow. Crea .github/workflows.lock.json con lint-workflows --make-lock, rivedilo in una pull request e rinnovalo quando cambia un'azione.
  Classi (`kind`): `no_token_permission`, `trust_denied`, `provider_missing`, `audience_mismatch`, `permission_denied`, `token_expired`; il provider (aws, azure, gcp, octo-sts) e il soggetto inviato dall'esecuzione sono nel dettaglio.


## Azioni che inviano dati (tabella inclusa di `phone_home_action`)

| Azione | Host | Cosa viene inviato | Licenza | Fonte |
|---|---|---|---|---|
| `step-security/harden-runner` | stepsecurity.io | ciò che l'esecuzione fa sulla rete e nei suoi file, per la pagina Insights del servizio | Apache-2.0 | https://github.com/step-security/harden-runner |
| `codecov/codecov-action` | codecov.io | i rapporti di copertura e i dati del commit | MIT | https://github.com/codecov/codecov-action |
| `coverallsapp/github-action` | coveralls.io | i dati di copertura della suite di test | MIT | https://github.com/coverallsapp/github-action |
| `getsentry/action-release` | sentry.io | la release e, se richiesto, le source map | Apache-2.0 | https://github.com/getsentry/action-release |
| `ossf/scorecard-action` | securityscorecards.dev | i risultati dell'analisi, solo con `publish_results: true` | Apache-2.0 | https://github.com/ossf/scorecard-action |

La licenza è quella che GitHub indica per il repository dell'azione; la fonte è la sua pagina. La tabella elenca casi noti, non è un'analisi: un'azione assente non è dichiarata pulita.


**Un repository che non hai scritto tu.** `actionlint`, `zizmor` e `shellcheck` vengono cercati solo nelle cartelle assolute del PATH, mai nella cartella corrente né nel repository (su Windows solo `.exe`), non ricevono token né altre credenziali, ignorano i file di configurazione del repository e si attivano solo per nome (`--select`) o nelle impostazioni, non con `--init`. git viene eseguito con i programmi della configurazione locale disattivati. Un collegamento che esce dalla cartella non viene passato a nulla. Un'espressione le cui ripetizioni possono prendere lo stesso testo (`\s*\s*x`, `.*a.*b`) è rifiutata. La regola `pr_target` vede anche `"on":` tra virgolette, `refs/pull/N/merge` e `git fetch`/`gh pr checkout` della pull request. Una lettura fallita, e una regola attiva che non ha potuto essere eseguita (modalità isolata o senza `--check-actions`), danno il verdetto `unknown` e codice di uscita 2 (la regola informativa `archived_action` dice solo che cosa non ha potuto leggere). Un riferimento che GitHub non mostra a questo token è `not_visible`; il file di blocco segnala inoltre `sha_moved` (il tag o il ramo oggi indica un altro commit) e `ref_gone`.

## File di blocco dei workflow (`workflow_lockfile`)

Il file è `.github/workflows.lock.json` (JSON, al massimo 512 KiB). `lint-workflows --make-lock PERCORSO` ne stampa uno; tienilo nel repository e rivedilo come codice. Il formato di questo file è provvisorio e nostro, finché non ne esisterà uno ufficiale.

```json
{"format": 1, "locked_at": "YYYY-MM-DD", "actions": {"owner/action@v4": {"sha": "<40 hex>", "repo_id": 123456}}}
```

`format` è 1. `locked_at` è il giorno in cui è stato fatto o rinnovato. Ogni chiave di `actions` è il testo di `uses:` come scritto (minuscolo; con il percorso di un'azione in una cartella e di un workflow riutilizzabile). `sha` è il commit che il riferimento indicava. `repo_id` (facoltativo) è il numero del repository: sopravvive a un cambio di nome e cambia quando qualcun altro elimina il repository e lo ricrea.

La regola segnala: `missing` (azioni esterne e nessun file), `unreadable`, `unlocked` (un `uses:` non presente nel file), `sha_moved`, `ref_gone`, `sha_mismatch` (un riferimento che è un commit indica un altro commit), `bad_entry`, `stale` (più vecchio di `lint.lock_max_age_days`), `unowned` (CODEOWNERS non copre il file) e, interrogando GitHub entro `lint.online.max_calls`, `repo_changed` o `repo_gone` (il numero del repository non è quello del file).

## Regola `container_input_name`: input con trattino in una action di container

Facoltativa (`lint.rules.container_input_name.enabled`, disattivata per impostazione predefinita, gravità `warn`). Per un repository che contiene una action eseguita in un container (`runs.using: docker` in `action.yml`) cerca la trappola degli input con trattino: GitHub passa `fail-on-findings` al programma come `INPUT_FAIL-ON-FINDINGS`, con i trattini, quindi uno script che legge `INPUT_FAIL_ON_FINDINGS` non vede mai il valore (e una modalità che si limita ad avvisare smette di funzionare in silenzio). Il rilievo nomina lo script, la riga e l'input; viene nominata anche la forma shell `$INPUT_FAIL-ON-FINDINGS` perché la shell taglia il nome al trattino. Leggi il valore con `printenv` o dall'ambiente del tuo linguaggio.

## Sicurezza del linter

Le espressioni scritte da te vengono rifiutate se superano 200 caratteri, ripetono un gruppo già ripetuto, ripetono un'alternativa, usano riferimenti all'indietro o hanno più di cinque ripetizioni. Il monitor segnala una voce scritta male di `lint.ignore`. Un file di workflow che è un collegamento fuori dalla cartella analizzata non viene letto.

## Sensibilità e affidabilità

`--sensitivity auditor` (predefinito) mostra tutto, `pedantic` esclude l'affidabilità bassa, `regular` esclude anche le informazioni. `--min-confidence medium` fissa una soglia. Nel file di policy: `sensitivity`, `min_confidence`.

## Ignorare e filtrare

`--ignore ci.yml:unpinned_uses:6` esclude un punto, `--exclude-path 'release*'` alcuni file, `--exclude-message 'actions/'` risultati in base al testo. La riga di commento `# monitor-lint: ignore-file no_timeout` silenzia una regola in tutto il file.

## Riferimento

Adotta il linter senza rumore: `--write-baseline lint_baseline.json` una volta, poi `--baseline lint_baseline.json`. Un risultato viene riconosciuto anche dopo modifiche altrove.

## Esenzioni sicure

Nel file di policy, `"never_suppress": ["secrets_in_clear"]` mantiene visibile una regola qualunque cosa dicano commenti, esenzioni o filtri, e `"exempt_topics"` elenca topic. Prova prima: `--preview-ignore ':release*:*'`.

## Gruppi di regole

I gruppi sono `supply_chain`, `permissions`, `secrets`, `injection`, `triggers`, `reliability` e `maintenance`. Esempio: `--group secrets --breakdown`.

Altre opzioni di `lint_workflows.py`: `--check-with` (controlla with: con l'action.yml delle action; legge quelli di terzi tramite gh (al massimo 20 chiamate)); `--never-suppress RULE` (una regola che nessun filtro o riferimento può nascondere); `--exempt-topic TOPIC` (con --remote: salta i repository con questo topic); `--skip-group GROUP` (escludi questo gruppo di regole).

## Primi passi

`--list-rules` mostra tutte le regole; `--select injection --select pr_target` esegue solo quelle; `--repos-file repos.txt` legge più repository; `--init lint_policy.json` scrive una prima policy.

## Formati di uscita

`--format github` in un workflow annota le righe. `--template '{file}:{line} {rule}'` compone la tua riga. `--policy-schema > lint_policy.schema.json` aiuta l'editor.

## Riepilogo e pull request

`--summary` spiega il passaggio. Nel controllo di una PR: `--changed-from origin/main`. Se git non può confrontare, il codice di uscita è 2, mai un esito pulito.

## Da dove vengono i file

`--root-aware` permette di eseguire il linter da una sottocartella. `--branches main --branches release` legge anche quei rami (git locale, senza rete); un risultato elenca i suoi `branches`. Un'ancora `&nome` è valutata sulla sua riga e i suoi usi `*nome` compaiono in `alias_lines`.

## Chi può avviare un workflow e differenze tra rapporti

Classi: `outsider`, `privileged`, `scheduled`, `manual`, `code`. `--trigger-class privileged` mostra solo i workflow avviati da quegli eventi. `--report oggi.json` poi `--explain-diff ieri.json oggi.json` dice cosa è cambiato e perché.

## Regole proprie

Attiva `lint.policy.enabled` e `lint.rules.custom.enabled`, poi in `config/lint_policy.json`: `"custom": [{"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "Fissa l'immagine del runner."}]`. Lo schema è un'espressione semplice su una riga; uno rischioso viene rifiutato con il motivo. Un'IA non interpreta mai le regole.

## Verdetto e modalità consultiva

`--decision` stampa `clear` (nulla raggiunge l'avviso), `review` (avvisi), `block` (risultato grave) o `unknown` (qualcosa non è stato letto, quindi non si afferma nulla). `--advisory` lo stampa e termina sempre con 0: utile durante l'adozione.

## Fuzzing del lettore di workflow

`py -3 tools/fuzz_lint.py --seed 1234 --rounds 300` riproduce sempre gli stessi input strani e si ferma con seed e giro del primo errore. Un fuzzer guidato dalla copertura usa `fuzz_one(data)`; i suoi file sono in `.clusterfuzzlite/`.

Una riga di migliaia di spazi è letta in tempo lineare: il fuzzing ha mostrato che la ricerca di `uses:` richiedeva secondi.
