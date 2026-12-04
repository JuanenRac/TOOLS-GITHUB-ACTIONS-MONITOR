<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->


[🇺🇸 English](DEPLOYMENT.md) | [🇪🇸 Español](DEPLOYMENT_spa.md) | [🇫🇷 Français](DEPLOYMENT_fra.md) | [🇮🇹 Italiano](DEPLOYMENT_ita.md) | **🇩🇪 Deutsch** | [🇨🇳 简体中文](DEPLOYMENT_zho.md) | [🇯🇵 日本語](DEPLOYMENT_jpn.md) | [🇵🇹 Português](DEPLOYMENT_por.md)

# Als Dienst betreiben

Der Monitor ist ein Programm, das standardmäßig nur auf `127.0.0.1` lauscht und keine Anmeldung hat. Diese Hinweise gelten für den Betrieb als Dienst: das offizielle Image, Docker Compose mit Reverse-Proxy, eine klassische Installation mit systemd und was geschieht, wenn GitHub den Zugang widerruft.

## Wo er lauscht

Der Monitor lauscht auf eine von drei Arten, und die Seite, `GET /api/accounts`, `bin/monitor_cli.py status` und `bin/monitor_cli.py accounts` sagen welche: **dieser Rechner** (nur `127.0.0.1`: der Standard, ohne Anmeldung), **das Netzwerk** (der Netzwerkmodus, `listen.network`: lauscht auch auf `listen.host`, und jede Anfrage trägt das Zugriffstoken) oder **hinter einem Proxy** (der Netzwerkmodus mit einem davor angemeldeten Reverse-Proxy: `listen.proxy_public_host`, `listen.secure_cookie` oder `listen.trusted_proxy`). Image und Dienst-Unit sind für die zweite und dritte Art gemacht; ein von Hand gestarteter Monitor bleibt bei der ersten.

Im Netzwerkmodus folgt der Supervisor mehrerer Konten denselben Regeln wie der Monitor eines Kontos: das Zugriffstoken bei jeder Anfrage (Cookie, Header oder `POST /api/access`), Sperre nach falschen Token, die `Host`-Prüfung, optional TLS mit Ihrem Zertifikat, der zweite Port der Person am Rechner (`listen.local_port`), und die Schlüssel, die über die Erreichbarkeit entscheiden, der GitHub-Zugang und die Aktionen auf GitHub nur vom Rechner des Monitors aus (eine Anfrage aus dem Netzwerk erreicht das Konto als entfernt markiert).

## Die Ports der beiden Editionen

Die komplette Edition lauscht auf Port 8765 und die Lite-Edition auf 8766, sofern die Konfigurationsdatei keinen anderen nennt: `ports.complete` und `ports.lite` (eine ganze Zahl von 1024 bis 65535, Neustart nötig; sie stehen auch auf der Seite Einstellungen, Block Ports). Beide Zahlen werden an einer Stelle gelesen, daher stimmen Start, die Prüfung „Auf diesem Port läuft schon ein Monitor“, `--doctor`, die Gesundheitsprüfung (`python -m github_actions_monitor.cli.healthcheck`), die Kommandozeile (`--lite` spricht den Lite-Port an), die Terminalansichten und die Starter überein. Die Reihenfolge: `--port N` auf der Kommandozeile, dann `MONITOR_PORT` (Dienst und Container setzen ihn; nur die komplette Edition), dann die Datei der Edition, dann die Datei der anderen Edition (ein Menü kann beide setzen), dann der Standard. Die Lite-Edition nimmt nie den Port der kompletten: nennen beide dieselbe Zahl, behält Lite 8766, und die Einstellungsseite weigert sich, dieselbe Zahl für beide zu speichern. Ist der Port belegt, nimmt der Monitor den nächsten freien, bis zu zehn darüber.

## Ohne Browser, und die Gesundheitsprüfung

`python -m github_actions_monitor.service` ist der Einstieg eines Dienstes: Er bereitet Ordner und erstes Konto aus der Umgebung vor (siehe Tabelle unten) und startet den Monitor ohne Browser. `python bin/actions_monitor.py --no-browser --port 8765` gilt weiter für einen Monitor, den Sie selbst verwalten.

`GET /api/health` antwortet `{"ok": true, "version": ..., "loaded": ..., "offline": ...}` samt dem Zustand des Aktualisierungszyklus und des GitHub-Zugangs des Kontos; es ruft GitHub nicht auf. `GET /api/health?deep=1` ist die tiefe Prüfung: Sie antwortet 503, wenn der Aktualisierungszyklus eines Kontos länger als `watchdog_minutes` läuft (30 Minuten bei 0) oder sein Thread fehlt; im Supervisor mehrerer Konten auch, wenn die Überwachungsschleife selbst stillsteht, der Zyklus IRGENDEINES Kontos hängt oder nach dem Start kein Konto antwortet. Ein Konto, dessen GitHub-Zugang unbrauchbar ist (blind), wird in der Antwort genannt, ist aber kein Fehler: Ein Neustart behebt keinen verlorenen Zugang, ein neuer schon.

`python -m github_actions_monitor.cli.healthcheck` macht diesen Aufruf für einen Container oder einen Dienstmanager (Exit-Code 0 gesund, 1 nicht gesund, 2 keine Antwort, 3 abgelehnt). Es liest das Zugriffstoken aus `MONITOR_ACCESS_TOKEN`, aus der Datei, die `MONITOR_ACCESS_TOKEN_FILE` nennt, oder aus der Datei, die der Dienst in `MONITOR_STATE_DIR` führt. `bin/monitor_cli.py health --deep` tut dasselbe von jedem Rechner aus.

## Das offizielle Image

`ghcr.io/juanenrac/tools-github-actions-monitor` für `linux/amd64` und `linux/arm64`, mit den Tags `2.1.0`, `2.1` und `latest`, vom Release-Workflow mit einer Attestierung seiner Herkunft gebaut. Es entsteht in drei Stufen (`deploy/Dockerfile`) und enthält nur Python, die GitHub-CLI, die CA-Zertifikate und den Code, schreibgeschützt und im Besitz von root. Es läuft als Benutzer 10001 (nie als root) und schreibt nur in zwei Volumes: `/config` (`actions_monitor.json`, beim ersten Start angelegt und nie überschrieben) und `/data` (`accounts/`, `state/` mit dem Zugriffstoken, `secrets/`, der Zugang von `gh`). Es lauscht im Netzwerkmodus auf Port 8765 des Containers, jede Anfrage braucht also das Zugriffstoken, und es veröffentlicht von sich aus keinen Port.

```sh
docker run -d --name github-actions-monitor --restart unless-stopped \
  --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true \
  -e MONITOR_GITHUB_OWNER=my-org -e GH_TOKEN_FILE=/run/secrets/gh_token \
  -v "$PWD/gh_token.txt:/run/secrets/gh_token:ro" \
  -v monitor-config:/config -v monitor-data:/data \
  -p 127.0.0.1:8765:8765 \
  ghcr.io/juanenrac/tools-github-actions-monitor:latest

docker exec github-actions-monitor cat /data/state/access_token      # the access token, made on the first start
```

Beim ersten Start legt es die Konfiguration an, das erste Konto (aus `MONITOR_GITHUB_OWNER`; mehrere mit `MONITOR_ACCOUNTS=privat:ich,arbeit:meine-org`) und, wenn `MONITOR_ACCESS_TOKEN` fehlt, ein Zugriffstoken, das es in `/data/state/access_token` (Modus 600) verwahrt und nie ausgibt. Öffnen Sie die Sitzung, ohne den Token in die Adresse zu schreiben: Senden Sie `POST /api/access` mit `{"token": "..."}` (das Cookie kommt in der Antwort zurück) oder den Header `X-Monitor-Access`. Um sie einmal über die Adressleiste eines Browsers zu öffnen, starten Sie den Container mit `MONITOR_QUERY_ACCESS=1`, öffnen Sie `http://127.0.0.1:8765/?access=TOKEN` und schalten Sie die Variable wieder aus. Bei einem Bind-Mount statt eines benannten Volumes übergeben Sie den Ordner dem Benutzer 10001 (`chown -R 10001:10001`). Die Lite-Edition ist nicht im Image.

## Docker Compose, mit optionalem Proxy und TLS

`deploy/compose.yaml` startet den Monitor mit schreibgeschütztem Code, ohne Capabilities, dem Zugang als Docker-Secret und den zwei Volumes. Das Profil `proxy` stellt Caddy (`deploy/Caddyfile`) davor: Es holt und erneuert das Zertifikat eines öffentlichen Namens selbst (`tls internal` für einen Namen im eigenen Netz, `http://name` für keines). Kopieren Sie `deploy/.env.example` nach `deploy/.env`, füllen Sie es aus und starten Sie:

```sh
cp deploy/.env.example deploy/.env                                   # fill in MONITOR_GITHUB_OWNER
printf '%s' "ghp_..." > deploy/gh_token.txt && sudo chown 10001:10001 deploy/gh_token.txt && chmod 600 deploy/gh_token.txt
docker compose -f deploy/compose.yaml up -d                          # on 127.0.0.1:8765
docker compose -f deploy/compose.yaml --profile proxy up -d          # behind Caddy (deploy/Caddyfile)
```

Hinter dem Proxy muss der Monitor seinen öffentlichen Namen kennen und wissen, dass die Sitzung HTTPS ist: `MONITOR_PROXY_PUBLIC_HOST` und `MONITOR_SECURE_COOKIE=1`. Nichts, was am Hauptport ankommt, gilt dann als der Rechner des Monitors: Nehmen Sie den zweiten Port (`MONITOR_LOCAL_PORT`, im Image 8766, nur Loopback) mit `docker compose exec monitor python bin/monitor_cli.py ...` (das Image setzt `MONITOR_URL` darauf).

## Eine klassische Installation mit systemd

`deploy/github-actions-monitor.service` und `deploy/github-actions-monitor.env` betreiben das entpackte Release als Benutzer `monitor` mit der Härtung von systemd (nichts beschreibbar außer dem eigenen Ordner, keine neuen Privilegien), starten es bei Fehlern neu, prüfen nach dem Start die tiefe Gesundheit und lesen die Credential-Dateien bei `systemctl reload` neu. Die Unit öffnet außerdem nur das Netzwerk und ihre eigenen lokalen Sockets, erlaubt die Systemaufrufe eines gewöhnlichen Dienstes, verbirgt die Prozesse anderer Benutzer, die Uhr, das Kernel-Log und die Echtzeit-Planung und legt Dateien nur für ihren Benutzer an (`UMask=0077`). Sie wurde für einen normalen Dienst geschrieben und nicht auf jeder Distribution ausgeführt: wird ein Aufruf Ihres Systems abgelehnt, nennt ihn das Journal, und eine Drop-in-Datei kann diese eine Zeile lockern. Legen Sie für einen Server das Compose-Image in `deploy/.env` fest: `MONITOR_IMAGE=ghcr.io/juanenrac/tools-github-actions-monitor:<Version>@sha256:<Digest>` (`latest` folgt jeder Release).

```sh
useradd --system --home-dir /var/lib/github-actions-monitor --create-home --shell /usr/sbin/nologin monitor
install -d -o monitor -g monitor -m 700 /etc/github-actions-monitor
install -m 600 -o monitor deploy/github-actions-monitor.env /etc/github-actions-monitor/env     # edit it
install -m 644 deploy/github-actions-monitor.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now github-actions-monitor
systemctl reload github-actions-monitor                              # SIGHUP: read the credential files again
```

Die env-Datei hält die Daten in `/var/lib/github-actions-monitor` und den Zugang in `/etc/github-actions-monitor/gh_token` (Modus 600). Er lauscht auf `127.0.0.1`, solange Sie dort nicht den Netzwerkmodus einschalten.

launchd (macOS): `ProgramArguments` = `/usr/bin/python3`, `-m`, `github_actions_monitor.service`, die Variablen in `EnvironmentVariables`, `KeepAlive` und `RunAtLoad` true. Windows: `schtasks /Create /SC ONLOGON /TN GhaMonitor /TR "py -3 C:/pfad/zu/bin/actions_monitor.py --no-browser"`.

## Umgebungsvariablen

Gelesen werden nur die Namen dieser Tabelle. Im Dienst wird ein nicht lesbarer Wert mit einem Hinweis ignoriert und ändert nichts. Die Variablen, die einen Teil der Konfiguration benennen (`MONITOR_LISTEN_*`, `MONITOR_ALLOWED_HOSTS`, `MONITOR_PROXY_PUBLIC_HOST`, `MONITOR_SECURE_COOKIE`, `MONITOR_TRUSTED_PROXY`, `MONITOR_LOCAL_PORT`, `MONITOR_TLS_*`, `MONITOR_QUERY_ACCESS`, `MONITOR_TEAM_MODE`), werden bei jedem Start des Dienstes in `listen` und `auth` geschrieben, die Umgebung bleibt dafür also maßgeblich; alles andere in der Datei gehört Ihnen. Eine Proxy-Variable, die gesetzt, aber leer ist (`MONITOR_TRUSTED_PROXY`, `MONITOR_TRUSTED_PROXIES`, `MONITOR_SECURE_COOKIE`, `MONITOR_PROXY_PUBLIC_HOST`, `MONITOR_ALLOWED_HOSTS`), schaltet beim Start ihren Schlüssel ab, so dass eine leer gelassene Zeile der `.env`-Datei nie eine alte Proxy-Angabe am Leben hält; eine gar nicht gesetzte ändert nichts.

| Variable | Was sie bewirkt |
|---|---|
| `MONITOR_GITHUB_OWNER` | Der zu überwachende Benutzer oder die Organisation; daraus wird beim ersten Start das erste Konto angelegt. |
| `MONITOR_ACCOUNT` | Die ID des ersten Kontos (Standard `default`). |
| `MONITOR_ACCOUNTS` | Mehrere Konten auf einmal: `privat:ich,arbeit:meine-org` (ID:Eigentümer). Nur, solange es noch kein Konto gibt. |
| `MONITOR_LANG` | Die Sprache der Texte (`en es de fr it ja zh pt`). |
| `MONITOR_PORT` | Der Port im Container oder des Dienstes (Standard 8765). |
| `MONITOR_CONFIG` | Die Konfigurationsdatei (im Image: `/config/actions_monitor.json`); wird beim ersten Start angelegt und nie überschrieben. |
| `MONITOR_ACCOUNTS_DIR` | Der Ordner der Konten, je Konto ein Ordner (im Image: `/data/accounts`). |
| `MONITOR_STATE_DIR` | Dateien, die sonst neben dem Code lägen: das Zugriffstoken des Dienstes, das Audit der Anmeldungen (im Image: `/data/state`). |
| `MONITOR_CONFIG_DIR` | Der Ordner `config/`: die Konfigurationsdateien (`targets.json`, `quotas.json` ...) und `config_backups/` (im Image: `/config`). |
| `MONITOR_DATA_DIR` | Der Ordner `data/`: Zustand, Caches und Konten; `logs/` und `ai/` liegen darin, sofern `MONITOR_LOGS_DIR` / `MONITOR_AI_DIR` nichts anderes sagen (im Image: `/data`). Siehe LAYOUT. |
| `MONITOR_SECRET_DIR` | Wo das vom Monitor selbst verwahrte Token liegt, falls Sie das einschalten (im Image: `/data/secrets`). |
| `GH_CONFIG_DIR` | Der Konfigurationsordner von `gh` (im Image: `/data/gh`). |
| `GH_TOKEN_FILE` | Eine Datei mit dem GitHub-Token in der ersten Zeile (ein Docker-Secret, eine systemd-Credential). Wird beim Start und bei SIGHUP gelesen. |
| `GH_TOKEN` | Ein GitHub-Token in der Umgebung; `gh` liest es. Besser ist eine Datei: Die Umgebung sieht jeder Prozess des Containers. |
| `GH_HOST` | Ein Hostname eines GitHub Enterprise Servers: Alle Aufrufe und alle Links der Seite verwenden ihn. |
| `MONITOR_ACCESS_TOKEN` | Das Zugriffstoken des Netzwerkmodus (mindestens 16 Zeichen). Ohne es erzeugt der Dienst eines und legt es in `MONITOR_STATE_DIR` ab. |
| `MONITOR_ACCESS_TOKEN_FILE` | Eine Datei mit dem Zugriffstoken in der ersten Zeile, statt der Variable. |
| `MONITOR_LISTEN_NETWORK` | `1` = der Netzwerkmodus (`listen.network`): lauscht auf `MONITOR_LISTEN_HOST`, und jede Anfrage braucht das Zugriffstoken. Das Image setzt es. |
| `MONITOR_LISTEN_HOST` | Die Adresse, auf der er im Netzwerkmodus lauscht (im Image `0.0.0.0`; anderswo besser eine private Adresse des Rechners). |
| `MONITOR_ALLOWED_HOSTS` | Hostnamen, die der Monitor außer seiner eigenen Adresse annimmt, durch Kommas getrennt (`listen.allowed_hosts`). |
| `MONITOR_PROXY_PUBLIC_HOST` | Der öffentliche Name des Reverse-Proxys (`listen.proxy_public_host`); er meldet den Proxy an. |
| `MONITOR_SECURE_COOKIE` | `1` = die Sitzung ist HTTPS (ein Proxy beendet sie): Das Cookie bekommt Secure (`listen.secure_cookie`). |
| `MONITOR_TRUSTED_PROXY` | `1` = der Proxy läuft auf DEMSELBEN Rechner, und sein `X-Forwarded-For` wird geglaubt (`listen.trusted_proxy`). |
| `MONITOR_TRUSTED_PROXIES` | Adressen oder Netze des Proxys, wenn er nicht auf diesem Rechner läuft, durch Kommas getrennt (`listen.trusted_proxies`); nur zusammen mit `MONITOR_TRUSTED_PROXY`. Die Compose-Datei gibt Caddy die feste Adresse `MONITOR_PROXY_IP` (standardmäßig 172.29.77.250, innerhalb von `MONITOR_SUBNET`): Nennen Sie nur diese eine Adresse. |
| `MONITOR_LOCAL_PORT` | Ein zweiter Port, nur Loopback, für die Person am Rechner, wenn ein Proxy angemeldet ist (`listen.local_port`; im Image 8766). |
| `MONITOR_TLS_CERT_FILE` | Ein Zertifikat (PEM), um HTTPS direkt auszuliefern (`listen.tls_cert_file`); mit Schlüssel. Ist es unbrauchbar, startet der Monitor nicht mit reinem HTTP. |
| `MONITOR_TLS_KEY_FILE` | Der private Schlüssel dieses Zertifikats (`listen.tls_key_file`). |
| `MONITOR_QUERY_ACCESS` | `1` = die Adresse mit `?access=` darf eine Sitzung öffnen (`listen.query_access`, standardmäßig aus); sicher ist `POST /api/access`. |
| `MONITOR_TEAM_MODE` | `1` = der Teammodus (`auth.enabled`): Benutzer, Rollen und Sitzungen. |
| `MONITOR_ADMIN_USER` | Zusammen mit `MONITOR_ADMIN_PASSWORD_FILE`: der erste Administrator, den der Dienst anlegt, wenn der Teammodus an ist und es noch keinen Benutzer gibt. |
| `MONITOR_ADMIN_PASSWORD_FILE` | Die Datei (zum Beispiel ein Docker-Secret) mit dem Passwort von `MONITOR_ADMIN_USER` in der ersten Zeile. |
| `MONITOR_WEBHOOK_SECRET_FILE` | Die Datei (zum Beispiel ein Docker-Secret) mit dem gemeinsamen Geheimnis des eingehenden Webhooks in der ersten Zeile, statt `MONITOR_WEBHOOK_SECRET`. Mit Docker Compose fügen Sie `deploy/compose.webhook.yaml` hinzu und legen das Geheimnis in `deploy/webhook_secret.txt` ab. |
| `MONITOR_SERVICE` | `1` = läuft als Dienst: gibt bei einem unbrauchbaren Zugang nicht auf, und der Doctor prüft die Aufbewahrung. Image und Dienst setzen es. |
| `MONITOR_URL` | Für `bin/monitor_cli.py` und die Gesundheitsprüfung: die Adresse des Monitors (im Image: der zweite Port). |
| `MONITOR_CA_FILE` | Für `bin/monitor_cli.py`: eine PEM-Datei mit der Stelle, die das HTTPS-Zertifikat des Monitors signiert hat. |
| `MONITOR_USER` | Für `bin/monitor_cli.py` im Teammodus: der Benutzer, als der man sich anmeldet. |
| `MONITOR_PASSWORD_FILE` | Für `bin/monitor_cli.py`: eine Datei mit dem Passwort von `MONITOR_USER` in der ersten Zeile. |
| `MONITOR_RELEASE_TEST_TIMEOUT` | `tools/make_release.py`: Sekunden, die die gewöhnliche Suite brauchen darf, bevor die Schranke scheitert (Standard 3600; 60 bis 86400). |
| `MONITOR_RELEASE_CLEAN_TIMEOUT` | `tools/make_release.py`: Sekunden, die die Suite des entpackten Zips brauchen darf (Standard 3600; 60 bis 86400). |
| `MONITOR_RELEASE_LOG_DIR` | `tools/make_release.py`: Ordner, in dem die GESAMTE Ausgabe einer fehlgeschlagenen Suite gespeichert wird (Standard: der temporäre Ordner); die Meldung des Gates nennt die fehlgeschlagenen Tests und diese Datei. Derselbe Ordner enthält `make_release_suite_skips.json` und `make_release_clean_skips.json`: die ÜBERSPRUNGENEN Tests, gezählt nach Ursache (Browser, außerhalb des Zips, optionales Werkzeug, Plattform, dieser Rechner, andere) und nach Grund; die Ergebniszeile jeder Suite wiederholt die Zahl, sodass 24 Übersprungene im Baum und mehr aus dem Zip sich selbst erklären. |
| `--accept-green-suite JSON --commit SHA [--skip-clean-suite]` | `tools/make_release.py`: statt die gewöhnliche Suite erneut auszuführen, wird die Aufzeichnung eines vollständigen grünen Laufs genau dieses Commits akzeptiert (beendet, ohne Fehlschlag und Fehler, alle Tests ausgeführt); `--skip-clean-suite` wiederholt auch die Suite des entpackten Zips nicht (die Schnellprüfungen laufen weiter) und sagt das. |
| `--progress` | `tools/make_release.py`: zeigt den Fortschritt der Suiten, eine Zeile alle 250 Tests, auch in der Suite der sauberen Installation. |

Ist `listen.script_policy` eingeschaltet (standardmäßig aus), wird die Hauptseite mit einer Content-Security-Policy ausgeliefert, die nur eigene Skripte laufen lässt; einschalten, Seite neu laden, prüfen und bei Problemen wieder ausschalten.

## Ein externer Herzschlag (standardmäßig aus)

Der Monitor läuft auf einem Rechner, der ausgeschaltet, in den Ruhezustand versetzt oder neu gestartet werden kann, und dann erfährt niemand, dass niemand zuschaut. Mit eingeschaltetem `heartbeat.enabled` pingt der Monitor alle `heartbeat.interval_seconds` (standardmäßig 300) eine Adresse an, und ein Dienst wie healthchecks.io, Cronitor oder Uptime Kuma meldet, wenn die Pings ausbleiben.

- Die Adresse ist ein Geheimnis: Legen Sie sie in der Umgebungsvariable ab, die `heartbeat.url_env` nennt (standardmäßig `MONITOR_HEARTBEAT_URL`). Sie wird nie in die Konfiguration geschrieben, angezeigt oder protokolliert, und die Einstellungen sagen nur, ob eine definiert ist. Sie muss `https` sein (`http` nur mit `notify.allow_private_targets`, für einen Dienst im eigenen Netz), darf weder Benutzer noch Passwort enthalten und wird mit demselben Schutz geöffnet wie die Benachrichtigungen.
- Der Ping enthält höchstens `msg=<Version> <ok|degraded>` (`heartbeat.send_state`): nie ein Repository, eine Warnung oder einen Namen.
- Ist der Monitor nicht arbeitsfähig (seine Aktualisierungsschleife hängt oder fehlt), wird der Ping nicht gesendet, und die Stille ist der Alarm. Einem Dienst mit Fehleradresse (healthchecks.io: `/fail`) kann man `heartbeat.fail_suffix` geben, dann wird er sofort benachrichtigt.
- In der kompletten Edition zeigt `GET /api/health` `heartbeat` (gesendet, fehlgeschlagen, übersprungen und das letzte Ergebnis).

## Wenn GitHub den Zugang widerruft oder er abläuft

Jedes Konto ist ein eigener Prozess, ein ausfallender Zugang betrifft also nur dieses Konto. Nach zwei Ablehnungen in Folge, die sagen, dass der Zugang selbst unbrauchbar ist (ein 401, `Bad credentials`, ein abgelaufenes oder widerrufenes Token, ein gesperrtes Konto, gar kein Zugang), ist das Konto **blind**: Die Seite, die tiefe Gesundheitsprüfung, `GET /api/accounts` (`state: blind`) und `bin/monitor_cli.py` sagen es, ein **kritischer Systemalarm** (`system.credential_blind`, Wächter `system`) erscheint im Tab Alarme, und die Benachrichtigungsarten `credential_blind` (standardmäßig an) und `credential_back` informieren die Kanäle einmal. Die Ablehnung einer einzelnen Berechtigung (ein 403 für ein Repository) macht ein Konto nicht blind. Die anderen Konten laufen weiter, und die tiefe Gesundheitsprüfung bleibt grün. Das Konto versucht es weiter, und der erste gute Zyklus schließt den Alarm.

Ein Dienst, der mit einem schon unbrauchbaren Zugang startet, bleibt oben und blind, statt aufzugeben, damit es etwas zu ersetzen gibt. Das Token eines Kontos stammt aus dem, was zuerst zutrifft: die Datei `credential` in seinem Ordner (von einem Austausch geschrieben), die Datei, die `GH_TOKEN_FILE` nennt, dann das, was `gh` verwendet (`GH_TOKEN` oder sein eigener Login). Ein Austausch braucht keinen Neustart von Supervisor oder Konto, auf drei Wegen:

```sh
# 1. the command line (a token is read from a file or the standard input, never from a flag)
docker compose exec -T monitor python bin/monitor_cli.py credential replace --account default --new-token-file - < new_token.txt
python bin/monitor_cli.py credential replace --url https://monitor.example.org --user ann --password-file pw.txt --account default --new-token-file new_token.txt

# 2. the administrator endpoint (an administrator session in the team mode, or the computer of the monitor)
#    POST /api/accounts/<id>/credential   {"action": "replace", "token": "..."}   or   {"action": "reload"}
#    (a monitor without a supervisor: POST /api/credential, from its own computer)

# 3. replace the file and send SIGHUP: every account reads its credential files again
docker kill --signal HUP github-actions-monitor
systemctl reload github-actions-monitor
```

Das neue Token wird bei GitHub geprüft (der Aufruf `rate_limit`, kostenlos), BEVOR es behalten wird: Ein Token, das GitHub ablehnt, ändert nichts und antwortet 422 (`rejected`). Ein gutes wird nur in den Ordner dieses Kontos geschrieben (Modus 600), sofort verwendet, und das Konto liest ohne Wartezeit neu. Im Teammodus ist der Endpunkt für eine `admin`-Sitzung (mit dem CSRF-Token einer Cookie-Sitzung), und das Audit hält fest, wer es getan hat, nie das Token; ohne Teammodus darf bei eingeschaltetem Netzwerkmodus nur der Rechner des Monitors. Das Token steht nie in einer Antwort, einem Log, einem Alarm oder der Seite.

## Der erste Administrator in einem Container

Mit `MONITOR_TEAM_MODE=1` lauscht das Image im Netzwerk, und der Monitor öffnet das Netzwerk nicht, bevor der erste Administrator existiert (der nur vom Rechner des Monitors aus angelegt werden kann). In einem Container geht das nicht über `/login`, und der Netzwerkmodus lässt sich nicht ausschalten (das Image setzt ihn bei jedem Start), daher würde der Dienst beim ersten Start mit Exit-Code 1 enden. Legen Sie den ersten Administrator einmal auf denselben Volumes an, bevor Sie den Dienst starten (das Passwort wird in der Konsole abgefragt und steht nie in der Befehlszeile):

```sh
docker compose run --rm --entrypoint python monitor -m github_actions_monitor.security.auth_cli create-admin NAME
docker compose up -d
```

Oder lassen Sie den Dienst ihn anlegen: Setzen Sie `MONITOR_ADMIN_USER` und `MONITOR_ADMIN_PASSWORD_FILE` (eine Datei, zum Beispiel ein Docker-Secret, mit dem Passwort in der ersten Zeile); der erste Start legt diesen Administrator an, wenn der Teammodus an ist und es noch keinen Benutzer gibt, und gibt das Passwort nie aus.

## Erster Start, Sicherung und Aktualisierung

Erster Start als Dienst: Eigentümer und Zugang (`GH_TOKEN_FILE`) setzen, starten, das Zugriffstoken einmal lesen (`/data/state/access_token`), die Seite öffnen und `bin/monitor_cli.py health --deep` ausführen. `python bin/actions_monitor.py --doctor` mit `MONITOR_SERVICE=1` warnt außerdem vor einem fehlenden Aufbewahrungsblock und vor Konten, die dasselbe Token teilen.

Sicherung: Alles, was bleiben soll, liegt in den zwei Volumes. Machen Sie vor einer Aktualisierung eine konsistente Kopie des Speichers und eine Kopie der Volumes:

```sh
docker compose exec monitor python /app/tools/backup_storage.py backup /data/state/backup.zip --backend file
docker cp github-actions-monitor:/data/state/backup.zip .
docker run --rm -v monitor-data:/data -v "$PWD":/backup alpine tar czf /backup/monitor-data.tgz -C /data .
```

Aktualisierung: Die Daten überleben, weil sie in den Volumes liegen. Legen Sie in der Produktion eine Version fest (`:2.1.0`), laden Sie, erstellen Sie neu und prüfen Sie die Attestierung des Images. Ein neuerer Speicher wird von einem älteren Monitor nie geöffnet (siehe `STORAGE.md`); behalten Sie die Sicherung, bis die neue Version gelaufen ist.

```sh
docker compose pull && docker compose up -d
gh attestation verify oci://ghcr.io/juanenrac/tools-github-actions-monitor:2.1.0 --owner JuanenRac
```

Ab 2.2.0 ist das Image zusätzlich ohne Schlüssel mit Cosign signiert (Identität des Release-Workflows):

```sh
cosign verify ghcr.io/juanenrac/tools-github-actions-monitor:2.2.0 \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  --certificate-identity-regexp '^https://github\.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/\.github/workflows/release-image\.yml@refs/tags/v'
```

**Was wo getestet wird**: der Container (Nicht-root-Benutzer, schreibgeschütztes Dateisystem, Volumes, Geheimnisse, Webhook hinter Proxy) im Workflow Docker audit; die Dienst-Unit unter echtem systemd und eine Datenbank über 1 GB im Workflow Cross-cutting, der auch eine Sicherung wiederherstellt und einen Zyklus eines Kontos mit einem GitHub-Double ausführt. Netzwerkdateisysteme (NFS) und andere Hardware-Architekturen sind ungetestet.

## Hinter einem Reverse-Proxy

Standardmäßig lauscht der Monitor nur auf `127.0.0.1`. Wenn Sie ihn von einem anderen Rechner aus erreichen müssen, setzen Sie einen Reverse-Proxy mit TLS davor, schalten Sie den Netzwerkmodus ein (`listen.network`: dann muss jede Anfrage das Zugriffstoken tragen) und DEKLARIERE den Proxy (`listen.proxy_public_host` mit seinem öffentlichen Namen, `listen.secure_cookie` oder `listen.trusted_proxy`). Der Monitor weist jede Anfrage ab, deren `Host` nicht seine eigene Adresse oder dieser öffentliche Name ist; der Proxy muss ihn also senden und die echte Adresse des Clients anfügen:

```nginx
location / {
    proxy_pass           http://127.0.0.1:8765;
    proxy_set_header     Host $host;                                  # the public name: set it in listen.proxy_public_host
    proxy_set_header     X-Forwarded-For $proxy_add_x_forwarded_for;  # APPENDS the real address of the client; never copy the one the client sent
    proxy_set_header     X-Forwarded-Proto $scheme;
}
```

Sobald ein Proxy deklariert ist, gilt nichts, was am Hauptport ankommt, als „dieser Computer“, was auch immer die Header sagen (ein Proxy, der einen Header vergisst, ließe sonst jeden Client des Internets lokal aussehen). Die Schlüssel, die die Erreichbarkeit bestimmen, die Aktionen auf GitHub und die Tests der Kanäle lassen sich von dort daher nicht verwenden. Um sie zu nutzen, öffnen Sie mit `listen.local_port` (eine Zahl von 1024 bis 65535) einen zweiten Port, der nur auf `127.0.0.1` lauscht, und benutze ihn am Rechner des Monitors: Er verlangt dasselbe Zugriffstoken.

`listen.trusted_proxy` setzt voraus, dass der Proxy auf DEMSELBEN Rechner wie der Monitor läuft (der Monitor glaubt `X-Forwarded-For` bei jeder Verbindung über Loopback): Verwenden Sie es nicht mit einem Proxy auf einem anderen Rechner. Die falschen Tokens der Anfragen ohne brauchbaren `X-Forwarded-For` werden außerdem zusammen gezählt (das Dreifache des Limits einer Adresse); diese gemeinsame Sperre hält nie eine Anfrage mit dem richtigen Token auf. Läuft der Proxy in einem anderen Container oder auf einem anderen Rechner, tragen Sie seine Adresse oder sein Netz in `listen.trusted_proxies` ein (`MONITOR_TRUSTED_PROXIES`; in der Docker-Compose-Datei die feste Adresse von Caddy `MONITOR_PROXY_IP`, nicht das ganze Netz `MONITOR_SUBNET`: Sonst würde auch einem Container geglaubt, der Caddy umgeht): Bei einer Verbindung von diesen Adressen oder von diesem Rechner wird sein `X-Forwarded-For` zum Zählen der Versuche geglaubt; eine Anfrage gilt dadurch nie als dieser Rechner.

## Die Kommandozeile gegen einen anderen Rechner

`bin/monitor_cli.py` arbeitet gegen einen Monitor auf einer anderen Maschine: `--url https://monitor.example.org` (oder `MONITOR_URL`), das Zugriffstoken aus `MONITOR_ACCESS_TOKEN` oder `--token-file`, `--ca-file` (oder `MONITOR_CA_FILE`), um der Stelle zu vertrauen, die ein eigenes HTTPS-Zertifikat signiert hat, und im Teammodus `--user NAME` mit `--password-file DATEI` (oder `MONITOR_USER`, `MONITOR_PASSWORD_FILE`), das sich mit einer Bearer-Sitzung anmeldet (`auth.allow_bearer`). `status`, `accounts`, `alerts`, `health` (`--deep`) und `credential` funktionieren gleich, und die Exit-Codes sind dieselben (3 = abgelehnt, auch für ein blindes Konto bei `status` und `accounts`). Reines HTTP zu einem anderen Rechner gibt eine Warnung aus.

## Mindestberechtigungen des Logins (`gh` oder ein feingranulares Token)

- Run-Listen, Jobs und Issues: Actions (lesen), Issues (lesen), Metadata (lesen). Warnungen: Code-Scanning-, Dependabot- und Secret-Scanning-Warnungen (lesen). Pull Requests und Releases: Pull requests (lesen), Contents (lesen). Pakete: `read:packages`.
- Nur die optionalen KI-Aktionen schreiben: Einen Workflow neu zu starten braucht Actions (schreiben), ein Issue zu schließen Issues (schreiben). Lassen Sie sie aus und geben Sie dem Login nur Leserechte.

## Viele Repositorys

Bedingte Lesungen (`cache.etag`) lassen ein unverändertes Repository kein Kontingent kosten; `mode: lite`, `ecosystems`, `exclude` und `max_workers` begrenzen die Arbeit; der eingehende Webhook ersetzt das Abfragen der Repositorys, die Ereignisse senden. `discover_limit` ist die Höchstzahl aufgelisteter Repositorys je Konto (Standard 1000).

## Monatelanger Betrieb: Speicherung und Aufbewahrung

Legen Sie `accounts/` (oder die Datenbank) auf ein Volume, das den Container überlebt, und sichern Sie vor einem Update mit `python tools/backup_storage.py backup DATEI.zip --backend file` (oder `sqlite`). Werkseitig entfernt ein kurzer Durchlauf Ereignisse älter als 90 Tage und Analysen älter als 180 Tage; ändern Sie das mit `retention` in der Konfiguration, und `MONITOR_SERVICE=1` lässt `--doctor` den Monitor als Dienst behandeln (dann warnt es, wenn der `retention`-Block fehlt oder die Ereignisse groß werden). Bei SQLite ist eine Datenbank pro Konto der Standard; eine gemeinsame Datei ist möglich und in [STORAGE_deu.md](STORAGE_deu.md) beschrieben.

## Sicherungen, Volumes und Aktualisierungen

Für einen Dienst erstellen `deploy/github-actions-monitor-backup.service` und `deploy/github-actions-monitor-backup.timer` jeden Tag eine vollständige Sicherung (`monitor_cli.py backup create`); `deploy/compose.yaml` legt die Sicherungen in ein eigenes Volume (`monitor-backups`). Erstellen und prüfen Sie vor einer Aktualisierung eine Sicherung und führen Sie danach den Doctor aus. Die Schritte, die Wiederherstellung und die Exit-Codes des Doctors stehen in [OPS_deu.md](OPS_deu.md).

## Das Image in echten Containern prüfen

Das Repository enthält einen Workflow, `docker-audit.yml`, der auf GitHub das Image jeder Version (ein Tag oder ein Commit) baut und in echten Containern prüft: Start und Gesundheitsprüfung, den Vertrag der API, den Teammodus mit seinem ersten Administrator, Caddy als vertrauenswürdigen Proxy mit eigenem TLS, die Härtung (kein Root, schreibgeschütztes Dateisystem, keine Capabilities), die Volumes mit Sicherung, Wiederherstellung und dem Wechsel von der Vorgängerversion, die Geheimnisse, das Herunterfahren und den eingehenden Webhook hinter dem Proxy. Er führt nichts auf Ihrem Rechner aus, veröffentlicht nichts und verwendet kein Geheimnis. Starten Sie ihn von Hand und lesen Sie die Tabelle der Zusammenfassung des Laufs und das Artefakt `docker-audit-<Version>`:

```sh
gh workflow run docker-audit.yml -f ref=<tag>
```

Dieselben Skripte laufen auf einem Linux-Rechner mit Docker (`tools/docker_audit/run_all.sh`); `tools/docker_audit/LEEME.txt` erklärt, wie jedes Ergebnis zu lesen ist.

## Der Monitor auf dem Handy

Alles in diesem Abschnitt ist standardmäßig aus oder harmlos.

- **Installierbare App** (`pwa.enabled`): Die Seite bietet ein Manifest, zwei Symbole und einen kleinen Service Worker, damit ein Browser den Monitor als App installieren kann. Die Dateien sind `/manifest.webmanifest`, `/sw.js`, `/pwa/offline`, `/pwa/icon-192.png` und `/pwa/icon-512.png`; im Netzwerkmodus werden sie wie jede Seite hinter dem Zugriffstoken ausgeliefert. Der Worker speichert nur die Offline-Seite und die Symbole: nie die Seite, nie eine Antwort der API. Kehrt die App in den Vordergrund zurück oder das Netz wieder, fragt die Seite sofort frische Daten ab (`pwa.refresh_on_return`).
- **Kompakte Ansicht** (`ui.compact`): `auto` nutzt sie in einem schmalen Fenster, `on` immer, `off` nie; `?compact=1` oder `?compact=0` ändert sie für ein Fenster. Das Menü rückt als Tab-Reihe nach oben, Tabellen scrollen seitlich, ein Touchscreen erhält Ziele von mindestens 44 Pixeln und die Dialoge folgen der Höhe, die die Bildschirmtastatur übrig lässt. Auf einem Telefon, hoch oder quer, sind die Zahlen der Kopfzeile hinter einer Schaltfläche eingeklappt, die sie öffnet; dieser Browser merkt sich die Wahl. In einem niedrigen Fenster scrollt die Seite zum offenen Tab, statt ihn ohne Höhe zu lassen, und ab 701 Pixeln Breite stehen die Gruppen der Einstellungen als Liste links neben ihrem Bereich.
- **Zahlen in einem niedrigen Fenster eingeklappt, auf Deutsch, Japanisch und Chinesisch**: Die Beschriftungen sind länger, die Zahlen der Kopfzeile brauchen mehrere Zeilen; in einem Desktop-Fenster unter 900 px werden sie hinter derselben Schaltfläche wie auf dem Handy eingeklappt, und die Wahl bleibt im Browser gespeichert. Die anderen Sprachen lassen die Zahlen offen.
- **Kopplung per QR-Code** (`pairing.enabled`, nur im Netzwerkmodus): Öffnen Sie die Palette (Strg+K) und wählen Sie „Handy koppeln“, dann „Neuer QR-Code“. Der Code gilt einmal und `pairing.code_minutes` Minuten lang; ein neuer Code macht den vorigen ungültig. Das Handy scannt ihn, tippt auf die Schaltfläche der sich öffnenden Seite und erhält ein eigenes Token (ein Cookie), nie das Zugriffstoken. Dasselbe Fenster listet die gekoppelten Geräte und entzieht eines: Sein Token funktioniert sofort nicht mehr. Höchstens `pairing.max_devices` Geräte; nach `pairing.device_days` Tagen muss ein Gerät neu gekoppelt werden (0 = nie). Der Monitor speichert nur den Hash jedes Tokens in `devices.json` im Datenordner, ein falscher Code zählt wie ein falsches Zugriffstoken gegen die Adresse, und jede Kopplung und jeder Entzug hinterlässt eine Zeile im Aktionsprotokoll. Gekoppelte Geräte lesen standardmäßig nur: eine Anfrage, die mit dem Token eines Geräts etwas ändert, wird abgelehnt (403, mit Erklärung), außer `pairing.allow_actions` ist an, was nur an diesem Computer geändert werden kann. Vor dieser Änderung gekoppelte Telefone lesen weiter und brauchen diese Einstellung, um wieder zu handeln. Die Seite, die sich öffnet, hat außerdem einen Link, `ghamon://pair`, der die Android-App mit ausgefüllter Adresse und ausgefülltem Code öffnet; die App bittet dann, Koppeln zu drücken.

| Route | Was sie tut |
|---|---|
| `GET /api/devices` | die gekoppelten Geräte und ob die Kopplung an ist (nur dieser Rechner) |
| `POST /api/pair/start` | öffnet einen Einmalcode und antwortet mit Adresse und QR-Code (nur dieser Rechner, mit dem Einmal-Token der Seite) |
| `POST /api/pair/redeem` | das Handy löst den Code ein (`{"code": "..."}`) und erhält sein Cookie; die Android-App sendet zusätzlich `"client": "api"` und die Antwort enthält dann das Token des Geräts (`token`) |
| `POST /api/devices/revoke` | entzieht ein Gerät (`{"id": "..."}`; nur dieser Rechner) |

- **Palette und Tastenkürzel** (`ui.palette`): Strg+K öffnet ein Suchfeld für Tabs, Repositories und Aktionen; `?` listet die Kürzel, `/` springt zum Suchfeld des Tabs, `r` aktualisiert und `[` `]` wechseln den Tab.
