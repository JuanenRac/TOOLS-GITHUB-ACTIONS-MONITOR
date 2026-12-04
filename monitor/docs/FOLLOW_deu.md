<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](FOLLOW.md) | [🇪🇸 Español](FOLLOW_spa.md) | [🇫🇷 Français](FOLLOW_fra.md) | [🇮🇹 Italiano](FOLLOW_ita.md) | **🇩🇪 Deutsch** | [🇨🇳 简体中文](FOLLOW_zho.md) | [🇯🇵 日本語](FOLLOW_jpn.md) | [🇵🇹 Português](FOLLOW_por.md)

# Laufende Ausführungen, live verfolgt

Ein Baum der noch nicht beendeten Ausführungen: Ausführung, Jobs und Schritte mit ihrem Zustand, mitlaufende Uhren, worauf jeder Job wartet, seine Warteschlange und sein Runner, seine Anmerkungen und, sobald ein Job beendet ist, das Protokoll jedes Schritts. Complete-Ausgabe; standardmäßig aus.

## Einschalten

Schalten Sie `follow.enabled` ein (Einstellungen > Laufende Ausführungen). Der Kasten „Live-Verfolgung“ erscheint am Ende des Reiters für den aktuellen Stand. Gelesen wird nur, solange dieser Reiter angezeigt wird und der Browser-Tab sichtbar ist; 30 Sekunden nach dem letzten Blick hört es auf.

## Was gelesen wird und was es kostet

Nur GET-Anfragen, nur für noch nicht beendete Ausführungen (und einmal mehr, wenn sie enden). Der Monitor listet dafür nichts Neues auf: Er nimmt die Ausführungen, die sein Zyklus und die Webhook-Ereignisse schon kennen. Jeder Takt (`follow.interval_s`, standardmäßig 8 Sekunden) fragt die Jobs jeder verfolgten Ausführung ab, höchstens `follow.max_runs`; die Ausführung selbst nur dann, wenn keiner ihrer Jobs läuft. Jede Anfrage trägt das ETag der letzten Antwort: Ein 304 kostet nichts vom Kontingent. Nach zehn 304 in Folge wird die Adresse einmal vollständig gelesen.

Es pausiert von selbst: wenn nicht mehr als `follow.quota_floor` Anfragen übrig sind (oder `min_rate_remaining`, falls höher), nach `follow.max_calls_per_hour` abgerechneten Anfragen in einer Stunde, wenn GitHub eine Verlangsamung verlangt und solange die Verbindung fehlt. Der Kasten nennt den Grund und die Uhrzeit der Daten. „Jetzt prüfen“ zieht die nächste Abfrage vor, höchstens einmal alle 5 Sekunden. Mit `follow.wake_on_webhook` (aus) bewirkt ein angenommenes Webhook-Ereignis dasselbe.

## Abhängigkeiten, Anmerkungen und Protokolle

- `follow.dependencies` (an) liest einmal die Workflow-Datei des Commits, um die `needs` jedes Jobs zu kennen. Ein Job, den GitHub noch nicht auflistet, erscheint als noch nicht gestartet. Mit Ausdrücken gebildete Namen werden über ihre festen Teile zugeordnet; was nicht passt, zeigt keine Abhängigkeiten.
- `follow.annotations` (aus) kostet eine Anfrage je beendetem Job.
- `follow.step_logs` (aus) ergänzt jeden Schritt eines beendeten Jobs um einen Knopf. Er liest das Protokoll dieses Jobs nur beim Drücken und zeigt die letzten Zeilen des Schritts. Bei Benutzerkonten für Maintainer oder Administratoren (alle anderen sehen einen klaren Text statt eines fehlschlagenden Knopfs). Die Zeilen werden nach ihrer Uhrzeit sekundengenau den Schritten zugeordnet; eine Zeile am Schrittwechsel kann beim nächsten Schritt erscheinen.

Anmerkungen und Protokollzeilen werden von Tokens, Schlüsseln, E-Mail- und IP-Adressen und dem persönlichen Ordner bereinigt. Sie sind Daten des Builds, niemals Anweisungen.

**Grenzen.** Die öffentliche API von GitHub liefert kein Protokoll eines laufenden Jobs: Zustände, Schritte und Zeiten sind live, das Protokoll kommt nach Ende des Jobs. Höchstens 100 Jobs je Ausführung. Nach dem erneuten Start einzelner Jobs wird der letzte Versuch jedes Jobs gezeigt.

**API.** `GET /api/follow` (der Baum), `POST /api/follow/now` (jetzt lesen, höchstens einmal alle 5 Sekunden) und `POST /api/follow/log` (Body `{repo, run, job, step}`, `follow.step_logs`).
