<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](NOTIFICATIONS.md) | [🇪🇸 Español](NOTIFICATIONS_spa.md) | [🇫🇷 Français](NOTIFICATIONS_fra.md) | [🇮🇹 Italiano](NOTIFICATIONS_ita.md) | **🇩🇪 Deutsch** | [🇨🇳 简体中文](NOTIFICATIONS_zho.md) | [🇯🇵 日本語](NOTIFICATIONS_jpn.md) | [🇵🇹 Português](NOTIFICATIONS_por.md)

# Benachrichtigungen

Optional und **standardmäßig aus**. Die Ereignisse des Feeds (ein neues Rot, ein hängender Build, ein Build, der auf seine Signatur wartet, eine verlorene Verbindung, ein vom Webhook gemeldeter fehlgeschlagener Run) lassen sich an einen Chat oder ein Gerät senden. Eine Benachrichtigung ist nur eine Nachricht mit Link: Sie startet nie neu, bricht nie ab und schreibt nie etwas auf GitHub.

## Kanäle

- `telegram` (ein Bot), `discord` und `slack` (Kanal-Webhook), `matrix` (ein Raum), `mqtt` (ein Broker auf diesem Rechner, für Lichter und Signalgeber) und `http_local` (ein POST an eine Adresse auf diesem Rechner).
- Jeder Kanal hat im Reiter Einstellungen (Unterreiter Benachrichtigungen) einen eigenen Schalter und eine Schaltfläche für einen Test.


## Sicherheit

- Tokens und Webhook-URLs werden nie in der Konfiguration gespeichert: Sie tragen den NAMEN einer Umgebungsvariable ein, der Wert wird erst beim Senden gelesen, nie angezeigt, nie protokolliert.
- `discord` akzeptiert nur `discord.com`, `slack` nur `hooks.slack.com`; `mqtt` und `http_local` nur `127.0.0.1`, `localhost` oder `[::1]`.
- Ein Ziel, das eine Loopback-, private (10.x, 172.16-31.x, 192.168.x, fc00::/7), Link-Local- (169.254.x mit der Cloud-Metadatenadresse, fe80::/10), gemeinsame (100.64.0.0/10) oder reservierte Adresse ist oder dorthin aufgelöst wird, wird abgelehnt, solange `notify.allow_private_targets` aus ist (Standard). Der Name wird einmal aufgelöst, die Verbindung geht zur geprüften Adresse, und jede Weiterleitung durchläuft dieselbe Regel. So erreicht ein falsch eingetragener Matrix-Server weder Ihren Router noch den Metadatendienst einer Cloud-Maschine.
- Höchstens `notify.max_per_hour` Nachrichten verlassen den Rechner; ein fehlgeschlagenes Senden wird gezählt und ignoriert, es stoppt den Monitor nie.


## Der Adapter-Vertrag

- Für einen Dienst, der nicht in der Liste steht, starten Sie einen kleinen Empfänger auf diesem Rechner und richten `http_local` darauf. Er erhält einen POST mit `Content-Type: application/json` und diesem Rumpf: `{"kind": "red_new", "repo": "demo-repo", "text": "...", "url": "https://.../actions/runs/1"}`.
- `kind` ist eines von `red_new`, `red_fixed`, `stuck_new`, `pending_sign`, `release_due`, `rate_low`, `offline`, `online`, `alerts_up`, `workflow_failed`, `ai_alert`, `collab_new`, `collab_fixed`, `credential_blind`, `credential_back`, `github_incident`, `github_incident_over`, `score_dropped`, `security_new`, `security_fixed`, `delivery_new`, `delivery_fixed`, `alerts_digest`, `silence_review`. Felder kommen nur hinzu. Antworten Sie mit einem beliebigen 2xx; alles andere zählt als Fehler.
- `mqtt` veröffentlicht dasselbe JSON als Nutzlast einer QoS-0-Nachricht auf `notify.channels.mqtt.topic`.

## Apprise (optional, standardmäßig aus)

Der Kanal `apprise` übergibt die Nachricht an den Befehl `apprise` (selbst installieren, zum Beispiel `pip install apprise`), damit jeder der Dienste erreicht werden kann, die er kennt. Die Adressen enthalten die Geheimnisse dieser Dienste, daher stehen sie in einer Umgebungsvariable, deren NAME `notify.channels.apprise.urls_env` ist (durch Leerzeichen oder Kommas getrennt, höchstens zehn); sie werden für den Augenblick des Aufrufs in eine private temporäre Datei geschrieben, nie in die Argumente des Befehls, und der Befehl erhält eine Umgebung ohne die Schlüssel des Monitors. **Apprise öffnet eigene Verbindungen: Der Schutz des Monitors vor privaten Adressen gilt dafür nicht**, was es erreicht, hängt also von den Adressen ab, die Sie ihm geben; deshalb hat der Kanal einen eigenen Schalter, standardmäßig aus, und ist als Sicherheitseinstellung markiert. Fehlt der Befehl, sagt der Kanal `not_installed`; ein Fehler wird wie jeder andere gezählt und stoppt den Monitor nie.

## Der Zustand von GitHub (standardmäßig aus)

Mit eingeschaltetem `github_status.enabled` liest der Monitor alle `github_status.interval_seconds` (standardmäßig 300) die öffentliche Zusammenfassung von githubstatus.com: ein kleines JSON, ohne Konto, und nichts über Sie wird gesendet. Die Leiste unten auf der Seite zeigt den Zustand von GitHub. Hat GitHub Actions einen Vorfall, meldet der Monitor ihn einmal (die Arten `github_incident` und `github_incident_over`, die nur benachrichtigt werden, wenn Sie sie zu `notify.events` hinzufügen), und mit `github_status.mark_reds` (an) nennt ein während des Vorfalls auftretendes Rot im Text und im Feld `possible_cause` die „mögliche Ursache: ein Vorfall bei GitHub“. Das Rot selbst wird nie verborgen. Mit `github_status.quiet_notices` (standardmäßig aus) werden die Meldungen dieser Rotstände bis zum Ende des Vorfalls zurückgehalten und dann einmal gemeldet, mit der Zahl der noch roten; eine Meldung wird nie länger als sechs Stunden zurückgehalten, und die Rotstände bleiben im Verlauf und auf der Seite.

## Das Limit pro Stunde zählt Nachrichten

`notify.max_per_hour` begrenzt die NACHRICHTEN, die den Computer verlassen, nicht die Ereignisse: Ein Ereignis, das an drei Kanäle geht, verbraucht drei Einheiten, eine je Kanal. Reicht das Kontingent nicht für alle Kanäle, erhalten die ersten Kanäle der Liste die Nachricht, der Rest wird verworfen (die Seite zählt sie als «begrenzt»). Ein Kanal, der nicht senden kann (kein Geheimnis, falsche Adresse), verbraucht nichts. Gezählt wird unter einer einzigen Sperre, mehrere Threads können das Limit also nie überschreiten.

## Benachrichtigungen je Benutzer (Teammodus)

Standardmäßig aus (`notify.users.enabled`). Bei eingeschaltetem Teammodus wählt jeder Benutzer unter `GET/POST /api/auth/me/notify` die Kanäle (`ntfy`, `teams`, `email`), die Sentinels (`ci`, `collab`), die Mindeststufe (`info`, `warn`, `bad`), ob er die Ereignisse des Systems möchte und ob die Nachrichten sofort oder gesammelt als Zusammenfassung kommen (`hourly`, `daily`). Die Rolle bestimmt, was ein Benutzer erfahren darf: ein Betrachter die CI-Ereignisse der Konten, die er sehen darf; ein Maintainer zusätzlich, was auf einen Menschen wartet (ein Build wartet auf die Signatur, ein Release ist fällig); ein Administrator zusätzlich die Ereignisse des Systems. Ein Ereignis eines Kontos erreicht nie jemanden, der dieses Konto nicht sehen darf. `notify.users.max_per_hour` begrenzt die Nachrichten je Benutzer.

- `ntfy`: das Thema jedes Benutzers auf dem Server `notify.channels.ntfy.server` (https oder einer auf diesem Rechner); ein Zugriffstoken ist optional.
- `teams`: die Adresse des eingehenden Webhooks eines Teams-Kanals (nur Hosts von Microsoft). Die Nachricht geht immer mit ihrem `Content-Length` (nie in Stücken, was Teams ablehnt) und bei einer Workflows-Adresse (`logic.azure.com`, `powerplatform.com`) als Adaptive Card.
- `email`: die Adresse des Benutzers, gesendet über ein Relay auf diesem Rechner ohne Anmeldung (`notify.channels.email`).

Die Adresse des Teams-Webhooks und das ntfy-Token verwahrt das System verschlüsselt (DPAPI, Schlüsselbund, Secret Service oder eine private Datei); sie erscheinen nie in einer Antwort, einem Protokoll oder der Konfiguration; beim Löschen eines Benutzers werden sie gelöscht. `MONITOR_SECRET_BACKEND=file` erzwingt die private Datei. Jeder Kanal ist aus, bis der Administrator ihn einschaltet. Die Zusammenfassung sammelt die Meldungen, die der Benutzer noch nicht gesehen hat (bis `notify.digest.max_items`); `POST /api/auth/me/notify/seen` markiert sie als gesehen und sie werden nicht gesendet; `POST /api/auth/me/notify/test` sendet eine Testnachricht an die Kanäle des Benutzers. Ein Administrator liest die Einstellungen aller (nie ein Geheimnis) unter `GET /api/auth/notify`.

### Das Panel jedes Benutzers

Im Teammodus hat das Menü des angemeldeten Benutzers (der Name oben) den Eintrag **Benachrichtigungen**. Das Panel zeigt und speichert dieselben Einstellungen wie `GET/POST /api/auth/me/notify`: ob Sie Benachrichtigungen wollen, die Kanäle (ntfy mit Thema und optionalem Token, Teams mit der Webadresse des Kanals, E-Mail mit einer Adresse), die Wächter (CI, Zusammenarbeit), die niedrigste Stufe, die Systemereignisse (nur für Administratoren) und ob jeder Alarm sofort oder in einer stündlichen oder täglichen Zusammenfassung kommt. Ein bereits gespeichertes Geheimnis wird als gespeichert angezeigt und nie in die Seite zurückgegeben; es wird nur gesendet, wenn Sie ein neues eintippen, ein leeres Feld behält es. **Test senden** schickt eine Nachricht an Ihre Kanäle, **Ich habe meine Alarme gesehen** markiert die offenen als gesehen. Hat der Administrator `notify.users.enabled` nicht eingeschaltet, sagt das Panel es: Sie können Ihre Auswahl speichern, es wird noch nichts gesendet.

## Viele Meldungen oder immer wieder dieselben

Vier optionale Einstellungen des Blocks `alerts` (standardmäßig alle aus oder leer) bestimmen, was die obigen Kanäle erreicht. Die Listen, der Tab Meldungen und das Ereignisprotokoll zeigen weiterhin alles.

- **Dauerhaftes Stummschalten** (`alerts.silences`): ein Eintrag pro Zeile, `Repository:Workflow:Branch;Grund;Prüfdatum`. Alles außer dem Repository ist optional, und `*` passt auf jeden Text. Passende Meldungen gelten als stummgeschaltet, niemand wird benachrichtigt, und am Prüfdatum wird einmal erinnert; das Stummschalten gilt, bis Sie es entfernen.
- **Dienste und kurze Crons** (`alerts.service`): Ein Workflow, der nur geplant oder von Hand läuft und gelegentlich fehlschlägt, wird erst nach `failures` Fehlschlägen in Folge gemeldet, oder wenn `rate_percent` seiner letzten Runs fehlschlugen; einmal gemeldet und einmal aufgehoben statt in Schleife. `workflows` fügt dieser Klasse weitere Workflows hinzu.
- **Nach Commit bündeln** (`alerts.group`): Werden `min` oder mehr Workflows eines Repositorys beim selben Commit rot, listet eine Benachrichtigung sie auf.
- **Zusammenfassung bei vielen** (`alerts.digest`): Nach `threshold` Benachrichtigungen in der letzten Stunde werden die übrigen zurückgehalten und alle `minutes` Minuten als eine Zusammenfassung gemeldet. Die zurückgehaltenen Ereignisse bleiben im Ereignisprotokoll.

## Eine Benachrichtigung nicht wiederholen

Mit eingeschaltetem `notify.dedupe_ledger` (standardmäßig aus) führt der Monitor in einer kleinen Datei des Datenordners ein Verzeichnis dessen, was er schon gemeldet hat: ein Hash aus Art des Ereignisses, Repository, Workflow und Link des Laufs, nie der Text. Dieselbe Benachrichtigung wird nicht erneut gesendet, wenn eine Seite neu geladen wird, nach einem Neustart oder wenn eine Pipeline das Fenster kurz verlässt und zurückkehrt; ein neuer Lauf desselben Workflows ist eine neue Benachrichtigung. Ein Label wird `notify.dedupe_hours` Stunden gemerkt (standardmäßig 24). `notify.max_event_age_hours` (0 = aus) verwirft außerdem ein Ereignis, dessen eigenes Datum älter ist: die Nachricht von etwas, das vor Tagen passiert ist, ist keine Nachricht.

Der Microsoft-Teams-Kanal akzeptiert die Adresse eines **Workflows**-Ablaufs von Power Automate (Hosts `logic.azure.com` und `api.powerplatform.com`) ebenso wie die alten Office-365-Konnektoren (`webhook.office.com`, `outlook.office.com`): Legen Sie den Ablauf mit dem Trigger „Beim Empfang einer Teams-Webhook-Anforderung“ an, kopieren Sie seine Adresse in die vom Kanal genannte Variable, und der Monitor schickt eine einfache Textnachricht dorthin.
