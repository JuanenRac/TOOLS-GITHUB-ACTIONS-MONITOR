<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](CONSOLE_TOOLS.md) | [🇪🇸 Español](CONSOLE_TOOLS_spa.md) | [🇫🇷 Français](CONSOLE_TOOLS_fra.md) | [🇮🇹 Italiano](CONSOLE_TOOLS_ita.md) | **🇩🇪 Deutsch** | [🇨🇳 简体中文](CONSOLE_TOOLS_zho.md) | [🇯🇵 日本語](CONSOLE_TOOLS_jpn.md) | [🇵🇹 Português](CONSOLE_TOOLS_por.md)

# Konsolenwerkzeuge: Workflow-Linter und Konsolenansicht

Zwei optionale Kommandozeilenwerkzeuge. Der Monitor selbst braucht kein Paket; die Konsolenansicht nutzt Rich, wenn Sie sie starten.

## Der Workflow-Linter: `bin/lint_workflows.py`

- `py -3 bin/lint_workflows.py [PFAD ...] [--json] [--fail-on info|warn|bad]` prüft `.github/workflows/*.yml` vor dem Push. Ohne Pfad wird der aktuelle Ordner angesehen. Er öffnet nur Dateien. `--remote OWNER/REPO` (wiederholbar) liest die Workflow-Dateien eines Repositorys über `gh` von GitHub, ohne Klon, und nennt den Grund, wenn es nicht geht (SSO nicht autorisiert, kein Zugriff).
- `--remote OWNER/REPO --anon` liest ein ÖFFENTLICHES Repository (etwa eines Dritten) ganz ohne Zugangsdaten, wenn `lint.anonymous_public` an ist (standardmäßig aus): Die Auflistung des Workflow-Ordners ist eine anonyme Anfrage, und jede Datei kommt von `raw.githubusercontent.com`, das nichts vom Kontingent Ihres Tokens verbraucht. Eine unveränderte Datei wird nicht erneut gelesen, eine Datei über 256 KiB wird übersprungen, ein privates oder fehlendes Repository meldet „nicht gefunden“ (nie „sauber“), und ein vom Netz getrennter Monitor liest nie. Es wird nie ein Header mit einem Geheimnis gesendet.
- Regeln (jede lässt sich im Reiter Einstellungen, Unterreiter Workflow-Linter, ausschalten und anders gewichten): `unpinned_uses` (eine Action ohne vollständigen Commit-SHA), `permissions` (kein `permissions:`-Block oder `write-all`), `secrets_in_clear` (etwas, das wie ein Token oder Schlüssel in der Datei aussieht), `injection` (Text von Dritten in einem `run:`-Skript) und `pr_target` (`pull_request_target` mit Checkout des Pull-Request-Codes).
- Optionale Regeln, ausgeschaltet bis Sie sie einschalten: `no_timeout` (ein Job ohne `timeout-minutes`), `secrets_inherit` (`secrets: inherit` beim Aufruf eines wiederverwendbaren Workflows), `own_action_main` (eine Action Ihres eigenen Kontos, die `@main` folgt) und `permissions_top` (kein `permissions:`-Block ganz oben in der Datei, obwohl die Jobs eigene haben). `unpinned_uses` sagt, ob die Action Ihre eigene oder die eines Dritten ist (`lint.own_owners`), und `lint.unpinned_own` kann die eigenen herabstufen oder ausblenden.
- Jeder Befund trägt Regel, Kategorie, Zeilenbereich und Spalten, Schweregrad und getrennt davon die Sicherheit, Gefundenes und Erwartetes, einen kurzen Auszug (leer, wenn die Zeile ein Geheimnis enthalten könnte) und einen Fingerabdruck, der Änderungen an anderen Stellen der Datei übersteht. `--json` gibt alles aus; `--details` zeigt es samt Abhilfe unter jedem Befund. Was die Datei sagt (Detail, Art, Name), wird in jedem Format sicher angezeigt: Text und Vorlage schreiben Steuerzeichen, unsichtbare und richtungsändernde Zeichen als `\uXXXX`, JSON schreibt sie als Escapes, und die Annotation von GitHub trägt es nie. `--details` endet mit der Seite, die die Regel erklärt, damit man die Aussage selbst prüfen kann; `{link}` gibt sie an eine Vorlage, und die Annotation endet damit.
- Die Informationsregel `archived_action` (aus, bis Sie sie einschalten; sie braucht GitHub): Sie listet die von den Dateien verwendeten Actions und wiederverwendbaren Workflows von GitHub auf, deren Repository **archiviert** ist, und bei eingeschaltetem `lint.maintenance.inactive` auch jene ohne Push seit `lint.maintenance.inactive_years` Jahren (standardmäßig 2). Sie fragt GitHub einmal pro Action (`--check-actions` und `--inactive-years N` tun das auf der Kommandozeile; der Monitor liest mit seinem eigenen Kontingent, höchstens `lint.maintenance.max_calls_per_tick` Actions pro Durchlauf, und behält jede Antwort `lint.maintenance.refresh_seconds` lang). Sie informiert nur: Sie hat immer die Stufe Information, lässt `--fail-on` nie fehlschlagen und ändert den Exit-Code nie. Ist GitHub nicht erreichbar, werden die Actions nicht beurteilt, es gibt keinen Hinweis zu ihnen, und die Ausgabe nennt, wie viele nicht gelesen werden konnten.
- Der Exit-Code ist 1, wenn ein Fund `--fail-on` erreicht (Standard `bad`); so eignet er sich als Pre-Push-Hook. Sieht der Monitor Ihre Klone, fügt er dem Tagesbericht außerdem eine Zeile hinzu. Mit `--remote` ist der Exit-Code 2, wenn ein Repository nicht gelesen werden konnte (es existiert nicht oder ist für das Token nicht sichtbar, SSO nicht autorisiert, kein Netz) oder sein Name nicht `OWNER/REPO` ist: Ein nicht gelesenes Repository gilt nie als sauber. Dasselbe gilt für einen genannten Ordner oder eine Datei, die nicht existiert, und für eine Workflow-Datei, die nicht gelesen werden kann: Sie wird auf der Fehlerausgabe genannt, die übrigen werden weiter geprüft, und der Exit-Code ist 2.
- Richtlinie als Code (`lint.policy.enabled`, standardmäßig aus): Der Monitor wendet `config/lint_policy.json` aus seinem eigenen Ordner an, nie eine Datei des untersuchten Repositories: Schweregrad und Schalter je Regel, Abweichungen für Repositories, die auf ein Muster passen, und Ausnahmen mit Begründung. Eine Datei mit irgendeinem Fehler wird gar nicht angewendet und das Linter-Panel nennt den Grund. Beispiel: `monitor/assets/examples/lint_policy.example.json`.
- Ein Wert, der wie ein Geheimnis aussieht, wird eingestuft, ohne je ausgegeben oder gespeichert zu werden: ein bekanntes Token-Format oder eine lange Zeichenkette mit hoher Entropie ist ernst (`bad`), ein lesbarer Platzhalter wie `placeholder`, `dummy`, `changeme` oder `ci` ist nur eine Information, alles andere eine Warnung, und `${{ secrets.X }}`, `${X}` oder ein leerer Wert ist kein Fund. Um einen Fund zu unterdrücken, schreiben Sie einen Kommentar in seine Zeile oder die davor: `# monitor-lint: ignore secrets_in_clear weil es ein Platzhalter für docker compose config ist` (ein Regelname oder `all`); oder tragen Sie Muster `Repository:Datei:Regel`, mit `*`, in die Einstellung `lint.ignore` ein.


## Die Konsolenansicht: `bin/tui.py`

- `pip install rich`, dann `py -3 bin/tui.py [--port 8765] [--refresh 5] [--once] [--theme dark|light]`. Sie zeichnet ein Live-Raster mit dem, was läuft, den roten Workflows, der Signatur-Warteschlange und dem Bericht, gelesen vom laufenden Monitor auf `127.0.0.1` (kein GitHub-Kontingent).
- Sie ist nur lesend: Keine Taste startet neu, schließt oder schreibt etwas. Ohne Rich nennt sie die Installation und endet mit Code 3; der Monitor und seine Tests brauchen Rich nie.
- Die interaktive Terminalanwendung `bin/tui_textual.py` (`pip install textual`; mit `--lite` für die Lite-Ausgabe) bearbeitet im Reiter Einstellungen die einfachen Einstellungen der aufgeführten Gruppen, **Listen** (Einträge durch Kommas getrennt: `a, b, c`) und **Zahlen-Maps** (`name=3, other=5`); der Server prüft jeden Wert erneut, und die Sicherheitsoptionen lassen sich nur auf der Seite ändern.

## Angriffsregeln des Workflow-Linters

Optionale Regeln zu echten Angriffen, alle aus, bis Sie sie im Reiter Einstellungen (Unterreiter Workflow-Linter) oder mit `lint.rules.<rule>.enabled` einschalten. Sie lesen nur den Text der Workflow-Dateien: Sie rufen nichts auf und schreiben nichts. Schalten Sie die wichtigen ein und stellen Sie einen einzelnen Fund mit `# monitor-lint: ignore <rule>` stumm.

`--use-settings`: wendet die lint-Einstellungen aus actions_monitor.json an (optionale Regeln, Listen, Ausnahmen); ohne die Option gelten die Standardwerte.

`--log FILE`: liest das Log eines Laufs (eine Datei oder - für die Standardeingabe) mit den Regeln, die Logs lesen; braucht --use-settings und die eingeschaltete Regel; für mehrere Logs wiederholen

`--ledger FILE`: Datei, in der die Commits der in den Logs gesehenen Tags und Branches gemerkt werden (die Regel mutable_ref_moved braucht sie); überschreibt lint.ledger_file

`--oidc-inventory`: listet als JSON die Jobs der Workflows, die Cloud-Zugangsdaten per OIDC holen, mit dem Subject, das die Vertrauensrichtlinie akzeptieren muss (nichts wird geprüft oder abgefragt)

`--make-lock PATH`: gibt die Lock-Datei (.github/workflows.lock.json) der Workflows unter PFAD aus: der Commit jeder Action stammt aus ihrer Referenz, aus den mit --log gegebenen Logs oder, mit --resolve, von GitHub

`--resolve`: fragt mit --make-lock GitHub nach Commit und Repository-Nummer der Referenzen, die sonst nichts auflöst (im Aufruflimit; nie auf einem abgeschotteten Rechner)

- `hidden_unicode` (`lint.rules.hidden_unicode.enabled`): unsichtbare oder bidirektionale Zeichen in der Datei. Löschen Sie sie: Die Datei muss für Menschen und Runner gleich lauten.
- `self_hosted_fork` (`lint.rules.self_hosted_fork.enabled`): ein selbst gehosteter Runner führt Pull Requests von Forks aus. Nutzen Sie für Pull Requests einen Runner von GitHub, oder verlangen Sie eine Freigabe und Wegwerf-Runner.
- `cache_poisoning` (`lint.rules.cache_poisoning.enabled`): ein Cache-Schlüssel enthält Text, den ein Fork bestimmt. Bilden Sie den Schlüssel aus Lockfiles und System, nie aus Branch oder Titel eines Pull Requests.
- `fork_artifact` (`lint.rules.fork_artifact.enabled`): ein Artefakt eines anderen Laufs wird mit Rechten verwendet. Behandeln Sie es als nicht vertrauenswürdig: getrennt entpacken, Inhalt prüfen und nie ausführen.
- `unsafe_pr_checkout` (`lint.rules.unsafe_pr_checkout.enabled`): allow-unsafe-pr-checkout lässt Code eines Pull Requests herein. Entfernen Sie es, oder verlegen Sie die Arbeit in einen pull_request-Lauf ohne Secrets.
- `bot_condition` (`lint.rules.bot_condition.enabled`): eine Bedingung vertraut dem Namen eines Bots. Prüfen Sie, wer den Pull Request geöffnet hat (user.login) und das Ereignis, nicht den letzten Akteur.
- `input_injection` (`lint.rules.input_injection.enabled`): eine Eingabe des Laufs wird in ein Skript eingefügt. Übergeben Sie den Wert über env: und setzen Sie die Variable im Skript in Anführungszeichen.
- `env_file_write` (`lint.rules.env_file_write.enabled`): ein Skript schreibt fremde Daten nach GITHUB_ENV oder GITHUB_PATH. Prüfen Sie den Wert vor dem Schreiben, oder nutzen Sie eine Schrittausgabe.
- `agent_surface` (`lint.rules.agent_surface.enabled`): ein KI-Agent oder seine Einstellungen lassen sich von außen steuern. Geben Sie Agenten nur vertrauenswürdigen Text und schreiben Sie ihre Einstellungen nie aus einem Workflow.
- `checkout_credentials` (`lint.rules.checkout_credentials.enabled`): checkout lässt das Token im Repository-Ordner zurück. Setzen Sie persist-credentials: false, sofern kein späterer Schritt pushen muss.
- `static_cloud_key` (`lint.rules.static_cloud_key.enabled`): ein langlebiger Cloud-Schlüssel statt OpenID Connect. Nutzen Sie role-to-assume mit id-token: write und löschen Sie den gespeicherten Schlüssel.
- `github_app_scope` (`lint.rules.github_app_scope.enabled`): ein GitHub-App-Token mit allen Rechten oder ohne Widerruf. Fordern Sie nur die nötigen Rechte an (permission-*) und lassen Sie das Token widerrufen.
- `secret_in_command` (`lint.rules.secret_in_command.enabled`): ein Secret wird in einen Befehl eingefügt. Übergeben Sie es über env: oder die Standardeingabe, nie als Text des Befehls.
- `secret_build_arg` (`lint.rules.secret_build_arg.enabled`): ein Secret steht in einem Build-Argument eines Images. Build-Argumente bleiben im Image: Nutzen Sie stattdessen Build-Secrets.
- `context_dump` (`lint.rules.context_dump.enabled`): alle Secrets oder ein ganzer Kontext werden ausgegeben. Nennen Sie nur das benötigte Secret und serialisieren Sie nie einen Kontext.
- `debug_access` (`lint.rules.debug_access.enabled`): eine Debug-Sitzung oder Remote-Shell bleibt offen. Entfernen Sie den Debug-Schritt oder die Variable, sobald der Fehler gefunden ist.
- `publish_job` (`lint.rules.publish_job.enabled`): ein Job veröffentlicht ohne geschützte Umgebung oder baut im selben Job. Geben Sie dem Veröffentlichungs-Job eine Umgebung und bauen Sie in einem Job ohne Secrets.
- `pipe_to_shell` (`lint.rules.pipe_to_shell.enabled`): ein Download wird direkt in einer Shell ausgeführt. Laden Sie in eine Datei, prüfen Sie Hash oder Signatur und führen Sie sie dann aus.
- `unpinned_image` (`lint.rules.unpinned_image.enabled`): ein Container-Image ist nicht per Digest fixiert. Schreiben Sie das Image als name@sha256:..., damit ein verschobenes Tag es nicht ändert.
- `unlocked_install` (`lint.rules.unlocked_install.enabled`): eine Installation ohne Bindung an ein Lockfile. Installieren Sie aus dem Lockfile, fixieren Sie Abhängigkeiten auf einen Commit und überspringen Sie Installationsskripte.
- `masked_failure` (`lint.rules.masked_failure.enabled`): ein Fehler wird verdeckt und der Lauf bleibt grün. Entfernen Sie continue-on-error oder || true, oder prüfen Sie das Ergebnis in einem späteren Schritt.
- `write_unused` (`lint.rules.write_unused.enabled`): ein Job verlangt Schreibzugriff, seine Schritte lesen nur. Geben Sie dem Job nur Lesezugriff oder verschieben Sie den schreibenden Schritt.
- `static_publish_credential` (`lint.rules.static_publish_credential.enabled`): ein Paket wird mit gespeicherten Zugangsdaten veröffentlicht. Nutzen Sie Trusted Publishing mit id-token: write und löschen Sie die gespeicherten Daten.
- `unmasked_secret` (`lint.rules.unmasked_secret.enabled`): ein Secret wird Feld für Feld gelesen, seine Teile sind nicht maskiert. Speichern Sie jeden Wert als eigenes Secret oder maskieren Sie ihn vorher.
- `obfuscated_code` (`lint.rules.obfuscated_code.enabled`): kodierter Text wird dekodiert und ausgeführt. Halten Sie das Skript lesbar im Repository und führen Sie diese Datei aus.
- `with_injection` (`lint.rules.with_injection.enabled`): fremder Text wird in eine Eingabe eingefügt, die die Action ausführt. Übergeben Sie den Wert über env: und setzen Sie die Variable in Anführungszeichen.
- `privilege_escalation` (`lint.rules.privilege_escalation.enabled`): ein Schritt öffnet auf dem Rechner mehr Zugriff als nötig. Vermeiden Sie --privileged, den Docker-Socket, Modus 777 und sudo ohne Passwort.
- `secret_egress` (`lint.rules.secret_egress.enabled`): ein Schritt mit einem Secret sendet Daten an einen anderen Host. Prüfen Sie, ob der Host erwartet ist; geben Sie solchen Schritten keine Secrets.
- `fork_code_with_secrets` (`lint.rules.fork_code_with_secrets.enabled`): ein privilegierter Lauf holt einen Pull Request in einen Job mit Secrets. Trennen Sie die Arbeit: ohne Secrets bauen und diese in einem anderen Job nutzen.
- `moving_pr_ref` (`lint.rules.moving_pr_ref.enabled`): der Checkout folgt einer Pull-Request-Ref, die sich nach der Freigabe bewegen kann. Holen Sie genau den geprüften Commit-SHA.
- `no_concurrency` (`lint.rules.no_concurrency.enabled`): ein veröffentlichender Workflow hat keine Concurrency-Gruppe. Fügen Sie eine Concurrency-Gruppe hinzu, damit sich Veröffentlichungen nicht überlappen.
- `deprecated_runner_syntax` (`lint.rules.deprecated_runner_syntax.enabled`): ein entfernter oder unsicherer Workflow-Befehl wird verwendet. Schreiben Sie in GITHUB_OUTPUT, GITHUB_STATE, GITHUB_ENV oder GITHUB_PATH.
- `adhoc_install` (`lint.rules.adhoc_install.enabled`): ein Paket wird nur mit seinem Namen installiert, ohne Version oder Manifest. Tragen Sie es mit gesperrter Version in ein Manifest ein oder legen Sie die Version fest.
- `tainted_output` (`lint.rules.tainted_output.enabled`): ein Skript nutzt eine Ausgabe mit fremdem Text. Übergeben Sie die Ausgabe über env: und setzen Sie die Variable in Anführungszeichen.
- `build_of_fork_code` (`lint.rules.build_of_fork_code.enabled`): Code eines Pull Requests wird mit Rechten gebaut oder ausgeführt. Bauen Sie ihn in einem pull_request-Lauf, der keine Secrets hat.
- `mutable_remote_code` (`lint.rules.mutable_remote_code.enabled`): ein Skript liest eine Datei aus einem Branch oder dem neuesten Release. Verwenden Sie die URL eines Commits oder einer Version und prüfen Sie die Prüfsumme.
- `unsigned_release` (`lint.rules.unsigned_release.enabled`): ein Release wird ohne Signatur oder Attestierung veröffentlicht. Signieren Sie die Dateien oder fügen Sie eine Build-Attestierung hinzu.
- `app_key_in_pr` (`lint.rules.app_key_in_pr.enabled`): der private Schlüssel einer GitHub App ist in einem Pull-Request-Lauf erreichbar. Bewahren Sie den Schlüssel in einer geschützten Umgebung auf.
- `sha_without_version` (`lint.rules.sha_without_version.enabled`): eine Action ist ohne Versionshinweis auf einen Commit festgelegt. Ergänzen Sie die Version als Kommentar hinter dem Commit-SHA.
- `broad_trigger` (`lint.rules.broad_trigger.enabled`): der Auslöser startet bei mehr Ereignissen als nötig. Begrenzen Sie ihn mit branches oder types.
- `unknown_needs` (`lint.rules.unknown_needs.enabled`): ein Job wartet auf einen Job, den es nicht gibt, oder liest ihn. Nennen Sie in needs einen vorhandenen Job und tragen Sie dort jeden gelesenen Job ein.
- `unknown_step_ref` (`lint.rules.unknown_step_ref.enabled`): ein Ausdruck liest einen Schritt, der nicht im Job ist. Geben Sie dem Schritt diese id oder korrigieren Sie den Namen im Ausdruck.
- `duplicate_step_id` (`lint.rules.duplicate_step_id.enabled`): zwei Schritte eines Jobs haben dieselbe id. Geben Sie jedem Schritt eine eigene id.
- `invalid_cron` (`lint.rules.invalid_cron.enabled`): ein Zeitplan, den GitHub so nicht einhalten kann. Verwenden Sie fünf gültige Felder und lassen Sie mindestens fünf Minuten zwischen den Läufen.
- `outdated_action` (`lint.rules.outdated_action.enabled`): eine verbreitete Aktion in einer Version mit ausgemustertem Node. Wechseln Sie auf eine aktuelle Hauptversion der Aktion.
- `typosquat_action` (`lint.rules.typosquat_action.enabled`): der Besitzer oder der Name der Aktion unterscheidet sich um einen Buchstaben von einem bekannten. Prüfen Sie Besitzer und Namen Buchstabe für Buchstabe, bevor Sie ihnen vertrauen.
- `forbidden_action` (`lint.rules.forbidden_action.enabled`): eine Action, die Ihre Listen nicht erlauben. Nutzen Sie eine erlaubte Action oder tragen Sie sie nach Prüfung in lint.actions.allowed ein. (`lint.actions.allowed`, `lint.actions.forbidden`)
- `cache_write_privileged` (`lint.rules.cache_write_privileged.enabled`): ein privilegierter oder veröffentlichender Lauf schreibt in den Cache. Dort den Cache nur lesen (cache-mode: read oder lookup-only: true) oder nicht nutzen.
- `unnamed_definition` (`lint.rules.unnamed_definition.enabled`): ein Workflow oder Job ohne Namen. Geben Sie ihm einen Namen, der sagt, was er tut.
- `dynamic_vars` (`lint.rules.dynamic_vars.enabled`): der Name einer Variable entsteht erst zur Laufzeit. Nennen Sie jede gelesene Variable beim Namen, statt vars zu indizieren.
- `escalation_pair` (`lint.rules.escalation_pair.enabled`): ein von Fremden auslösbares Ereignis mit Schreibzugriff und gespeichertem Secret zugleich. Aufteilen: der offene Teil ohne Secrets und Schreibrecht, der privilegierte Teil hinter einer Freigabe.
- `dependabot_exec` (`lint.rules.dependabot_exec.enabled`): Dependabot darf Code der aktualisierten Pakete ausführen. Setzen Sie insecure-external-code-execution auf deny.
- `repo_jacking` (`lint.rules.repo_jacking.enabled`): der Besitzer der Action ist weg oder das Repository wurde umbenannt. Prüfen Sie, wer heute unter dem Namen antwortet, und fixiere das echte Repository auf einen Commit.
- `ref_version_mismatch` (`lint.rules.ref_version_mismatch.enabled`): der fixierte Commit ist nicht die Version aus dem Kommentar. Fixiere den Commit dieses Tags oder korrigieren Sie den Kommentar.
- `impostor_commit` (`lint.rules.impostor_commit.enabled`): der fixierte Commit liegt auf keinem Tag, Branch-Ende oder Hauptzweig. Er könnte nur in einem Fork existieren: fixiere den Commit eines veröffentlichten Tags.
- `false_green` (`lint.rules.false_green.enabled`): ein Grün, das lügen kann: ein Befehl, eine Option oder ein letzter Job, der den Fehler ignoriert. Lassen Sie den Fehler das Ergebnis des Schritts erreichen oder lesen Sie das Ergebnis der benötigten Jobs.
- `artifact_retention` (`lint.rules.artifact_retention.enabled`): ein veröffentlichender Workflow behält seine Artefakte für die Standardzeit. Setzen Sie retention-days bei jedem hochgeladenen Artefakt.
- `image_registry` (`lint.rules.image_registry.enabled`): ein veröffentlichender Workflow nutzt eine nicht erlaubte Image-Registry. Nutzen Sie eine erlaubte Registry oder tragen Sie diese in lint.allowed_registries ein.
- `workflow_owners` (`lint.rules.workflow_owners.enabled`): kein Code-Owner prüft Änderungen an den Workflows. Geben Sie .github/ in CODEOWNERS einen Owner und verlangen Sie sein Review.
- `bot_automerge` (`lint.rules.bot_automerge.enabled`): ein Workflow führt die Pull Requests eines Bots zusammen, ohne auf Prüfungen zu warten oder das Update zu begrenzen. Nutzen Sie Auto-Merge mit Pflichtprüfungen, nie --admin, und begrenzen Sie es nach Update-Art.
- `moving_tag` (`lint.rules.moving_tag.enabled`): eine Action wird über ein Tag oder einen Branch benannt, der sich planmäßig bewegt. Fixieren Sie sie auf einen Commit oder zumindest auf eine veröffentlichte Version.
- `tag_pin` (`lint.rules.tag_pin.enabled`): alles per Digest: eine Action ist nicht auf einen Commit fixiert. Fixieren Sie sie auf einen Commit; Actions, die ein Tag verlangen, gehören in lint.tag_required.
- `package_registry` (`lint.rules.package_registry.enabled`): ein Paketmanager des Repositorys hat eine unsichere Registry-Einstellung. Nutzen Sie https, Tokens aus der Umgebung und nur einen Index.
- `package_lifecycle` (`lint.rules.package_lifecycle.enabled`): eine Datei des Repositorys führt beim Installieren der Pakete Code aus. Prüfen Sie, was ausgeführt wird, und installieren Sie möglichst ohne Skripte.
- `package_cooldown` (`lint.rules.package_cooldown.enabled`): der Paketmanager nimmt eine Version sofort nach der Veröffentlichung. Setzen Sie ein Mindestalter für Veröffentlichungen in seiner Konfiguration.
- `lockfile_integrity` (`lint.rules.lockfile_integrity.enabled`): ein Lockfile fehlt oder ein Paket darin hat keine Prüfsumme. Führen Sie ein Lockfile mit Prüfsumme für jedes Paket, geladen über https.
- `versioned_binary` (`lint.rules.versioned_binary.enabled`): ein kompiliertes Binärprogramm liegt im Repository. Bauen Sie es in der CI oder tragen Sie es mit sha256 in lint.allowed_binaries ein.
- `sts_policy` (`lint.rules.sts_policy.enabled`): eine octo-sts-Richtlinie ist zu weit, gewährt Schreibzugriff oder fehlt für einen Workflow. Nennen Sie ein genaues Subject, gewähren Sie nur das Nötige und führen Sie je Identität eine Richtlinie.
- `self_repository` (`lint.rules.self_repository.enabled`): ein Workflow ruft das eigene Repository mit vollem Namen und Referenz auf. Nutzen Sie die lokale Form ./pfad, damit derselbe Commit läuft.
- `dependabot_cooldown` (`lint.rules.dependabot_cooldown.enabled`): Dependabot schlägt Versionen sofort nach Veröffentlichung vor. Ergänzen Sie in dependabot.yml je Ökosystem einen cooldown.
- `evil_merge` (`lint.rules.evil_merge.enabled`): ein Merge-Commit ändert eine Datei ohne Konflikt. Sehen Sie nach, was der Merge hinzufügte, und verschieben Sie echte Änderungen in einen geprüften Commit.
- `compromised_action` (`lint.rules.compromised_action.enabled`): eine Action, die nachweislich kompromittiert wurde. Fixieren Sie einen selbst geprüften Commit oder ersetzen Sie sie, und rotieren Sie die lesbaren Secrets.
- `advisory_action` (`lint.rules.advisory_action.enabled`): für die Version einer Action gibt es eine Sicherheitsmeldung. Wechseln Sie auf die korrigierte Version der Meldung und rotieren Sie Secrets, falls verlangt.
- `composite_action` (`lint.rules.composite_action.enabled`): eine Composite-Action nutzt weiter unten eine nicht fixierte Action. Wählen Sie eine Action, die fixiert, was sie nutzt, oder bitten Sie den Autor darum.
- `fresh_action` (`lint.rules.fresh_action.enabled`): eine erst vor wenigen Tagen veröffentlichte Action-Version. Warten Sie die Karenzzeit ab und fixieren Sie sie per Commit.
- `missing_action` (`lint.rules.missing_action.enabled`): die Referenz enthält keine Action, oder das Repository der Action ist umgezogen. Nennen Sie Besitzer und Repository von heute und eine Referenz mit action.yml.
- `lint.scripts.enabled`: mit aktivem `hidden_unicode` werden auch die ausgeführten Skripte und die unter `.github` gelesen.
- `no_actions_updates` (`lint.rules.no_actions_updates.enabled`): nichts hält die Actions des Repositorys aktuell. Fügen Sie in .github/dependabot.yml einen Eintrag github-actions hinzu oder nutzen Sie Renovate.
- `unknown_key` (`lint.rules.unknown_key.enabled`): ein Schlüssel, den GitHub an dieser Stelle nicht kennt. Prüfen Sie Schreibweise und Einrückung des Schlüssels.
- `invalid_matrix` (`lint.rules.invalid_matrix.enabled`): eine Matrix, die GitHub nicht auflösen kann. Geben Sie jeder Achse eine nicht leere Liste und schließe nur vorhandene Achsen aus.
- `invalid_glob` (`lint.rules.invalid_glob.enabled`): ein Branch- oder Pfadfilter, der so nicht greifen kann. Korrigieren Sie das Muster; kombiniere einen Filter nicht mit seiner -ignore-Form und nutzen Sie nicht nur Verneinungen.
- `action_metadata` (`lint.rules.action_metadata.enabled`): die action.yml Ihrer eigenen Action ist unvollständig oder veraltet. Geben Sie ihr name, description und ein unterstütztes runs.using; jeder run-Schritt einer Composite-Action braucht shell.
- `context_unavailable` (`lint.rules.context_unavailable.enabled`): ein Kontext, den GitHub in diesem Schlüssel nicht bietet. Verlege den Wert in einen Schlüssel mit diesem Kontext oder reiche ihn über env oder outputs weiter.
- `unknown_function` (`lint.rules.unknown_function.enabled`): eine Funktion, die GitHub nicht oder nicht in diesem Schlüssel kennt. Prüfen Sie den Namen; Statusfunktionen gehören in if: und hashFiles in Schritte.
- `lint.evaluate.enabled`: in der Datei geschriebene Bedingungen und Matrixwerte entfernen unmögliche Injektionsbefunde.
- `unreachable_job` (`lint.rules.unreachable_job.enabled`): ein Job, den kein Ereignis des Workflows je starten kann. Korrigieren Sie sein if: oder den Job, auf den er wartet, oder entfernen Sie ihn.
- `attack_path` (`lint.rules.attack_path.enabled`): ein Außenstehender hat einen Weg von einem Auslöser zu Secrets, einem schreibenden Token oder Ihrem Runner. Unterbrich ein Glied: sichere den Job ab, übernimm keine fremden Inhalte oder lass nichts Erreichbares.
- `lint.simulate.enabled`: Befunde hinter einer für Außenstehende unpassierbaren Schranke informieren nur.
- `--questions` zeigt je Job, wer ihn starten kann, wessen Inhalt er nimmt und ob er läuft, jeweils belegt, angenommen oder unbekannt.
- `reusable_call` (`lint.rules.reusable_call.enabled`): ein Aufruf eines wiederverwendbaren Workflows passt nicht zu dessen Deklaration. Übergib nur deklarierte Eingaben und Secrets, alle erforderlichen, und rufe eine Datei mit workflow_call auf.
- `undeclared_reference` (`lint.rules.undeclared_reference.enabled`): ein Workflow liest eine Eingabe oder ein Secret, das er nicht deklariert. Deklariere es unter workflow_call oder workflow_dispatch oder korrigieren Sie den Namen.
- `unknown_with` (`lint.rules.unknown_with.enabled`): with: übergibt eine Eingabe, die die Action nicht deklariert. Verwenden Sie eine in der action.yml dieser Action aufgeführte Eingabe.
- `--uses` gibt je `uses:` einen Datensatz aus (Form, Ref, Fixierung, Versionshinweis). Gelesen wird zeilenweise: ein `uses:` aus Ankern oder Flow-Mappings wird nicht gesehen.
- `lint.local_actions.enabled`: die von den Workflows genutzten Composite-Actions werden mit den aktiven Regeln gelesen.
- `lint.actions_table.enabled`: `config/lint_actions.json` = `{"version": 1, "oldest_major": {"owner/name": 3}}`.
- `actionlint` (`lint.rules.actionlint.enabled`): Befund von actionlint (auf diesem Rechner installiert). Folgen Sie der Erklärung des actionlint-Codes.
- `zizmor` (`lint.rules.zizmor.enabled`): Befund von zizmor (auf diesem Rechner installiert). Folgen Sie der Erklärung des zizmor-Codes.
- `shellcheck` (`lint.rules.shellcheck.enabled`): Befund von shellcheck (auf diesem Rechner installiert). Folgen Sie der Erklärung des shellcheck-Codes.
- `--startup` hilft bei einem nicht gestarteten Lauf (STARTUP_FAILURE): nur die Gültigkeitsregeln laufen, alle an.
- `lint.strict_config.enabled`: falsch geschriebene Sicherheitseinträge und ungültige oder ausufernde Muster werden benannt statt verworfen.
- `image_index_digest` (`lint.rules.image_index_digest.enabled`): der Digest des Images gehört zu einer Plattform, nicht zum Index seines Tags. Fixieren Sie den Digest des Index (den des Tags), damit jede Architektur ihr Image findet.
- `image_stale_digest` (`lint.rules.image_stale_digest.enabled`): das Tag des Images zeigt jetzt auf ein anderes Image, oder die Registry hat diesen Digest nicht mehr. Lesen Sie den Digest des Tags neu und aktualisieren Sie die Fixierung, oder wählen Sie ein Image, das noch existiert.
- `executed_sha` (`lint.rules.executed_sha.enabled`): Ein Lauf lud eine Action über ein Tag oder einen Branch: das Log nennt den Commit, der wirklich lief. Fixieren Sie die Action auf den genannten Commit, mit der Version als Kommentar, und prüfen Sie diesen Commit einmal.
- `mutable_ref_moved` (`lint.rules.mutable_ref_moved.enabled`): ein Tag oder Branch wurde auf einen anderen Commit aufgelöst als beim letzten gelesenen Lauf. Behandeln Sie es als möglichen Angriff: vergleichen Sie die beiden Commits, fixieren Sie den geprüften und rotieren Sie die Secrets, die diese Läufe lesen konnten.
- `unresolved_action` (`lint.rules.unresolved_action.enabled`): ein Lauf fand eine Action nicht: das Log nennt den Grund (eine Referenz, die es nicht gibt, ein umgezogenes oder verschwundenes Repository). Nennen Sie Besitzer und Repository von heute (Log oder GitHub sagen, wohin es ging) und eine Referenz, die existiert; ist es verschwunden, ersetzen Sie die Action.
- `oidc_exchange` (`lint.rules.oidc_exchange.enabled`): ein Lauf konnte sein OIDC-Token nicht bei der Cloud eintauschen: das Log nennt Anbieter und Art des Fehlers. Prüfen Sie drei Dinge zusammen: id-token: write im Job, die Audience und das Subject der Vertrauensrichtlinie (das Log zeigt das gesendete).
- `oidc_identity` (`lint.rules.oidc_identity.enabled`): ein Job holt Cloud-Zugangsdaten per OIDC mit einem Subject, das nur ein Branch oder ein Pull Request ist, keine Umgebung. Geben Sie dem Job eine Umgebung mit Pflicht-Reviewern und lassen Sie die Vertrauensrichtlinie nur repo:OWNER/REPO:environment:NAME akzeptieren.
- `oidc_untrusted_action` (`lint.rules.oidc_untrusted_action.enabled`): eine Action von Dritten läuft in einem Job, der das Identitätstoken der Cloud anfordern kann, ohne per Commit fixiert zu sein oder ohne einen Eigentümer, dem Sie vertrauen. Benennen Sie die Action mit ihrem vollständigen Commit und tragen Sie ihren Eigentümer in lint.cloud_trust_owners ein, sobald Sie sie geprüft haben; nichts wird blockiert, der Rest wird nur gemeldet.
- `oidc_subject` (`lint.rules.oidc_subject.enabled`): ein Job holt Cloud-Zugangsdaten per OIDC in einer Datei, die auch bei einem von Außenstehenden ausgelösten Ereignis läuft, oder mit der Token-Berechtigung für die ganze Datei. Geben Sie id-token: write nur dem Job, der es braucht, stellen Sie ihn hinter eine Umgebung und halten Sie von Außenstehenden ausgelöste Ereignisse aus der Datei fern, die Cloud-Zugangsdaten holt.
- `phone_home_action` (`lint.rules.phone_home_action.enabled`): eine Action sendet Daten über den Lauf an einen Dienst ihres Herstellers. Stellen Sie sicher, dass dieses Ziel Ihre Entscheidung ist: lesen Sie, was gesendet wird, und tragen Sie akzeptierte Actions in lint.phone_home_allowed ein. Kopien von Actions, die durch Verschieben der Tags mit einem Original abgeglichen werden, gehören in `lint.phone_home_mirrors`: eine Referenz darauf, die kein Commit ist, wird mit der Art `mirror` gemeldet.
- `workflow_lockfile` (`lint.rules.workflow_lockfile.enabled`): die Lock-Datei der Workflows fehlt oder passt nicht zu dem, was die Workflows verwenden. Erzeugen Sie .github/workflows.lock.json mit lint-workflows --make-lock, prüfen Sie es in einem Pull Request und erneuern Sie es, wenn sich eine Action ändert.
  Klassen (`kind`): `no_token_permission`, `trust_denied`, `provider_missing`, `audience_mismatch`, `permission_denied`, `token_expired`; Anbieter (aws, azure, gcp, octo-sts) und das vom Lauf gesendete Subject stehen im Detail.


## Actions, die Daten senden (eingebaute Tabelle von `phone_home_action`)

| Action | Host | Was gesendet wird | Lizenz | Quelle |
|---|---|---|---|---|
| `step-security/harden-runner` | stepsecurity.io | was der Lauf im Netzwerk und in seinen Dateien tut, für die Insights-Seite des Dienstes | Apache-2.0 | https://github.com/step-security/harden-runner |
| `codecov/codecov-action` | codecov.io | die Abdeckungsberichte und die Daten des Commits | MIT | https://github.com/codecov/codecov-action |
| `coverallsapp/github-action` | coveralls.io | die Abdeckungsdaten der Testsuite | MIT | https://github.com/coverallsapp/github-action |
| `getsentry/action-release` | sentry.io | das Release und, auf Wunsch, die Source Maps | Apache-2.0 | https://github.com/getsentry/action-release |
| `ossf/scorecard-action` | securityscorecards.dev | die Analyseergebnisse, nur mit `publish_results: true` | Apache-2.0 | https://github.com/ossf/scorecard-action |

Die Lizenz ist die, die GitHub für das Repository der Action angibt; die Quelle ist seine Seite. Die Tabelle listet bekannte Fälle, sie ist keine Prüfung: eine Action, die fehlt, gilt nicht als unbedenklich.


**Ein Repository, das Sie nicht geschrieben haben.** `actionlint`, `zizmor` und `shellcheck` werden nur in den absoluten Ordnern des PATH gesucht, nie im aktuellen Ordner oder im Repository (unter Windows nur `.exe`), bekommen weder Token noch andere Zugangsdaten, ignorieren die Konfigurationsdateien des Repositorys und werden nur namentlich (`--select`) oder in den Einstellungen eingeschaltet, nicht durch `--init`. git läuft mit abgeschalteten Programmen der lokalen Konfiguration. Ein Link, der aus dem Ordner führt, wird an nichts weitergegeben. Ein Ausdruck, dessen Wiederholungen denselben Text nehmen können (`\s*\s*x`, `.*a.*b`), wird abgelehnt. Die Regel `pr_target` erkennt auch `"on":` in Anführungszeichen, `refs/pull/N/merge` und `git fetch`/`gh pr checkout` des Pull Requests. Ein fehlgeschlagener Lesevorgang und eine eingeschaltete Regel, die nicht laufen konnte (isolierter Modus oder ohne `--check-actions`), ergeben das Urteil `unknown` und Exitcode 2 (die reine Informationsregel `archived_action` sagt nur, was sie nicht lesen konnte). Eine Referenz, die GitHub diesem Token nicht zeigt, ist `not_visible`; die Sperrdatei meldet außerdem `sha_moved` (Tag oder Branch bedeutet heute einen anderen Commit) und `ref_gone`.

## Lock-Datei der Workflows (`workflow_lockfile`)

Die Datei ist `.github/workflows.lock.json` (JSON, höchstens 512 KiB). `lint-workflows --make-lock PFAD` gibt eine aus; legen Sie sie im Repository ab und prüfen Sie sie wie Code. Das Format dieser Datei ist vorläufig und unser eigenes, bis es ein offizielles gibt.

```json
{"format": 1, "locked_at": "YYYY-MM-DD", "actions": {"owner/action@v4": {"sha": "<40 hex>", "repo_id": 123456}}}
```

`format` ist 1. `locked_at` ist der Tag der Erstellung oder Erneuerung. Jeder Schlüssel von `actions` ist der Text von `uses:` wie geschrieben (klein; mit dem Pfad einer Action in einem Ordner und einem wiederverwendbaren Workflow). `sha` ist der Commit, den die Referenz meinte. `repo_id` (optional) ist die Nummer des Repositorys: sie übersteht eine Umbenennung und ändert sich, wenn jemand anderes das Repository löscht und neu anlegt.

Die Regel meldet: `missing` (externe Actions, keine Datei), `unreadable`, `unlocked` (ein `uses:`, das nicht in der Datei steht), `sha_moved`, `ref_gone`, `sha_mismatch` (eine Referenz, die ein Commit ist, nennt einen anderen Commit), `bad_entry`, `stale` (älter als `lint.lock_max_age_days`), `unowned` (CODEOWNERS deckt die Datei nicht ab) und, mit Abfrage bei GitHub im Rahmen von `lint.online.max_calls`, `repo_changed` oder `repo_gone` (die Repository-Nummer ist nicht die in der Datei).

## Regel `container_input_name`: Eingaben mit Bindestrich in einer Container-Action

Optional (`lint.rules.container_input_name.enabled`, standardmäßig aus, Stufe `warn`). Für ein Repository mit einer Action, die in einem Container läuft (`runs.using: docker` in `action.yml`), sucht sie die Falle der Eingaben mit Bindestrich: GitHub übergibt `fail-on-findings` als `INPUT_FAIL-ON-FINDINGS` an das Programm, mit Bindestrichen, ein Skript, das `INPUT_FAIL_ON_FINDINGS` liest, sieht den Wert also nie (und ein Modus, der nur warnt, hört lautlos auf zu funktionieren). Der Fund nennt Skript, Zeile und Eingabe; auch die Shell-Form `$INPUT_FAIL-ON-FINDINGS` wird genannt, weil die Shell den Namen am Bindestrich abschneidet. Den Wert mit `printenv` oder aus der Umgebung der Sprache lesen.

## Sicherheit des Linters

Eigene Ausdrücke werden abgelehnt, wenn sie länger als 200 Zeichen sind, eine wiederholte Gruppe wiederholen, eine Alternative wiederholen, Rückverweise nutzen oder mehr als fünf Wiederholungen enthalten. Ein fehlerhafter Eintrag in `lint.ignore` wird vom Monitor gemeldet. Eine Workflow-Datei, die als Link aus dem geprüften Ordner führt, wird nicht gelesen.

## Empfindlichkeit und Sicherheit

`--sensitivity auditor` (Standard) zeigt alles, `pedantic` lässt geringe Sicherheit weg, `regular` auch Hinweise. `--min-confidence medium` setzt eine Untergrenze. In der Richtliniendatei: `sensitivity`, `min_confidence`.

## Ignorieren und filtern

`--ignore ci.yml:unpinned_uses:6` lässt eine Stelle weg, `--exclude-path 'release*'` Dateien, `--exclude-message 'actions/'` Befunde nach Text. Die Kommentarzeile `# monitor-lint: ignore-file no_timeout` schaltet eine Regel für die ganze Datei stumm.

## Baseline

Den Linter ohne Lärm einführen: einmal `--write-baseline lint_baseline.json`, danach `--baseline lint_baseline.json`. Ein Befund wird auch nach Änderungen an anderer Stelle erkannt.

## Sichere Ausnahmen

In der Richtliniendatei hält `"never_suppress": ["secrets_in_clear"]` eine Regel sichtbar, egal was Kommentare, Ausnahmen oder Filter sagen; `"exempt_topics"` listet Topics. Eine Ausnahme zuerst prüfen: `--preview-ignore ':release*:*'`.

## Regelgruppen

Die Gruppen sind `supply_chain`, `permissions`, `secrets`, `injection`, `triggers`, `reliability` und `maintenance`. Beispiel: `--group secrets --breakdown`.

Weitere Optionen von `lint_workflows.py`: `--check-with` (prüft with: gegen die action.yml der Actions; liest fremde über gh (höchstens 20 Aufrufe)); `--never-suppress RULE` (eine Regel, die kein Filter und keine Baseline ausblenden kann); `--exempt-topic TOPIC` (mit --remote: Repositorys mit diesem Topic überspringen); `--skip-group GROUP` (diese Regelgruppe weglassen).

## Erste Schritte

`--list-rules` zeigt alle Regeln; `--select injection --select pr_target` führt nur diese aus; `--repos-file repos.txt` liest mehrere Repositorys; `--init lint_policy.json` schreibt eine erste Richtlinie.

## Ausgabeformate

`--format github` in einem Workflow kommentiert die Zeilen. `--template '{file}:{line} {rule}'` baut eine eigene Zeile. `--policy-schema > lint_policy.schema.json` hilft dem Editor.

## Übersicht und Pull Requests

`--summary` erklärt den Lauf. In einer PR-Prüfung: `--changed-from origin/main`. Kann git nicht vergleichen, ist der Exit-Code 2, nie ein sauberes Ergebnis.

## Herkunft der Dateien

`--root-aware` erlaubt den Start aus einem Unterordner. `--branches main --branches release` liest auch diese Zweige (lokales git, kein Netz); ein Befund nennt seine `branches`. Ein Anker `&name` wird in seiner Zeile bewertet, seine `*name`-Verwendungen stehen in `alias_lines`.

## Wer einen Workflow starten kann, und Berichtsunterschiede

Klassen: `outsider`, `privileged`, `scheduled`, `manual`, `code`. `--trigger-class privileged` zeigt nur dadurch gestartete Workflows. `--report heute.json`, dann `--explain-diff gestern.json heute.json` sagt, was sich warum geändert hat.

## Eigene Regeln

`lint.policy.enabled` und `lint.rules.custom.enabled` einschalten, dann in `config/lint_policy.json`: `"custom": [{"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "Runner-Image festlegen."}]`. Das Muster ist ein einfacher Ausdruck auf einer Zeile; ein riskantes wird mit Grund abgelehnt. Regeln deutet nie eine KI.

## Urteil und Beratungsmodus

`--decision` gibt `clear` (nichts erreicht Warnung), `review` (Warnungen), `block` (schwerer Befund) oder `unknown` (etwas nicht gelesen, daher keine Aussage) aus. `--advisory` gibt es aus und endet immer mit 0: nützlich bei der Einführung.

## Fuzzing des Workflow-Lesers

`py -3 tools/fuzz_lint.py --seed 1234 --rounds 300` spielt immer dieselben seltsamen Eingaben ab und stoppt mit Seed und Runde des ersten Fehlers. Ein abdeckungsgesteuerter Fuzzer nutzt `fuzz_one(data)`; seine Dateien liegen in `.clusterfuzzlite/`.

Eine Zeile mit tausenden Leerzeichen wird in linearer Zeit gelesen: das Fuzzing zeigte, dass die Suche nach `uses:` dafür Sekunden brauchte.
