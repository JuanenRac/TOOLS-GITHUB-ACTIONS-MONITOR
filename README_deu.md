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
  <a href="README_spa.md">🇪🇸 Español</a> |
  <a href="README_fra.md">🇫🇷 Français</a> |
  <a href="README_ita.md">🇮🇹 Italiano</a> |
  <b>🇩🇪 Deutsch</b> |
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

> Überwacht die Workflows aller Ihrer Repositories und zeigt Ihnen auf einer lokalen Seite, was rot ist, was hängt und was auf Sie wartet.

**GitHub Actions Monitor** ist ein kleines Programm, das auf Ihrem eigenen Rechner läuft. Es fragt GitHub über Ihr eigenes `gh`-Login nach den letzten Läufen jedes Workflows Ihrer Repositories, entscheidet, was wirklich rot ist, meldet Wichtiges (Sicherheit, Hygiene, fertige Releases, Kontingent) und zeigt alles auf einer Webseite, die nur Ihr Rechner öffnen kann. Es braucht nur Python und `gh`, speichert standardmäßig kein Token und liest nur.

## Was es ist

- **Ein Wächter, der auf Ihrem Rechner läuft**: Er liest Ihre Repositories mit Ihrer eigenen `gh`-Anmeldung und sagt, was rot ist, hängt oder auf Sie wartet.
- **Eine lokale Seite** auf `127.0.0.1`, dazu Kommandozeile und Terminalansicht. Nötig sind nur Python und `gh`.
- **Zwei Editionen**: *Lite* beobachtet nur die Läufe. *Complete* hat alles Weitere auf dieser Seite.
- **Nur lesend, solange Sie nichts anderes entscheiden**: Die Sentinels lesen nur. Die Wege zu schreiben stehen unter [Was auf GitHub schreiben kann](#writes).
- **Ihre Daten**: Sie bleiben auf Ihrem Rechner. Alles, was sie woandershin sendet (Benachrichtigungen, KI, Exporte), schalten Sie selbst ein.

## Was es kann

So liest man es: Alles gibt es **nur in Complete**, außer wo *beide Editionen* steht. **Aus** heißt: Es tut nichts, bis Sie es einschalten.

### Beobachten

- **Rot oder nicht, eine Regel** (beide Editionen): der letzte beendete Lauf jedes Workflows auf dem Standard-Branch. Abgebrochene und übersprungene Läufe verdecken nie einen früheren Fehler.
- **Die Seite** (beide Editionen): laufend, wartend, Verlauf und Diagramme, vom Telefon bis 4K, in acht Sprachen, mit Info und Offline-Hilfe.
- **Wandbildschirme (aus) und Kiosk (aus)**: Übersicht, Flotte, Jetzt und Sentinels; bis zu drei Bildschirme der Seite ([SCREENS](monitor/docs/SCREENS_deu.md)).
- **Kontingente** (beide Editionen): abrechenbare Minuten, API-Kontingent, Parallelität und Jobs nahe der 6-Stunden-Grenze.
- **Kommandozeile** (einige Befehle auch in Lite): `bin/monitor_cli.py` (`status`, `alerts`, `doctor`, `score`) mit `--json` und stabilen Exit-Codes ([CLI](monitor/docs/CLI_deu.md)).

### Sentinels und Alarme

- **CI** (ein): die Prüfungen von Läufen und Workflows, Sicherheitsalarme, Hygiene, releasereife Versionen und Builds, die auf eine Signatur warten.
- **Collab, Security, Lieferkette und Delivery** (jeweils aus): Issues und Pull Requests, die einen Menschen brauchen; Dependabot, Code- und Secret-Scanning und Branch-Regeln ([Anleitung](monitor/docs/SENTINEL_SECURITY_deu.md)); nicht fixierte Actions und weite Berechtigungen ([Anleitung](monitor/docs/SENTINEL_SUPPLY_deu.md)); Releases und Tags. Was nicht gelesen werden konnte, wird benannt und nie als in Ordnung gezählt.
- **Workflow-Prüfer**: festgelegte Versionen und Berechtigungen, dazu optionale Regeln zu echten Angriffen, jede aus, bis Sie sie einschalten; ein Befund lässt sich in der Datei stummschalten ([Anleitung](monitor/docs/CONSOLE_TOOLS_deu.md)).
- **Eine Alarmliste** mit Filter nach Herkunft und Stummschaltungen, die von selbst enden.
- **Externe CI** (aus, nur lesend): Buildbot, GitLab CI, Jenkins und Azure Pipelines. Nur gegen simulierte Server getestet; Jenkins und Azure sind experimentell und haben einen eigenen Schalter ([Anleitung](monitor/docs/EXTERNAL_CI_deu.md)).
- **Sicherheitslage** (aus, nur lesend): wie Repositories und Organisation geschützt sind, bezogen auf OWASP und CIS. Keine Zertifizierung; die Organisationsprüfungen sind nur mit erfundenen Antworten getestet ([Anleitung](monitor/docs/POSTURE_deu.md)).

### Verstehen

- **Punktzahl** (ein): 0 bis 100 mit Buchstabe und Trend, oder „nicht genug Daten“ ([SCORE](monitor/docs/SCORE_deu.md)).
- **Zustand** jedes Repositories und des Teams, zuerst die, die einen Menschen brauchen ([HEALTH](monitor/docs/HEALTH_deu.md)).
- **Analyse** (ein): Dauern, Wartezeit, Schritte, wackelige und langsamer gewordene Workflows. **Zeiträume vergleichen** (aus).
- **Berichte** auf Anforderung oder nach Zeitplan (aus) ([Anleitung](monitor/docs/REPORT_SCHEDULE_deu.md)). TXT, PDF oder JSON eines Reiters.
- **Fehler und Lehren** (ein, lokal): ein Fehlerbuch und eine Kurzinfo vor dem Push ([LESSONS](monitor/docs/LESSONS_deu.md)).
- **Downloads und Zugriffe** (aus): lokaler Verlauf mit CSV; Besuche und Klone verlangen Push-Rechte ([TRAFFIC](monitor/docs/TRAFFIC_deu.md)).
- **Laufende Ausführungen live** (aus): Baum aus Ausführung, Jobs und Schritten mit Uhren, Abhängigkeiten und Warteschlange; Protokolle nach Ende eines Jobs ([FOLLOW](monitor/docs/FOLLOW_deu.md)).
- **Flotte nach Rolle und Gruppe**; Lese-APIs für CCTray und Sicherheit (aus) ([Anleitung](monitor/docs/FLEET_APIS_deu.md)).

<a name="writes"></a>

### Was auf GitHub schreiben kann

Sentinels und Ansichten lesen nur. Das hier schreibt:

- **Aktionen der Seite** (aus): erneut ausführen, abbrechen, schließen, mergen, genehmigen, einen Workflow aktivieren oder starten. Nur die Aktionen, die Sie erlauben, und **jede wird bestätigt**, nachdem angezeigt wurde, was gesendet wird ([Anleitung](monitor/docs/COLLABORATION_deu.md)).
- **Von der KI vorgeschlagene Befehle** (aus): Ein Mensch genehmigt jeden.
- **Stapelbefehle, die Sie selbst eingeben**: `dispatch --go`, `dispatch --real` und `finalize --execute`.
- **Automatisch, ohne Bestätigung im Einzelfall** (jeweils aus): ein erneuter Lauf, wenn die Infrastruktur ihn beendet hat (`teamwork.auto_rerun`, braucht auch eingeschaltete Aktionen); GitHub bitten, verlorene Webhook-Zustellungen erneut zu senden (`webhook.redeliver.enabled`); die temporären Webhooks des WebSocket-Transports.
- **Zeitpläne am Leben halten** (aus) schlägt nur vor; ohne Ihre Bestätigung wird nichts gesendet. Nicht an einem echten Repository erprobt.

Die neuen Aktionen der Zusammenarbeitsansichten sind nur mit erfundenen Antworten getestet.

### Benachrichtigen

- **Benachrichtigungen** (aus): Telegram, Discord, Slack, Matrix, MQTT, ntfy, Teams, E-Mail, Apprise oder eine lokale Adresse; im Teammodus je Benutzer. Gegen simulierte Server getestet ([Anleitung](monitor/docs/NOTIFICATIONS_deu.md)).
- **Ausgaben** (aus): `ci_red.json`, Prometheus-Metriken und JSON für Grafana.
- **Eingehender Webhook** (aus): signierte Ereignisse aktualisieren ein Repository sofort.
- **Lese-API v1**: öffnet sich selbst, wenn der Monitor als Dienst läuft, für eine einzelne Person geschlossen ([Anleitung](monitor/docs/API_V1_deu.md)).

### KI (optional)

- **Assistent, Zusammenfassungen und Chat** (aus): ein lokales Modell oder die API eines Anbieters. Der Schlüssel bleibt in einer Umgebungsvariable.
- **Analyse neuer roter Läufe** und **Berater** (je aus): Das Modell nennt zu jedem neuen echten Fehler Ursache, Ort und was zu tun ist und berät zu den Funden der Wächter, innerhalb eigener Grenzen; es verwirft oder ändert nie etwas ([Anleitung](monitor/docs/AI_deu.md)).
- **Panel der KI** (aus): ein Reiter mit dem, was die KI sagt (rote Läufe, Rat, Zusammenfassungen, Antworten) und ihrem Verbrauch gegen die Limits, auf Wunsch auf einem Wandbildschirm; das Schreiben dort hat einen eigenen Schalter ([Anleitung](monitor/docs/AI_deu.md)).
- **Vorschläge**: Die KI schlägt vor, Menschen entscheiden; sie führt nie selbst einen Befehl aus ([Anleitung](monitor/docs/ASSISTANT_deu.md)).
- **Für externe KI-Werkzeuge**: ein MCP-Server, den Sie starten (standardmäßig nur lesend; eine Aktion über MCP zu planen ist aus, und ein Mensch bestätigt sie trotzdem im Monitor), ein Feed, ein Live-Stream und zwei Skills ([SKILLS](monitor/docs/SKILLS_deu.md)).

### Teams, Telefone und Dienst

- **Mehrere Konten**, je ein Prozess; Dateien oder SQLite ([ACCOUNTS](monitor/docs/ACCOUNTS_deu.md), [STORAGE](monitor/docs/STORAGE_deu.md)).
- **Teammodus** (aus): Benutzer und Rollen. **Netzwerkmodus** (aus): Zugriff von einem anderen Gerät, mit Token.
- **Telefon** (aus): die Seite als App installieren und per QR-Code koppeln. Eine native Android-App ist **nicht verfügbar**: Ihr Repository enthält nur das Grundgerüst.
- **Dienst**: offizielles Docker-Image, Compose und eine systemd-Unit ([Anleitung](monitor/docs/DEPLOYMENT_deu.md)).
- **Öffentliche Demo**: eine statische Kopie mit erfundenen Daten, die Sie bauen können; nichts veröffentlicht sie von selbst.

### Erweitern, prüfen und Vorgaben erfüllen

- **Plugins** (aus): zwei offizielle und signierte von anderen. Eine Signatur ist keine Sandbox, und unter Windows und macOS behält ein Plugin den Netzwerkzugriff ([Anleitung](monitor/docs/PLUGINS_deu.md)).
- **Geheimnisse** (aus): das GitHub-Token im Schlüsselbund des Systems oder gelesen aus Vault, SOPS, Bitwarden oder einem Cloud-Secret-Speicher. Nur gegen simulierte Server und einen Entwicklungs-Vault getestet.
- **Compliance** (aus): strikter Nur-Lese-Modus (verweigert jedes Schreiben auf GitHub), Netzwerkrichtlinie, Bericht, Aufbewahrung, Legal Hold und ein signiertes oder exportiertes Aktionsprotokoll. Das Protokoll selbst ist ein. Keine Zertifizierung ([Anleitung](monitor/docs/COMPLIANCE_deu.md)).
- **Signierte Releases**: ab 2.2.0 prüft der Updater die Signatur. Eine installierte 2.1.x prüft sie bei diesem ersten Sprung nicht ([UPDATE](monitor/docs/UPDATE_deu.md)).
- **Hinweis auf eine neue Version** (ein): installiert nie von selbst.

## Was es spart

Der Monitor spart Zeit gegenüber dem manuellen Prüfen von Actions. Das ist eine **Schätzung, keine Messung**: etwa **85-95 % der Zeit für die Beobachtung der CI und die Sichtung von Fehlern** und dadurch etwa **15-25 % der Gesamtproduktivität eines Teams**, das mit vielen Repositorys arbeitet. Die Schätzung nimmt an, dass ohne den Monitor jemand den Actions-Tab jedes Repositorys öffnet, um zu sehen, was rot ist, und jedes fehlgeschlagene Protokoll liest, um die Ursache zu finden, dass jede Woche Fehler auftreten und dass Beobachten und Sichten ungefähr ein Sechstel bis ein Drittel der Arbeitszeit beanspruchen (nur unter dieser Annahme passen die beiden Zahlen zusammen). Bei wenigen Repositorys oder wenn heute niemand von Hand prüft, ist die Ersparnis deutlich kleiner.

| Aufgabe | Ohne den Monitor | Mit dem Monitor | Geschätzte Ersparnis |
| --- | --- | --- | --- |
| Jeden Workflow jedes Repositorys beobachten | Den Actions-Tab jedes Repositorys immer wieder öffnen | Eine Seite und eine Liste von Alarmen, die sich selbst aktualisieren | 85-95 % |
| Entscheiden, was wirklich rot ist | Läufe nach Augenmaß vergleichen (abgebrochene und übersprungene Läufe verdecken Fehler) | Eine Regel: der letzte beendete Lauf jedes Workflows im Standardzweig | 85-95 % |
| Die Ursache eines fehlgeschlagenen Laufs finden | Lauf, Job und Protokoll öffnen | Der Alarm nennt Workflow und Fehler bereits, samt der passenden Lehren | 85-95 % |
| Einen Fehler rechtzeitig bemerken | Später bemerken oder wenn es jemand sagt | Alarme, Benachrichtigungen und eine Kurzfassung für KI-Werkzeuge | 85-95 % |
| Bekannte Fehler nicht wiederholen, Sicherheit, Hygiene und bereite Releases | Hängt vom Gedächtnis und von manuellen Prüfungen ab | Bibliothek der Lehren und Wächter | Nicht beziffert |

Methode, Annahmen und wie Sie es in Ihrer eigenen Nutzung messen: [`monitor/docs/PRODUCTIVITY_deu.md`](monitor/docs/PRODUCTIVITY_deu.md).

## Auf einen Blick

| | |
|---|---|
| **Version** | **2.2.6** · [alle Releases](https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases) |
| **Voraussetzung** | Python 3.11+ und die GitHub-CLI (`gh auth login`); sonst nichts (die Konsolenansicht nutzt das optionale Paket `rich`) |
| **Öffnet** | eine Seite nur auf `127.0.0.1`, in acht Sprachen |
| **Schreibt auf GitHub** | nie durch einen Sentinel; Aktionen der Seite und der KI und Stapelbefehle verlangen Ihre Bestätigung; wenige Automatiken gibt es, alle aus ([Liste](#writes)) |
| **Exportiert** | `ci_red.json`, Prometheus-Metriken und JSON für Grafana (alles aus, bis Sie es einschalten) |

<!-- glance:begin -->

**Heute gemessen** (v2.2.6)

| | |
|---|---|
| **Reifegrad** | functional |
| **Tests** | 7107 Tests, genau, vom Test-Runner gezählt (`python -m unittest discover -s monitor/tests`) |
| **Einstellungen** | 1366 Einstellungen, alle mit Hilfe |
| **Sprachen** | 8 (Englisch, Spanisch, Deutsch, Französisch, Italienisch, Japanisch, Chinesisch und Portugiesisch) |
| **Im CI getestet auf** | ubuntu, windows, Python 3.11, 3.13 |

## Projektstatus

Jede Zeile ist ein Teil dieses Repositories, und die Ampel sagt, wie weit er heute ist: was die Tests und das CI zeigen können und was wirklich gelaufen ist, nicht was geplant ist.

🟢 Fertig und geprüft · 🟡 Funktioniert, mit bekannten Grenzen · 🟠 Teilweise fertig oder noch nicht geprüft · 🔴 Nicht fertig oder funktioniert nicht

| Bereich | Stand | Was das hier bedeutet |
|---|---|---|
| Monitor und Seite | 🟢 | Läuft täglich mit einem echten Konto; die Tests laufen im CI auf Ubuntu und Windows. |
| Sentinel (A1..A13) | 🟢 | Läuft täglich mit einem echten Konto; Stufen und Zeilen werden mit Fixtures getestet. |
| Benachrichtigungen | 🟡 | Gegen simulierte Server getestet; nicht jeder Kanal wurde am echten Dienst probiert. |
| Verbindung zu einem KI-Werkzeug und MCP | 🟡 | Feed, Zustand, Stream, Hook und MCP-Werkzeuge sind mit einem echten Server und einem simulierten Client getestet; noch kein unabhängiger Nutzer hat sie benutzt. |
| Lite-Edition | 🟡 | Im CI getestet und teilt Kanäle und Einstellungen mit der vollständigen; bisher wenig echter Einsatz. |
| GitHub-App, zentrales Panel und Sparmodus | 🟠 | Neu: mit simulierten Servern und Dateien getestet; noch nicht lange gegen den echten Dienst gelaufen. |
| Punktzahl jedes Kontos | 🟡 | Mit synthetischen Reihen, Testdaten und simulierten Servern geprüft; noch nicht wochenlang an echten Konten beobachtet. |
| Docker-Image und Dienstmodus | 🟡 | Das Image wird in der CI gebaut und geprüft (ohne Root, schreibgeschützt, mit widerrufener Anmeldung); noch wenig Zeit als Langzeitdienst. |
| Teammodus und mehrere Konten | 🟡 | Mit echten Prozessen und simulierten Benutzern geprüft; ein echtes Team hat ihn noch nicht lange genutzt. |
| Speicherung (Dateien und SQLite) | 🟡 | Mit beiden Speichern und den Migrationen dazwischen geprüft; eine monatealte Datenbank hat noch kein Update durchlaufen. |
| Linux und macOS | 🟠 | Linux wird nur im CI getestet; macOS wird vorerst nicht im CI getestet; der tägliche Einsatz ist unter Windows. |

<!-- glance:end -->

## Architektur

<p align="center"><img src="images/architecture.svg" alt="Architektur" width="640"></p>

## Hier beginnen: welche Ausgabe?

| Wenn Sie ... wollen | Start | Port |
|---|---|---|
| nur sehen, was läuft und was fehlschlägt (**hier beginnen**) | `MONITOR_LITE_GITHUB_ACTIONS` | 8766 |
| das ganze Konto für Sie überwacht: Alarme, Releases, Signatur, Bereitschaft, Analytik | `MONITOR_GITHUB_ACTIONS` (mit dem [Wächter](monitor/docs/SENTINEL_deu.md)) | 8765 |

Das Konsolenfenster nennt die laufende Ausgabe in Titel und erster Zeile. Noch unsicher? `python bin/actions_monitor.py --demo` öffnet die Seite mit erfundenen Daten, `--doctor` prüft Ihre Installation. [Ihre ersten fünf Minuten](monitor/docs/FIRST_STEPS_deu.md)

## Schnellstart

1. Installieren Sie Python 3.11 oder neuer und die [GitHub-CLI](https://cli.github.com/) und führen Sie `gh auth login` aus.
2. Laden Sie dieses Repository (oder das Zip des neuesten Releases) herunter und öffnen Sie den Ordner `monitor`.
3. Starten Sie es: Windows `MONITOR_GITHUB_ACTIONS.bat`, Linux `./MONITOR_GITHUB_ACTIONS.sh`, macOS Doppelklick auf `MONITOR_GITHUB_ACTIONS.command`, oder überall `python bin/actions_monitor.py`.
4. Öffnen Sie die ausgegebene Adresse (`http://127.0.0.1:<Port>`). Beim ersten Start entsteht `actions_monitor.json` aus dem Beispiel.
5. Öffnen Sie **Einstellungen**, um Ihr GitHub-Konto, die Ökosysteme (Gruppen von Repositories nach Namenspräfix) und alles Weitere festzulegen.

> Aktualisierst Sie von einer Version vor 1.5.0? [`monitor/docs/MIGRATING_deu.md`](monitor/docs/MIGRATING_deu.md)

## Die Lite-Ausgabe

Ein zweites, einfacheres Produkt im selben Paket: die Seite dessen, was läuft und was fehlschlägt, ohne den Wächter. Für alle, die nur ihre Runs beobachten wollen.

|  | Vollständig | Lite |
|---|---|---|
| Start | `MONITOR_GITHUB_ACTIONS` (`.bat` / `.sh` / `.command`) | `MONITOR_LITE_GITHUB_ACTIONS` (dieselben drei) |
| Port | 8765 | 8766 |
| Reiter | Jetzt, Wächter, Diagramme, Repositorys, Verlauf, Einstellungen | Jetzt, Diagramme, Repositorys, Verlauf, kurze Einstellungen |
| Kopfzeile | alle Kacheln, Bereitschaft, Signatur | laufend, wartend, Fehler und Erfolge der 24 h, Rechenminuten, Issues, Rot auf main, Repositorys, Kontingent, Verbindung |
| Wächter (Warnungen, Releases, Signatur-Warteschlange, Bereitschaft, Linter) | ja | nein: er wird nicht einmal importiert |
| Analyse, Benachrichtigungen, Webhook, KI, Prometheus- / Grafana-Ausgaben | ja; Analyse ein, der Rest aus, bis Sie ihn einschalten | nein: diese Pfade antworten mit 404 |
| Konfiguration | `actions_monitor.json` | `actions_monitor_lite.json` (beim ersten Start angelegt; der Wächter ist darin aus) |
| Zustandsdateien | `etag_cache.json`, `analytics_history.json`... | dieselben Namen mit der Endung `_lite` |

[`monitor/docs/LITE_deu.md`](monitor/docs/LITE_deu.md)

## Screenshots

### Die Seite

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_now_light.png"><img src="docs/screenshots/web_now_dark.png" alt="Jetzt" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_menu_groups_light.png"><img src="docs/screenshots/web_menu_groups_dark.png" alt="Das Menü in Gruppen: Beobachten, Wächter, Team, Berichte und Lernen" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_palette_light.png"><img src="docs/screenshots/web_palette_dark.png" alt="Die Palette auf Strg+K: ein Suchfeld für jeden Tab, jedes Repository und jede Aktion" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_update_notice_light.png"><img src="docs/screenshots/web_update_notice_dark.png" alt="Das Fenster, das eine neuere Version meldet" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_ci_light.png"><img src="docs/screenshots/web_sentinel_ci_dark.png" alt="Wächter: CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_external_ci_light.png"><img src="docs/screenshots/web_external_ci_dark.png" alt="Externe CI-Quellen: was jede meldet und warum eine nicht gelesen werden konnte" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_collab_light.png"><img src="docs/screenshots/web_sentinel_collab_dark.png" alt="Wächter: Zusammenarbeit" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_delivery_light.png"><img src="docs/screenshots/web_sentinel_delivery_dark.png" alt="Auslieferungs-Wächter: was gebaut, aber noch nicht ausgeliefert ist" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_supply_light.png"><img src="docs/screenshots/web_sentinel_supply_dark.png" alt="Lieferketten-Wächter: nicht festgelegte Actions und weite Berechtigungen" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_security_light.png"><img src="docs/screenshots/web_sentinel_security_dark.png" alt="Sicherheitswächter mit Befunden" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_posture_light.png"><img src="docs/screenshots/web_posture_dark.png" alt="Bericht zur Sicherheitslage von Repositorys und Organisation nach OWASP und CIS" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compliance_light.png"><img src="docs/screenshots/web_compliance_dark.png" alt="Compliance-Bericht der Installation: jede Zeile geprüft oder erklärt" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_collaboration_light.png"><img src="docs/screenshots/web_collaboration_dark.png" alt="Ansichten der Zusammenarbeit: was auf einen Menschen wartet und was getan werden könnte" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_roles_groups_light.png"><img src="docs/screenshots/web_roles_groups_dark.png" alt="Flotte nach Rolle des Workflows und nach Gruppe" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_traffic_light.png"><img src="docs/screenshots/web_traffic_dark.png" alt="Downloads und Datenverkehr: dreißig Tage Downloads, Besuche und Klone je Repository" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_follow_light.png"><img src="docs/screenshots/web_follow_dark.png" alt="Echtzeitansicht: die laufenden Runs, Job für Job und Schritt für Schritt, mit ihren Zeitmessern" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_screen_group.png" alt="Wandbildschirm einer Gruppe" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_proposals_light.png"><img src="docs/screenshots/web_proposals_dark.png" alt="Vorschläge der KI, über die ein Mensch entscheidet" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_assistant_chat_light.png"><img src="docs/screenshots/web_assistant_chat_dark.png" alt="Chat mit der KI, mit reinen Lesewerkzeugen und den gelesenen Quellen" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_extensions_light.png"><img src="docs/screenshots/web_extensions_dark.png" alt="Erweiterungen: was läuft, mit welchen Rechten und was isoliert ist" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_trend_light.png"><img src="docs/screenshots/web_sentinel_trend_dark.png" alt="Tagestrend: eine Linie für jede Kennzahl" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_fleet_light.png"><img src="docs/screenshots/web_fleet_dark.png" alt="Flotte: alle Repositorys auf einen Blick" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_reports_light.png"><img src="docs/screenshots/web_reports_dark.png" alt="Berichte" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_report_dialog_light.png"><img src="docs/screenshots/web_report_dialog_dark.png" alt="Den Bericht eines Tabs speichern: TXT, PDF oder JSON, mit dem Fenster Speichern unter des Browsers" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_theme_midnight.png" alt="Die ganze Seite in einem anderen Thema (Midnight)" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_1080p.png" alt="Wandanzeige: Übersicht" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_now_1080p.png" alt="Wandanzeige: Gerade jetzt" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_sentinels_1080p.png" alt="Wandanzeige: Wächter" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_rotate.png" alt="Wandanzeige, die sich von selbst durch die drei Bildschirme dreht" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_midnight.png" alt="Wandanzeige mit dem Logo der Organisation und eigenem Thema" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_alerts_light.png"><img src="docs/screenshots/web_alerts_dark.png" alt="Alarme: alle Wächter in einer Liste, mit lokalen Stummschaltungen" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_light.png"><img src="docs/screenshots/web_sentinel_dark.png" alt="Wächter" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_queue_light.png"><img src="docs/screenshots/web_sentinel_queue_dark.png" alt="Signatur-Warteschlange (Dringendstes zuerst)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_analytics_light.png"><img src="docs/screenshots/web_sentinel_analytics_dark.png" alt="A12 · Analytik: Dauer, Wartezeit, Schritte und instabile Workflows" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_saved_light.png"><img src="docs/screenshots/web_sentinel_saved_dark.png" alt="Gesparte Zeit: eine Schätzung in Minuten pro Woche, Aufgabe für Aufgabe, in der Analyse des CI-Wächters" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_charts_light.png"><img src="docs/screenshots/web_charts_dark.png" alt="Diagramme" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compare_light.png"><img src="docs/screenshots/web_compare_dark.png" alt="Zeiträume vergleichen: dieser Zeitraum gegen den vorherigen" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_repositories_light.png"><img src="docs/screenshots/web_repositories_dark.png" alt="Repositories" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_team_light.png"><img src="docs/screenshots/web_team_dark.png" alt="Team: die Gesundheit der Repositorys, als Rangliste" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_history_light.png"><img src="docs/screenshots/web_history_dark.png" alt="Verlauf" width="92%"></picture></p>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_about_light.png"><img src="docs/screenshots/web_about_dark.png" alt="Über" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_updater.png" alt="Der Updater: alle veröffentlichten Versionen, um auf jede davon zu wechseln" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_updates_light.png"><img src="docs/screenshots/web_updates_dark.png" alt="Menü System, Aktualisierungen: installierte und verfügbare Version" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_help_light.png"><img src="docs/screenshots/web_help_dark.png" alt="Hilfe, durchsuchbar und offline" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_basic_light.png"><img src="docs/screenshots/web_settings_basic_dark.png" alt="Einstellungen · Grundlagen: Tarif, Kontingente und Erkennung" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_now_light.png"><img src="docs/screenshots/web_network_now_dark.png" alt="Der Netzwerkmodus: die dauerhafte rote Leiste" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_notices_light.png"><img src="docs/screenshots/web_network_notices_dark.png" alt="Die Leiste am Fuß: der wichtigste Hinweis und das Fenster mit allen" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_settings_light.png"><img src="docs/screenshots/web_network_settings_dark.png" alt="Einstellungen · der Netzwerkmodus mit Warnung und dem Namen des HTTPS-Proxys" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_all_light.png"><img src="docs/screenshots/web_accounts_all_dark.png" alt="Alle Konten: eine Karte pro Konto" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_one_light.png"><img src="docs/screenshots/web_accounts_one_dark.png" alt="Die Seite eines Kontos, mit der Auswahl" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_live_light.png"><img src="docs/screenshots/web_accounts_live_dark.png" alt="Live-Ansicht: der Webhook-Empfänger und der Arbeitsmodus" width="92%"></picture></p>

<details><summary><b>Einstellungen, Unterreiter für Unterreiter</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_interface_light.png"><img src="docs/screenshots/web_settings_interface_dark.png" alt="Einstellungen · Dieser Browser" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_general_light.png"><img src="docs/screenshots/web_settings_general_dark.png" alt="Einstellungen · Allgemein" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_polling_light.png"><img src="docs/screenshots/web_settings_polling_dark.png" alt="Einstellungen · Aktualisierung und Grenzen" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_cache_light.png"><img src="docs/screenshots/web_settings_cache_dark.png" alt="Einstellungen · Lesen und Cache" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_quota_light.png"><img src="docs/screenshots/web_settings_quota_dark.png" alt="Einstellungen · Kontingent" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_sentinel_light.png"><img src="docs/screenshots/web_settings_sentinel_dark.png" alt="Einstellungen · Wächter" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_surface_light.png"><img src="docs/screenshots/web_settings_surface_dark.png" alt="Einstellungen · Oberflächenprüfungen (A10)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_readiness_light.png"><img src="docs/screenshots/web_settings_readiness_dark.png" alt="Einstellungen · Bereitschaft (A11)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_paths_light.png"><img src="docs/screenshots/web_settings_paths_dark.png" alt="Einstellungen · Ordner und Dateien" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_outputs_light.png"><img src="docs/screenshots/web_settings_outputs_dark.png" alt="Einstellungen · Ausgaben für andere Werkzeuge" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_ai_light.png"><img src="docs/screenshots/web_settings_ai_dark.png" alt="Einstellungen · Externe KI für den Wächter" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_webhook_light.png"><img src="docs/screenshots/web_settings_webhook_dark.png" alt="Einstellungen · Eingehender Webhook" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_notify_light.png"><img src="docs/screenshots/web_settings_notify_dark.png" alt="Einstellungen · Benachrichtigungen" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_analytics_light.png"><img src="docs/screenshots/web_settings_analytics_dark.png" alt="Einstellungen · Analytik" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_lint_light.png"><img src="docs/screenshots/web_settings_lint_dark.png" alt="Einstellungen · Workflow-Linter" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_console_light.png"><img src="docs/screenshots/web_settings_console_dark.png" alt="Einstellungen · Konsolenansicht" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_advanced_light.png"><img src="docs/screenshots/web_settings_advanced_dark.png" alt="Einstellungen · Erweitert (optional)" width="92%"></picture></p>

</details>

<details><summary><b>Konsolenwerkzeuge</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_read_report_light.png"><img src="docs/screenshots/console_read_report_dark.png" alt="read_report.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_migrate_state_light.png"><img src="docs/screenshots/console_migrate_state_dark.png" alt="migrate_state.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_plan_light.png"><img src="docs/screenshots/console_plan_dark.png" alt="gha_dispatch_all.py plan" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_lint_light.png"><img src="docs/screenshots/console_lint_dark.png" alt="lint_workflows.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_tui_light.png"><img src="docs/screenshots/console_tui_dark.png" alt="tui.py" width="92%"></picture></p>

</details>

<details><summary><b>Die Lite-Ausgabe</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_now_light.png"><img src="docs/screenshots/web_lite_now_dark.png" alt="lite · Jetzt" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_charts_light.png"><img src="docs/screenshots/web_lite_charts_dark.png" alt="lite · Diagramme" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_history_light.png"><img src="docs/screenshots/web_lite_history_dark.png" alt="lite · Verlauf" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_settings_light.png"><img src="docs/screenshots/web_lite_settings_dark.png" alt="lite · Einstellungen" width="92%"></picture></p>

</details>

Jedes Bild folgt dem hellen oder dunklen Design Ihrer GitHub-Seite.

*Demodaten: Die Repositories und Namen in den Bildern sind erfunden.*

## Einstellungen

Alles steht in `actions_monitor.json` (erzeugt aus `monitor/assets/examples/actions_monitor.example.json`). Der Reiter **Einstellungen** ändert nur eine feste Liste von Schlüsseln, geprüft und mit Sicherung vor jedem Speichern; Tokens und Geheimnisse werden nie angezeigt oder in diese Datei geschrieben. Ökosysteme, Build-Ziele und Stapelprofile sind eigene Dateien, auf die Sie verweisen (`ecosystems_file`, `targets_file`, `profiles_file`), mit neutralen Vorlagen `*.example.json`. Vollständige Referenz: [`monitor/docs/SETTINGS_deu.md`](monitor/docs/SETTINGS_deu.md).

## Ausgaben für Grafana und Dashboards

Standardmäßig aus, nur lokal (`127.0.0.1`) und ohne zusätzliches Token. Nach dem Einschalten in den Einstellungen gibt es `/metrics` (Prometheus-Format), `/api/outputs/grafana.json` und `/api/outputs/dashboard.json` sowie ein importierbares Grafana-Dashboard in [`monitor/docs/grafana`](monitor/docs/grafana). Details: [`monitor/docs/OUTPUTS_deu.md`](monitor/docs/OUTPUTS_deu.md). Das Format von `ci_red.json`: [`monitor/docs/CI_RED_SCHEMA_deu.md`](monitor/docs/CI_RED_SCHEMA_deu.md).

## Sicherheit

- **Nur dieser Rechner** als Vorgabe: Er lauscht auf `127.0.0.1` und weist andere `Host`- oder `Origin`-Werte ab. Der Netzwerkmodus (aus) verlangt bei jeder Anfrage ein Zugriffstoken; ohne TLS ist es unverschlüsseltes HTTP, also nie ins Internet stellen.
- **Kein gespeichertes Token** als Vorgabe: Er nutzt Ihr eigenes `gh`. Ein Token im Monitor zu halten ist optional und aus.
- **Schreiben auf GitHub**: genau die Fälle unter [Was auf GitHub schreiben kann](#writes). Der strikte Nur-Lese-Modus verweigert sie alle.
- **Teammodus** (aus): Anmeldung, Rollen, Sperren und Protokoll der Zugriffe ([DEPLOYMENT](monitor/docs/DEPLOYMENT_deu.md), [ACCOUNTS](monitor/docs/ACCOUNTS_deu.md)).
- **Grenzen**: Plugins anderer sind Programme, denen Sie vertrauen; die Schwärzung erkennt nicht jedes Geheimnis; es gibt keine Verschlüsselung ruhender Daten.

## Tests

Sie brauchen weder Netz noch zusätzliche Pakete:

```
python -m unittest discover -s monitor/tests
```

## Repository-Struktur

<p align="center"><img src="images/repository-structure.svg" alt="Repository-Struktur" width="100%"></p>

```
TOOLS-GITHUB-ACTIONS-MONITOR/
├── monitor/                            das Programm
├── docs/                               Architektur, Bilder, Fahrplan
├── tools/                              Bilder, Anleitungen, Demo
├── deploy/                             Image, Compose, systemd
├── images/                             Banner und Bilder
├── .github/                            CI und Formulare
├── CHANGELOG.md                        Änderungen je Version
├── LICENSE NOTICE AUTHORS              Lizenzen und Urheber
├── CONTRIBUTING.md SECURITY.md         mithelfen, melden
├── SUPPORT.md CODE_OF_CONDUCT.md       Support und Verhalten
└── monitor/
    ├── MONITOR_GITHUB_ACTIONS.*        die Starter (Doppelklick)
    ├── MONITOR_LITE_GITHUB_ACTIONS.*   die Lite-Ausgabe
    ├── BATCH_GITHUB_ACTIONS.*          das Menü der Build-Stapel
    ├── src/                            das importierbare Paket
    ├── assets/                         Beispiele, Seite, Sprachen
    ├── bin/                            die kurzen Befehle (read_report, monitor_cli ...)
    ├── tests/                          Offline-Tests
    ├── docs/                           Anleitungen, Schnellstarts, Schemas
    ├── skills/                         die zwei Skills für KIs
    └── tools/                          Release- und Migrationsskripte
```

## Dokumentation

- [`monitor/docs/SETTINGS_deu.md`](monitor/docs/SETTINGS_deu.md): alle Einstellungen
- [`monitor/docs/OUTPUTS_deu.md`](monitor/docs/OUTPUTS_deu.md): Metriken, Grafana und Exporte
- [`monitor/docs/CI_RED_SCHEMA_deu.md`](monitor/docs/CI_RED_SCHEMA_deu.md): das Format von ci_red.json
- [`monitor/docs/CI_RED_BRIDGE_deu.md`](monitor/docs/CI_RED_BRIDGE_deu.md): ci_red.json in ein Dashboard bringen
- [`monitor/docs/WEBHOOK_deu.md`](monitor/docs/WEBHOOK_deu.md): der eingehende Webhook
- [`monitor/docs/CHATOPS_deu.md`](monitor/docs/CHATOPS_deu.md): lesende Chat-Befehle für Slack und Discord
- [`monitor/docs/SOUNDS_deu.md`](monitor/docs/SOUNDS_deu.md): ein Ton für jede Ereignisart
- [`monitor/docs/UPDATE_deu.md`](monitor/docs/UPDATE_deu.md): der Updater: auf eine andere Version wechseln und die Konfiguration migrieren
- [`monitor/docs/OPS_deu.md`](monitor/docs/OPS_deu.md): Die Installation betreiben: vollständige Sicherung, Wiederherstellung, geplante Sicherung, Bereinigung auf Anforderung, der Doctor und seine Exit-Codes, Appliance mit systemd und Docker
- [`monitor/docs/LITE_deu.md`](monitor/docs/LITE_deu.md): Die Lite-Ausgabe
- [`monitor/docs/COMPLETE_INDIVIDUAL_deu.md`](monitor/docs/COMPLETE_INDIVIDUAL_deu.md): Vollausgabe für eine Person
- [`monitor/docs/COMPLETE_SERVICE_deu.md`](monitor/docs/COMPLETE_SERVICE_deu.md): Vollausgabe als Dienst
- [`monitor/docs/COMPLETE_TEAM_deu.md`](monitor/docs/COMPLETE_TEAM_deu.md): Vollausgabe für ein Team
- [`monitor/docs/API_deu.md`](monitor/docs/API_deu.md): Die API für Clients
- [`monitor/docs/API_V1_deu.md`](monitor/docs/API_V1_deu.md): Die Lese-API v1, Schritt für Schritt
- [`monitor/docs/ASSISTANT_deu.md`](monitor/docs/ASSISTANT_deu.md): Der Assistent: feste, nur lesende Fragen an Ihre KI
- [`monitor/docs/NOTIFICATIONS_deu.md`](monitor/docs/NOTIFICATIONS_deu.md): Benachrichtigungen und der Adapter-Vertrag

- [`monitor/docs/SKILLS_deu.md`](monitor/docs/SKILLS_deu.md): die zwei Skills für KIs, wie sie entstehen und wie man sie installiert
- [`monitor/docs/SCREENS_deu.md`](monitor/docs/SCREENS_deu.md): Größen, Ausrichtung und mehrere Bildschirme
- [`monitor/docs/LESSONS_deu.md`](monitor/docs/LESSONS_deu.md): das Fehlerbuch, die Lektionsbibliothek und die Kurzinfo vor einem Push
- [`monitor/docs/AI_deu.md`](monitor/docs/AI_deu.md): der KI-Assistent: Anbieter, Sicherheit und Aktionen
- [`monitor/docs/ANALYTICS_deu.md`](monitor/docs/ANALYTICS_deu.md): Analytik, bedingte Lesungen und verlorene Verbindung
- [`monitor/docs/CONSOLE_TOOLS_deu.md`](monitor/docs/CONSOLE_TOOLS_deu.md): der Workflow-Linter und die Konsolenansicht
- [`monitor/docs/DEPLOYMENT_deu.md`](monitor/docs/DEPLOYMENT_deu.md): als Dienst betreiben (das offizielle Image, Compose, systemd), hinter einem Proxy, wenn GitHub den Zugang widerruft, Berechtigungen
- [`monitor/docs/LAYOUT_deu.md`](monitor/docs/LAYOUT_deu.md): die Ordner des Monitors, der Umzug ab 1.8.1 und die Karte für KIs
- [`monitor/docs/QUICKSTART_de.txt`](monitor/docs/QUICKSTART_de.txt): erste Schritte, in acht Sprachen
- [`monitor/docs/FIRST_STEPS_deu.md`](monitor/docs/FIRST_STEPS_deu.md): Ihre ersten fünf Minuten
- [`monitor/docs/SENTINEL_deu.md`](monitor/docs/SENTINEL_deu.md): der Wächter und seine Prüfungen A1-A13
- [`monitor/docs/COLLAB_deu.md`](monitor/docs/COLLAB_deu.md): der Collab-Wächter, der Reiter Alarme und die Stummschaltungen
- [`monitor/docs/SENTINEL_SECURITY_deu.md`](monitor/docs/SENTINEL_SECURITY_deu.md): Der Sicherheitswächter: Dependabot, Code-Scanning, Geheimnisse, Branch-Schutz, Workflow-Berechtigungen und CODEOWNERS, und was er nicht prüfen konnte
- [`monitor/docs/SENTINEL_SUPPLY_deu.md`](monitor/docs/SENTINEL_SUPPLY_deu.md): Der Lieferketten-Wächter: nicht gebundene Actions, bewegliche Branches, weite oder fehlende Workflow-Berechtigungen und pull_request_target mit Checkout, und was er nicht lesen konnte
- [`monitor/docs/SENTINEL_DELIVERY_deu.md`](monitor/docs/SENTINEL_DELIVERY_deu.md): Der Auslieferungs-Wächter: unveröffentlichte Einträge, Tags ohne Release, Releases ohne Notizen oder Dateien, uneinheitliche Versionen und Pins hinter einem gemeinsamen Vertrag, und was er nicht lesen konnte
- [`monitor/docs/AUDIT_LOG_deu.md`](monitor/docs/AUDIT_LOG_deu.md): Das Aktionsprotokoll: wer was geändert hat, die Hash-Kette, wer es liest und die Einstellungen
- [`monitor/docs/HEALTH_deu.md`](monitor/docs/HEALTH_deu.md): Die Gesundheit eines Repositorys und des Teams: woraus sie besteht, der Tab Team, die Direktlinks und die API
- [`monitor/docs/REPORT_SCHEDULE_deu.md`](monitor/docs/REPORT_SCHEDULE_deu.md): Geplante Berichte: die Punktzahl, was sich geändert hat, die Repositorys, die einen Menschen brauchen, und die offenen Meldungen als HTML und Markdown, der Zeitplan und die Dateien
- [`monitor/docs/CLI_deu.md`](monitor/docs/CLI_deu.md): die Befehlszeile als Client des Monitors
- [`monitor/docs/CLI_OPERATOR_deu.md`](monitor/docs/CLI_OPERATOR_deu.md): die Befehlszeile für den Betreiber: Formate, watch, completions und Exit-Codes
- [`monitor/docs/KIOSK_deu.md`](monitor/docs/KIOSK_deu.md): der Monitor auf einem Fernseher oder einer Wand
- [`monitor/docs/ACCOUNTS_deu.md`](monitor/docs/ACCOUNTS_deu.md): mehrere Konten, je ein Prozess
- [`monitor/docs/QUOTAS_deu.md`](monitor/docs/QUOTAS_deu.md): Kontingente und Tarife von GitHub
- [`monitor/docs/MODES_deu.md`](monitor/docs/MODES_deu.md): Arbeitsmodi: normal, schnell und Turbo
- [`monitor/docs/EXTERNAL_CI_deu.md`](monitor/docs/EXTERNAL_CI_deu.md): Externe CI-Quellen, nur lesend: Buildbot, GitLab CI, Jenkins, Azure Pipelines
- [`monitor/docs/PLUGINS_deu.md`](monitor/docs/PLUGINS_deu.md): Plugins (standardmäßig aus), ihre Pakete, die Isolierung und das Token aus einem Geheimnisspeicher
- [`monitor/docs/POSTURE_deu.md`](monitor/docs/POSTURE_deu.md): Sicherheitslage von Repositorys und Organisation, nur lesend
- [`monitor/docs/COMPLIANCE_deu.md`](monitor/docs/COMPLIANCE_deu.md): Compliance: strikter Nur-Lese-Modus, Netzwerkrichtlinie, Bericht, Aufbewahrung und Sperre, signiertes und exportiertes Aktionsprotokoll
- [`monitor/docs/TRAFFIC_deu.md`](monitor/docs/TRAFFIC_deu.md): Downloads und Zugriffe
- [`monitor/docs/FOLLOW_deu.md`](monitor/docs/FOLLOW_deu.md): Laufende Ausführungen, live verfolgt
- [`monitor/docs/ECOSYSTEM_TOOLS_deu.md`](monitor/docs/ECOSYSTEM_TOOLS_deu.md): Die Werkzeuge rund um den Monitor und ihre Unterstützung
- [`monitor/docs/EDITIONS_deu.md`](monitor/docs/EDITIONS_deu.md): Vollständig und Lite: was in jeder Edition steckt
- [`monitor/docs/COLLABORATION_deu.md`](monitor/docs/COLLABORATION_deu.md): Ansichten der Zusammenarbeit und optionale GitHub-Aktionen
- [`monitor/docs/FLEET_APIS_deu.md`](monitor/docs/FLEET_APIS_deu.md): Flotte nach Rolle und Gruppe, CCTray- und Sicherheits-APIs, Berichts-Fingerabdruck, Demo-Seite
- [`monitor/docs/AI_CONNECTION_deu.md`](monitor/docs/AI_CONNECTION_deu.md): Ein KI-Werkzeug verbinden: alles, was der Monitor sagt, als Signale, in der Zusammenfassung, im Endpunkt, in den MCP-Werkzeugen und im Hook
- [`monitor/docs/AI_SETUP_PROMPT_deu.md`](monitor/docs/AI_SETUP_PROMPT_deu.md): Den Monitor mit einer KI einrichten: ein Prompt für Ihren KI-Assistenten, der ihn installiert, Sie fragt, was Sie möchten, und die Konfiguration schreibt
- [`monitor/docs/QUOTA_deu.md`](monitor/docs/QUOTA_deu.md): Mehr Kontingent, weniger Verbrauch: Sparmodus, das zentrale Panel, eine GitHub-App und wie man das Kontingent teilt
- [`monitor/docs/EXTRAS_deu.md`](monitor/docs/EXTRAS_deu.md): Optionale Extras: das Protokoll des fehlgeschlagenen Schritts und ein schreibgeschütztes Token der GitHub-App
- [`monitor/docs/SCORE_deu.md`](monitor/docs/SCORE_deu.md): Die Punktzahl eines Kontos: Teile, Zustände, API, der Chip in der Kopfzeile, die Warnung und die Einstellungen
- [`monitor/docs/COMPARE_deu.md`](monitor/docs/COMPARE_deu.md): Zeiträume vergleichen: dieser Zeitraum gegen den davor, die Kennzahlen, der Kalenderfilter, die Zustände ohne Zahl, die API, der Befehl und die Einstellungen
- [`monitor/docs/STORAGE_deu.md`](monitor/docs/STORAGE_deu.md): Speicherung und Aufbewahrung: Dateien oder SQLite, Sicherung, Migration und was behalten wird
- [`monitor/docs/ADVANCED_deu.md`](monitor/docs/ADVANCED_deu.md): Erweiterte Funktionen (alle standardmäßig aus)
- [`monitor/docs/AI_ALERTS_deu.md`](monitor/docs/AI_ALERTS_deu.md): Meldungen für KIs: der Feed, die Kurzfassung, der Hook und der Stream
- [`monitor/docs/AUDIT_PACKAGE_deu.md`](monitor/docs/AUDIT_PACKAGE_deu.md): Paket für den Prüfer
- [`monitor/docs/LARGE_ACCOUNTS_deu.md`](monitor/docs/LARGE_ACCOUNTS_deu.md): Große Konten: hunderte Repositorys
- [`monitor/docs/ORGANIZATIONS_deu.md`](monitor/docs/ORGANIZATIONS_deu.md): Organisationen und große Konten
- [`monitor/docs/PRODUCTIVITY_deu.md`](monitor/docs/PRODUCTIVITY_deu.md): was der Monitor spart: eine Schätzung, ihre Annahmen und wie man sie misst

## Mitwirken

Lesen Sie [CONTRIBUTING.md](CONTRIBUTING.md). Melden Sie Fehler und Ideen mit den Issue-Formularen; Sicherheitsprobleme wie in [SECURITY.md](SECURITY.md) beschrieben.

## Urheber

Geschrieben von **JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## Lizenz

Der Code steht unter GPL-3.0-or-later, die Dokumentation unter CC BY-SA 4.0. Siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).
