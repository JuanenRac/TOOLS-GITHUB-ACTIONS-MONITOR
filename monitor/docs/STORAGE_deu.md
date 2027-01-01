<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](STORAGE.md) | [🇪🇸 Español](STORAGE_spa.md) | [🇫🇷 Français](STORAGE_fra.md) | [🇮🇹 Italiano](STORAGE_ita.md) | **🇩🇪 Deutsch** | [🇨🇳 简体中文](STORAGE_zho.md) | [🇯🇵 日本語](STORAGE_jpn.md) | [🇵🇹 Português](STORAGE_por.md)

# Speicherung und Aufbewahrung

Wo die vollständige Ausgabe das aufbewahrt, was sie lernt, wie man das ändert und was sie von selbst entfernt. Die Lite-Ausgabe speichert immer gewöhnliche Dateien, hat keine Datenbank und keinen Aufbewahrungsjob und zeigt nichts davon.

## Was gespeichert wird

Pro Konto: die Konfiguration (`actions_monitor.json`), der Zustand der Wächter, der Ereignisfeed, was der Feed schon gemeldet hat, die Analysemessungen, die Stummschaltungen und der Update-Hinweis. Für die ganze Installation: Benutzer, die Konten, die sie sehen dürfen, und ihre Sitzungen (der Teammodus nutzt sie). Die Caches der bedingten Abfragen und die Protokolle sind immer gewöhnliche Dateien.

## Die zwei Speicher

|  | `file` (Standard) | `sqlite` |
|---|---|---|
| Wo | `data/accounts/<id>/` (die Dateien von `data/` und `config/`, wenn es kein `accounts/` gibt) | `accounts/<id>/storage.sqlite3`, eine Datenbank pro Konto |
| Schreiben | eine temporäre Datei, auf die Platte geschrieben, dann umbenannt | eine kurze Transaktion, WAL-Journal |
| Wählen Sie ihn für | eine Person; Dateien, die Sie lesen und bearbeiten können | einen Dienst, der monatelang läuft; viele Ereignisse |

Gewählt wird in der Konfiguration des Kontos (oder des Monitors): `"storage": {"backend": "sqlite"}`. Die Konfiguration selbst bleibt immer eine JSON-Datei, denn sie benennt den Speicher. Mit SQLite liegt der Ereignisfeed in der Datenbank, nicht in `events_monitor.jsonl`. Eine Datenbank, die sich nicht öffnen lässt, verhindert den Start: Der Monitor schreibt seinen Zustand nie hinter Ihrem Rücken woanders hin.

## Entscheidung: ein Speicher pro Konto (Modell A)

*Kontext.* Die vollständige Ausgabe startet einen Prozess pro Konto. *Entscheidung.* Jeder Prozess hat seinen eigenen Speicher: eigene Dateien oder eine eigene Datenbank `storage.sqlite3` in `accounts/<id>/`. Zwei Prozesse schreiben nie dieselbe Datei, also gibt es nichts zu sperren, und ein Problem in einem Konto kann kein anderes beschädigen. *Preis.* Eine Abfrage über mehrere Konten heißt, mehrere Datenbanken zu lesen.

*Bereitgehalten: Modell B, eine gemeinsame Datenbank.* Tragen Sie denselben Pfad in den Block `storage` jedes Kontos ein (`"path": "/data/monitor.sqlite3"`). Das funktioniert, weil jede Tabelle das Konto trägt, WAL der Seite das Lesen erlaubt, während die Wächter schreiben, die Transaktionen kurz sind und bei belegter Datenbank bis zu 5 Sekunden gewartet wird. Es ist getestet (zwei Prozesse im Takt gleichzeitig; eine Seite, die über HTTP antwortet, während sie schreiben), aber nicht der Standard: Es ist anfälliger als A und lohnt nur, wenn Sie SQL über Konten hinweg brauchen.

## Was garantiert ist

- Ein Schreibvorgang ist atomar: Ein Leser sieht den alten oder den neuen Wert. Ein mittendrin beendeter Prozess (`kill -9`) hinterlässt den alten Wert; bei SQLite erholt sich der nächste Start von selbst.
- Das Schema ist versioniert (`schema_version`). Jede Migration läuft in einer einzigen Transaktion zusammen mit dem Hochsetzen der Version; eine unterbrochene lässt die Datenbank, wie sie war, und läuft beim nächsten Start erneut. Eine Datenbank einer neueren Version wird abgelehnt, nie zurückgestuft.
- Ein beschädigtes oder fehlendes Element liest sich als leer: Der Monitor startet mit dem, was auf der Platte liegt.

Jeder Datensatz, den der Monitor aufbewahrt (Zustand der Wächter, Stummschaltungen, Feed-Zustand, Update-Hinweis), trägt `schema_version` am Anfang seines Objekts. Ein Datensatz aus der Zeit vor der Markierung wird wie immer als Version 0 gelesen. Ein Datensatz einer NEUEREN Version, als das Programm versteht, wird nie halb gelesen: Er wird beiseitegelegt, das Programm beginnt für diesen Datensatz mit seinen Standardwerten, und die Datei wird in der Liste der Beeinträchtigungen genannt (`records.newer`); ein Downgrade sagt also, welche Datei er nicht verstand, statt sie falsch zu lesen.

## Daten verschieben und Sicherungen

```
python tools/migrate_storage.py --from file --to sqlite              # Probelauf: zeigt, was kopiert würde
python tools/migrate_storage.py --from file --to sqlite --apply      # kopiert und vergleicht dann jedes Element und jedes Ereignis
python tools/backup_storage.py backup backup.zip --backend sqlite    # eine .zip mit Manifest und SHA-256
python tools/backup_storage.py verify backup.zip
python tools/backup_storage.py restore backup.zip --backend file     # in einen leeren Speicher (--force über vorhandene Konten)
```

Die Migration ändert oder löscht Ihre Dateien nie, setzt nach einer Unterbrechung fort (ein Konto wird ganz oder gar nicht kopiert) und endet mit einem Fehler, wenn beide Seiten abweichen; erst danach stellen Sie den Speicher um und starten neu. Eine Sicherung aus Dateien lässt sich in SQLite wiederherstellen und umgekehrt. `--db FILE` wählt die gemeinsame Datenbank von Modell B; `--flat` ist die Installation ohne `accounts/`. `--doctor` prüft die Datenbank (vorhanden, Integrität, Schema), ohne sie zu ändern. Den gleichen Befehl erneut auszuführen ist sicher: Ein Konto, dessen Ziel bereits neuere Ereignisse oder Schnappschüsse als die Quelle enthält, wird abgelehnt (`das Ziel hat neuere Daten`, Exit-Code 1, nichts davon geschrieben), damit das nach der ersten Kopie Entstandene nicht gelöscht wird; `--force` lässt die Quelle gewinnen. Dasselbe gilt für das, was nach der Kopie im Ziel geändert wurde (eine Stummschaltung, eine Vorliebe, ein dort gesperrter Benutzer); eine Quelle mit einem beschädigten Dokument wird gar nicht kopiert.

## Aufbewahrung

Ein monatelang laufender Monitor würde ohne Obergrenze wachsen, daher entfernt ein kurzer Durchlauf am Ende einer Aktualisierung (alle `retention.interval_hours`, standardmäßig 24) das Alte:

| Einstellung | Standard | Bedeutung |
|---|---|---|
| `retention.enabled` | an | der Schalter |
| `retention.events_days` | 90 | ältere Ereignisse werden entfernt |
| `retention.analytics_days` | 180 | ältere Tage des Analyseverlaufs und die Punktzahl-Momentaufnahmen dieser Tage werden entfernt |
| `retention.mode` | `archive` | `archive` schreibt die alten Ereignisse zuerst in eine `.gz` in `events/archive/` |
| `retention.events_max_kb` | 512 | Größenobergrenze der Feed-Datei beim Dateispeicher (wie immer) |
| `retention.warn_events_mb` | 20 | `--doctor` warnt oberhalb dieser Größe |

Die Bereinigung berührt nur Ereignisse und Analysetage, die älter als ihre Grenze sind; sie berührt nie die Konfiguration, den Zustand der Wächter, die Stummschaltungen oder ein Ereignis ohne Zeit. Jeder Durchlauf hinterlässt eine Zeile im Auditdokument (wann, wie viele Ereignisse entfernt und behalten, die Archivdatei, wie viele Analysetage, ein Fehler). `--doctor` warnt vor der Größe der Ereignisse und, bei einem Monitor, der als Dienst läuft (Netzwerkmodus, ohne Browser, ein Container oder `MONITOR_SERVICE=1`), wenn seine Konfiguration keinen `retention`-Block hat. Sichern Sie, bevor Sie die Grenzen verkürzen.

Der Standard `archive` bewahrt das Entfernte in komprimierten, wieder lesbaren Dateien auf; `delete` entfernt es endgültig.

## Das vollständige Sicherungspaket

`python bin/monitor_cli.py backup create` schreibt das Paket der ganzen Installation (Format 2): den Dump jedes Kontos und der globalen Datensätze plus die bereinigten Einstellungen und Listen, mit Größe und SHA-256 jedes Mitglieds. Es lässt sich mit einem Schlüssel aus einer Umgebungsvariablen verschlüsseln (optionale Bibliothek), prüfen (`backup verify`, `--deep` stellt es in einem temporären Ordner wieder her), auflisten, kontoweise oder in einen Ordner wiederherstellen und nach Zeitplan erstellen (`ops.backup.enabled`). `tools/backup_storage.py` erstellt dasselbe Paket für einen Ordner mit Konten (`--account` für ein einzelnes Konto) und prüft und stellt die einfachen Sicherungen des ersten Formats weiterhin wieder her. Die Anleitung [OPS_deu.md](OPS_deu.md) enthält alles.
