# Roadmap

Was erschienen ist, was als Nächstes kommt und was nur eine Idee ist, in dieser Reihenfolge der Gewissheit. Es sind Richtungen, keine Zusagen; ein Issue oder ein Pull Request ist der beste Weg, eine voranzubringen.

## Wo der Monitor jetzt steht

Version 2.2.8. Die Lite-Ausgabe zeigt, was läuft und was fehlgeschlagen ist. Die vollständige Ausgabe fügt drei Wächter (CI, Collab und Security), eine Liste der Warnungen, mehrere Konten und ein Team mit Rollen, die Bewertung jedes Kontos, die Gesundheit jedes Repositorys und des Teams, geplante Berichte, ein Aktionsprotokoll, Benachrichtigungen (ntfy, Teams, E-Mail und Apprise), einen optionalen KI-Assistenten mit Voreinstellungen kompatibler Dienste, den Dienstmodus mit Docker und eine Seite für jede Bildschirmgröße vom Telefon bis 4K hinzu. Ab dieser Version sind die Releases signiert, und Plugins, externe CI-Quellen, Absicherungsprüfungen, Zusammenarbeits- und Flottenansichten, ein strikter Nur-Lese-Modus und ein Compliance-Bericht sind vorhanden, alles aus, bis Sie es einschalten.

## Geplant, in dieser Reihenfolge

Jede Version enthält nur echten Inhalt: Eine Version ohne echten Inhalt wird übersprungen und nie leer veröffentlicht. Nichts davon gilt als an echten Diensten bewiesen, außer die Anleitung sagt es.

Womit die optionalen Teile von 2.2.0 noch nicht erprobt sind (echte externe CI-Server, echte Organisationen, echte KI-Anbieter, Signaturen und Attestierungen über mehrere Releases), wird in den folgenden Versionen belegt oder korrigiert.

Die Workflows des Monitors selbst halten ein, was der Hygiene-Wächter von anderen verlangen wird: an einen Commit gebundene Actions, minimale Berechtigungen und ein Zeitlimit für jeden Job.

## Erledigt in 1.8.2 bis 2.2.8

### 2.2.8 - Weniger Schreiben, Stapel und Updates ohne Überraschungen

Der Monitor schreibt viel weniger auf die Festplatte. Ein Stapel von Workflows fragt vor dem Start nach und startet nie einen Build zweimal, ein mittendrin abgebrochenes Update lässt sich rückgängig machen, ein durchgesickertes Geheimnis wird nicht mehr gespeichert und ein Commit mit vielen Prüfungen gilt nicht mehr fälschlich als grün. Eine vom Anbieter abgeschnittene KI-Antwort wird jetzt gekennzeichnet, und der Verbindungstest hält die Budgets ein.

### 2.2.7 - Ein ruhiger Prozessor bei offener Seite

Der Monitor lastet keinen Prozessor mehr aus, solange die Seite offen ist: Jede Lektion, Warnung und Zeile des Fehlerbuchs wird einmal bereinigt statt bei jeder Antwort, und eine Aktualisierung des Feeds baut das Bild des CI-Wächters nur einmal. Was verborgen wird, bleibt gleich, und eine bearbeitete Lektion oder eine andere Sprache ist sofort zu sehen.

### 2.2.6 - Die eingebaute KI analysiert und berät

Die eingebaute KI kann jetzt jeden neuen echten roten Lauf selbst analysieren und zu den Funden der Wächter beraten, mit eigenen Grenzen, einer Prüfung der zitierten Zeile und Ihrer Bewertung jeder Antwort. Beides ist standardmäßig aus und verwirft oder ändert nie etwas. Über MCP braucht ai_explain jetzt --allow-ai. Außerdem behoben: der Anthropic-Anbieter mit den aktuellen Modellen, der freie Chat liest wieder mit seinen Werkzeugen, mehr Geheimnisse werden vor dem Versand verborgen, Jobs ohne Runner und geschlossene Alarme, die rot blieben.

### 2.2.5 - Weniger Fehlalarme und ehrliche Anzeigen

Korrekturen aus dem täglichen Gebrauch der 2.2.4. Ein von GitHub verlorener wartender Lauf gilt nicht mehr als hängend, und einer, der sich nicht abbrechen lässt, kann beiseitegelegt werden; Releases von Website-Repositorys und Repositorys mit abgeschalteten Actions werden nicht mehr gemeldet; die Aktionskarte liest den Standardzweig des Remotes statt eines lokalen Klons; die Zusammenfassung für KI-Werkzeuge trennt echte Fehlschläge vom Rest, und eine unterbrochene Verbindung zählt nicht als Fehler des Monitors. Neu, wenn Sie möchten: Repositorys aus der Hygienekarte ausnehmen und Warnungen nach Repository-Namen filtern.

### 2.2.4 - Korrekturen an Linter, Datenschutz und ehrlichen Anzeigen

Sicherheits- und Ehrlichkeitskorrekturen nach 2.2.3. Wer den Workflow-Linter von 2.2.3 unter Windows nutzt, sollte aktualisieren: externe Prüfprogramme konnten aus dem untersuchten Ordner mit Ihren Zugangsdaten gestartet werden. Außerdem folgt der Linter keinem Link aus dem Ordner hinaus, Betrachter erfahren keine privaten Repositorys, ein Besucher hinter einem Proxy kann nicht alle Verbindungen belegen, und nie Gelesenes erscheint nicht mehr sauber oder grün. Geändertes Verhalten: strengere Urteile (unknown statt clear), manche regulären Ausdrücke werden abgelehnt, Sicherungen enthalten keine gekoppelten Geräte mehr (neu koppeln) und neue Standardwerte für nie Gesetztes (Aktualisierung 120 s, ruhige Repositorys 1200 s, 8 Worker, mindestens 1500 Anfragen).

### 2.2.3 - Alles seit 2.2.1: ein Workflow-Linter, Läufe live und sicherere Voreinstellungen

Alles, was seit 2.2.1 gebaut wurde (2.2.2 inklusive). Ein Workflow-Linter mit über 100 optionalen Regeln, der Ihre Workflows sicher liest (Angriffspfade, festgesetzte Actions und Image-Digests, OIDC-Identitäten, eine Lockdatei, eigene Regeln, Baseline und Richtlinie als Code), laufende Läufe live verfolgt, gekoppelte Telefone, die standardmäßig nur lesen, sichereren Fernzugriff mit Expositionsurteil, Betrachter, die nie private Repositorys sehen, eine strenge Skript-Richtlinie für die Seite, für das Neue umgeschriebene KI-Skills, einen Aktualisierer, der nichts Unsigniertes installiert, wenn man es nicht verlangt, Release-Entwürfe, die erst bei prüfbaren Signaturen veröffentlicht werden, und weit weniger Fehlalarme und Neustarts. Zu beachten: Mit nur einem Benutzer verlangt das Freigeben eines KI-Vorschlags, dass ai.actions.second_person auf same_user_again steht.

### 2.2.1 - Korrekturen nach einer Prüfung von 2.2.0 und ihrem Einsatz

Version 2.2.1 bringt keine neue Funktion. Was nicht geprüft wurde, erscheint nicht mehr als in Ordnung, es gibt viel weniger Fehlalarme (langsame Workflows, bereits geschlossene Sicherheitswarnungen, Tags, reine Informationszeilen), und Team-Freigaben, Zugriffsverlauf, Aktualisierer, Plugins, strikter Nur-Lese-Modus und Aktionsprotokoll sind gehärtet. Details stehen im Änderungsprotokoll.

### 2.2.0 - Signierte Releases, optionale Teile für größere Umgebungen und eine Seite, die besser aufs Telefon passt

Version 2.2.0 bringt alles zusammen, was für 2.1.9 und 2.2.0 geplant war. Die Releases sind signiert und der Updater prüft die Signatur; ein Fenster meldet neue Versionen; jedes Release hat zwei Stücklisten und Bescheinigungen. Alles aus, bis Sie es einschalten: signierte Plugins und Geheimnisspeicher, KI-Vorschläge, über die Menschen entscheiden, externe CI-Quellen nur lesend, Absicherungsprüfungen, Zusammenarbeit mit bestätigten Aktionen, Flottenansichten und APIs, ein strikter Nur-Lese-Modus und eine Netzwerkrichtlinie, Compliance-Bericht, Aufbewahrung mit Sperre und ein signiertes Aktionsprotokoll. Ein Repository wird nach Quelle, Eigentümer und Name unterschieden, die Einstellungsgruppen stehen als Liste links und die Seite funktioniert wieder auf einem quer gehaltenen Telefon. Außerdem speichert es, wenn Sie es einschalten, einen Verlauf der Downloads und Zugriffe auf Ihrem Rechner, und Über hat einen freiwilligen, öffentlichen Link, um zu sagen, dass Sie ihn nutzen.

### 2.1.8 - Überprüfung von 2.1.7: ehrliche Wächter, funktionierende Freigaben von KI-Vorschlägen, strengerer Netzzugriff, Proxy-Tunnel und ein sichereres Release-Image

Version 2.1.8 bringt keine neue Funktion: Sie korrigiert, was eine Überprüfung von 2.1.7 gefunden hat. Der CI-Wächter ist nicht mehr grün, wenn die Liste der Läufe einen Workflow verbergen kann; das Freigeben oder Ablehnen eines KI-Vorschlags funktioniert; ein gesperrtes Gerät verliert seine offenen Datenströme; Verbindungen haben ein Zeit- und ein Anzahllimit; der Proxy-Tunnel funktioniert; das Zurückgehen läuft nicht mehr über eine laufende Aktualisierung hinweg; das Container-Image wird nur noch von einem Tag veröffentlicht; und die Bildschirme, der Kiosk, die Befehlszeile und die Dokumentation sagen, was das Programm tut.

### 2.1.7 - Bildschirme und Kioske auf dem neuesten Stand, eine Telefonansicht, Echtzeit-Zustellung und Wiederherstellung, Skalierung und Beobachtbarkeit, ehrliche Wächter und eine Release-Kette mit unveränderlichen Releases

Version 2.1.7 fasst alles zusammen, was für 2.1.6 und 2.1.7 geplant war. Nach Themen: Bildschirme und Kioske (Neuladen bei neuer Version, Flottenbildschirm, Dichte, Palette, Kontrast, Overscan, Drucken und Speichern eines Berichts); Telefon und PWA (als App installieren, kompakte Ansicht, Kopplung per QR, Palette und Tastenkürzel); Echtzeit und Wiederherstellung (Webhook-Warteschlange, WebSocket ohne öffentliche Adresse, GitHub-Status, Herzschlag); Skalierung und Beobachtbarkeit (Histogramme, Kontingent je Bucket, OpenTelemetry, Arbeitsbereiche, Kosten und CO2); Kommandozeile und KI (Formate, watch, doctor, Vorschläge mit Freigabe, Alarmverlauf); die Wächter mit ehrlichen Lesungen und ohne falsche Befunde; und die Release-Kette (unveränderliche Releases, ein zizmor-Job, ein Updater mit Kopien und Protokoll).

### 2.1.5 - Eine vollständige Konfiguration, Aufzeichnungen und Caches, die sich nicht täuschen lassen, ein Assistent mit festen Fragen, eine Lese-API mit Vertrag und ein reichhaltigerer Tagestrend

Die Beispieldatei enthält jede Einstellung und der Reiter Einstellungen zeigt für alle einen Standardwert; die Konfigurationsdatei wird beim Start des Monitors geprüft. Jede Aufzeichnung des Monitors trägt die Version ihres Schemas und nach einem Neustart zeigt die Seite sofort das letzte Bild. Die Wächter haben eine Zeitobergrenze, das Zugriffsprotokoll wird unter der Sperre des Betriebssystems geschrieben, der Cache der bedingten Abfragen gehört dem Zugang, der gelesen hat, und eine leer zurückkommende Liste wird nie geglaubt. Optionale Schalter betrachten die noch laufenden Läufe, beurteilen das Webhook-Repository Repository für Repository und erlauben es, einen Monitor unter einem systemd-Benutzerdienst von der Seite aus zu aktualisieren. Die Aktualisierung zeigt ihren Fortschritt als Ereignisse und wird von Anfang bis Ende getestet. Der Assistent bekommt eine eigene Anleitung, feste Fragen nur zum Lesen, einen nachweisbaren netzlosen Modus und die Herkunft der Zahlen eines Modells; die Lese-API hat ein vollständiges OpenAPI-Dokument, eine Vertragssuite und einen Versions-Header. Der Tagestrend hat mehr Zahlen, Versionsmarken, Schwellen und eine Kopie als Bild, und jedes Signal der Wächter-Felder hat seine eigene Karte.

### 2.1.3 - Hilfe an jeder Einstellung, ein Reiter für Gestern vs. heute, ein schwerer zu missbrauchendes Menü Aktualisierungen und Panels, die sich nicht mehr überdecken

Der Reiter Einstellungen zeigt an jeder Einstellung einen Tooltip mit ihrer Wirkung, ihrem Bereich oder ihren Werten, ihrem Standard und dem, was ein Schalter beim Ein- und Ausschalten tut. Gestern vs. heute hat einen eigenen Menüeintrag. Das Menü Aktualisierungen pausiert nach einer Serie fehlgeschlagener Versuche, sagt, warum eine Aktualisierung blockiert ist, und liest seine Fortschrittsdatei nur, wenn sie eine einfache kleine Datei ist; der Workflow-Linter schneidet feindliche Dateien ab, die Anleitungen werden auf gleiche Struktur in den acht Sprachen geprüft, und die Klappfelder der Sentinel-Reiter überdecken sich nicht mehr.

### 2.1.2 - Der Monitor aktualisiert sich über ein Menü, vergleicht einen Zeitraum mit dem davor, und aufgeklappte Panels reichen bis nach unten

Das Menü Updates (Komplett-Ausgabe) zeigt die installierte Version und die veröffentlichten mit ihren Hinweisen, spielt ein Update mit vorheriger Kopie, Prüfung des ZIPs gegen SHA256SUMS, Migration der Konfiguration und Neustart ein und geht mit einem Klick zurück, wenn die neue Version nicht startet; der eigenständige Updater bleibt der Weg zurück. Der Vergleich stellt einen Zeitraum neben den davor, mit ehrlichen Zuständen, wenn eine Zahl sich nicht sagen lässt, einem Bericht, was sich geändert hat, einer Route, einem Befehl, einem Abschnitt des Tabs Diagramme und einem optionalen Abschnitt des geplanten Berichts. Dateien, in die mehrere Prozesse schreiben, nutzen die Sperre des Betriebssystems, das aufgeklappte Panel eines Sentinel-Tabs reicht bis zum unteren Rand seines Kastens, der Start des Monitors aus dem Updater öffnet kein Konsolenfenster mehr für jeden git- und gh-Aufruf, und das Architekturbild zeigt, was der Monitor geworden ist.

### 2.1.1 - Zwei neue Wächter, einer für die Lieferkette und einer für die Auslieferung, und ein strengeres Release-Gate

Zwei neue Wächter, standardmäßig aus und nur in der Complete-Edition, lesen, was ein Repository baut und was es ausliefert, ohne etwas in GitHub zu schreiben: Der Lieferketten-Wächter prüft die Workflow-Dateien auf nicht festgelegte Actions, bewegliche Branches und zu weite oder fehlende Berechtigungen, der Auslieferungs-Wächter vergleicht Releases, Tags, das Changelog, die Versionsdateien und die festgelegten Versionen. Der Doctor zeigt einen eingehenden Webhook ohne Geheimnis nun in Rot, die Webhook-Abdeckung bleibt bei zurückgestellter Uhr nicht mehr live, und das Release-Gate vergleicht den Inhalt jeder Datei des Zips mit dem Commit, akzeptiert einen vollständigen grünen Lauf nach der von unittest genannten Zahl und kann den Fortschritt seiner Suiten anzeigen.

### 2.1.0 - Wandbildschirme mit Design, Logo und Wechselmodus, eine wiederherstellbare Sicherung und ein Updater

Die Wandbildschirme tragen das Design des Produkts und können das Logo der Organisation zeigen; ein Fenster kann durch die drei Bildschirme wechseln und zu einem neuen Rot springen; die Übersicht zeigt die Karte der Flotte nach Gruppen; ein fehlgeschlagenes Dependabot-Update ist eine eigene Warnung; und jede Ereignisart hat ihren Ton auch auf diesem Rechner. Die Installation lässt sich ganz kopieren, prüfen und wiederherstellen, auf Wunsch nach Zeitplan, der Doctor prüft den Betrieb mit Exit-Codes, die sich nicht ändern, und eine Bereinigung kann auf Anforderung laufen. Der Updater bringt eine Installation auf jede veröffentlichte Version, kopiert sie vorher und geht zurück, wenn etwas schiefgeht. Das Freigabe-Tor nennt die fehlgeschlagenen Tests und akzeptiert einen schon gesehenen grünen Lauf, die Statusetiketten der Detailbereiche bleiben in einer Zeile, die Links der Seite werden durch Lesen der Adresse geprüft, und die Container-Anleitung sagt, wie die erste Sitzung geöffnet wird.

### 2.0.9 - Eine sicherere unabhängige Prüfung, Menüs mit Gruppen, ein Ton für jede Ereignisart und schreibgeschützte Chat-Befehle

Die unabhängige Prüfung hat den Monitor gehärtet: Das Zugriffstoken reist standardmäßig nicht mehr in der Adresse, eine Stummschaltung per Muster schaltet nichts mehr stumm, was kein Workflow ist, der Textreiniger erfasst mehr Formen eines echten Logs, ein Header mit einem Geheimnis folgt nie einer Weiterleitung, eine Webhook-Zustellung wird geprüft und kann nicht wiederholt werden, und ein Anbieter im Internet oder an einer privaten Adresse braucht seinen eigenen Schalter. Das Menü links hat Gruppen mit Titel, jede Ereignisart hat ihren eigenen Ton, schreibgeschützte Befehle antworten in Slack und Discord (standardmäßig aus), die Wandbildschirme folgen der Sprache der Hauptseite, und die integrierte KI hat ein einziges Budget, das auch die aktive Benachrichtigung zählt. Das Aktionsprotokoll kann zur Bedingung der Aktionen gemacht werden und behält eine wählbare Zahl rotierter Dateien, ein Zyklus zählt einmal für alle Stufen des Sentinels, und ein Workflow für die Prüfung des Container-Images mit den dabei gefundenen Fehlern im Container gehört zur Version.

### 2.0.8 - Ein sichereres Webhook-Geheimnis, Check-Runs und eine Anleitung zum Einrichten des Webhooks (die abschließende Version der vierten Phase)

Das gemeinsame Geheimnis des eingehenden Webhooks reist nur in der Umgebung (oder in einer Datei, die die Einstellung nennt), der Webhook nimmt auch Check-Run-Ereignisse an, die Live-Ansicht sagt, wie viel der Zeit die Ereignisse abdecken, und eine Anleitung in acht Sprachen (`docs/WEBHOOK.md`) richtet den Webhook in GitHub Schritt für Schritt ein. Die Studien echter Konten fügen drei Zeilen hinzu: ein Workflow, dessen Datei gelöscht wurde, ist keiner, den man aktivieren kann, ein Fork, der nie gepusht wurde, ist nicht kürzlich gepusht, und der Runner `codspeed` wird als kostenpflichtiger Drittanbieter-Runner erkannt. Die Dokumente sagen nicht mehr, dass macOS im CI läuft. Es ist die Version, die die vierte Phase abschließt: eine Stabilisierungsversion vor der Prüfung.

### 2.0.7 - Eine Lese-API für Clients, das Original-Repository jedes Forks und von Hand abgeschaltete Workflows

Eine Lese-API unter `/api/v1/` für Clients (`me`, `repos` und `openapi`, standardmäßig aus, mit eingefrorenem Vertrag); eine optionale Verfolgung des Original-Repositorys jedes Forks (`upstream.enabled`, standardmäßig aus, mit einem Anfragelimit pro Stunde); und ein Workflow, den der Eigentümer von Hand abgeschaltet hat, ist kein Rot mehr, sondern wird getrennt ausgewiesen (`ci.disabled_apart`).

### 2.0.6 - Drei Wandbildschirme, gezeichnet und standardmäßig aus

Die drei Wandbildschirme sind gezeichnet: Übersicht (Bewertung, Flottenlampen, Diagramme, Heatmap, Runner und das Kontingent), Jetzt (laufende Läufe, Warteschlange, Freigaben, jüngste Fehler und eine Live-Linie) und Wächter (eine Karte je Wächter mit animiertem Radar). Die Seite zeichnet jedes Diagramm selbst, ein neuer Fehler blinkt einmal und beruhigt sich, nichts bewegt sich für wen weniger Bewegung wünscht, alles verschiebt sich jede Minute leicht gegen Einbrennen, die Seite kann nachts abdunkeln, ein Fenster kann durch die drei Seiten rotieren, und ein Browsertest prüft sie in 1080p, 4K und gedreht in den acht Sprachen. Die Bildschirme sind standardmäßig aus (`screens.enabled`), und README und Bildschirmanleitung zeigen sie jetzt.

### 2.0.5 - Weniger falsche Rotmeldungen, ruhende Repositories und Fragen, die im Vollbild sichtbar sind

Ein Rot zählt jetzt nach der Herkunft des Ereignisses: die Workflows, die GitHub für sich selbst anlegt (`dynamic/`), sind weder rotes CI noch Dateien, die Suche nach einem verborgenen Workflow folgt derselben Herkunftsregel, tagelang wartende Läufe werden als Geisterwarteschlange erkannt (standardmäßig 7 Tage), und ein Rot, um das sich niemand kümmert, altert nach 30 Tagen und wird inaktiv; ruhende und inaktive Repositories sind ein eigener Zustand, weder grün noch rot; Forks gehen nur dann in Hygiene, Lint und Bewertung ein, wenn sie in den letzten 90 Tagen eine eigene CI hatten; der Schutz des Standardbranches wird standardmäßig nach dem Geltenden aus allen öffentlichen Quellen beurteilt; und die fünf Bestätigungen der Seite nutzen einen Dialog der Seite, der auch im Vollbild sichtbar ist.

### 2.0.4 - Ein Modell für jede Aufgabe, eigenständige Menüs und eine Hilfe, die das richtige Thema öffnet

Die KI des Monitors kann für jede Art von Aufgabe ein Modell, eine Kette von Ersatzmodellen bei Ausfall des Hauptmodells und ein Budget je Modell nutzen, alles aus, bis es in den Einstellungen steht; Alarme, Berichte und Lektionen sind drei eigenständige Menüeinträge, jeweils mit eigenem Panel, eigener Anzeige, eigenem Hilfethema und eigener Adresse; der Tab Verlauf hält einen einzigen Zähler, statt bei jeder Aktualisierung Kopien anzuhäufen; die Schaltfläche „Hilfe zu diesem Tab“ öffnet in jedem Tab das Thema des geöffneten Tabs; und die Browsertests werden sauber übersprungen, wenn der Werkzeugordner fehlt.

### 2.0.3 - Große Konten, weniger falsche Rotmeldungen, Linting ohne Klone und sichereres Speichern

Eine Flottenansicht, seitenweise Listen, ein Anfragebudget und eine ehrliche Abdeckung der Laufliste für Konten mit Hunderten Repositories; ein Rot zählt nur, wenn das Repository selbst es verursacht hat, und Läufe, die auf eine Freigabe warten, aufgegebene Workflows, Workflows, die nur auf Issues reagieren, die Merge-Queue und Wartungsbranches erhalten jeweils den richtigen Platz; der Workflow-Linter und die Oberflächenprüfungen arbeiten über die API oder einen Teilklon ohne Klonen; die Modelle des KI-Anbieters werden gelesen und geprüft, und jeder Link der Seite läuft durch den Adressfilter; die Sperren und das Aktionsprotokoll sind unter Windows sicherer, und das Punktebuch wird nie überschrieben; Wandbildschirme für einen Monitor oder Fernseher, standardmäßig aus; die Tests des Repositorys laufen vorerst nicht mehr auf macOS.

### 2.0.2 - Sicherere Protokolle, saubererer KI-Text und eine gerechtere Bewertung

Alles, was eine KI lesen kann, läuft durch einen Bereiniger, der mehr Formen eines Geheimnisses kennt, der integrierte Assistent behält seinen Schlüssel und folgt keinen Weiterleitungen und Proxys mehr, das Aktionsprotokoll ist eine Kette in einer Datei je Konto und für einen Betrachter nicht lesbar, das Image und die Prozesse der Konten tragen keine Geheimnisse mehr, die Bewertung bestraft einen nie behobenen Fehler und zählt eine unlesbare Quelle nicht mehr als sauber, dazu eine lange Liste von Korrekturen bei Speicher, Sicherungen, Migration, Terminalansichten und Starter.

### 2.0.1 - Paketierung und ein fehlender Schlüssel

Das veröffentlichte Zip enthält jetzt die Datei mit den KI-Voreinstellungen und jede andere Datendatei des Pakets, und das Release-Gate schlägt fehl, wenn eine im Zip fehlt; die Seite aller Konten zeigt keinen unübersetzten Statusschlüssel mehr, und ein Test prüft, dass jeder von der Seite verwendete Schlüssel in den acht Katalogen existiert.

### 2.0.0 - Reife

Die lesende API und die öffentlichen Schnittstellen sind eingefroren: eine Vertragsdatei mit den Schlüsseln und Typen jedes lesenden Endpunkts und den Fehlercodes, eine Testsuite und ein Werkzeug, die sie gegen jeden laufenden Monitor prüfen, ein Test, der die Felder einer Meldung und die Methoden eines Wächters und eines Speichers festlegt, und je eine Anleitung für jeden Einsatz (Lite, eine Person, Dienst, Team) und für die Clients der API, in acht Sprachen. Die Versionen 1.9.6 bis 1.9.9 hatten nach den Abschlussprüfungen nichts Echtes mehr hinzuzufügen und wurden übersprungen.

### 1.9.5 - Strom der Live-Ereignisse

Ein Strom der Live-Ereignisse des eingehenden Webhooks für Clients und Wandbildschirme, die nicht abfragen können; standardmäßig aus, nur lesend, mit Zuhörergrenze und Zeitlimit je Zuhörer.

### 1.9.4 - KI-Voreinstellungen

Eine Tabelle mit zwölf gehosteten Diensten und sechs lokalen Servern, die ein dem Monitor bekanntes Protokoll sprechen, eine Auswahl in den KI-Einstellungen, die Adresse, den Namen der Schlüsselvariable und ein Beispielmodell ausfüllt, lokale Server, die ohne Schlüssel arbeiten, und die in der öffentlichen Dokumentation gelesenen Adressen der wichtigsten Dienste.

### 1.9.3 - Geplante Berichte und Prüfprotokoll

Berichtsvorlagen in HTML und Markdown (PDF optional) mit Bewertung, wichtigsten Alarmen und Änderungen, ein Planer und ein nur anhängendes Prüfprotokoll, wer was wann getan hat, ohne jedes Geheimnis darin. Optional, im selben Release: eine Ansicht „Release bereit / blockiert“ mit dem letzten grünen Commit jedes Repositorys.

### 1.9.2 - Gesundheit von Repository und Team

Eine Gesundheitsansicht je Repository (CI, Issues und Pull Requests, Sicherheit, Release-Bereitschaft, Aktivität) und eine fürs Team mit Rangliste, Summen und Filtern; Seiten für beide mit Direktlinks für Wandbildschirme. Optional, im selben Release: ein Panel nächtlicher Benchmarks gegen ein Budget (Median gegen eine Basislinie je Maschinenklasse) und ein Panel mit Software-Stücklisten und Attestierungen jedes Releases.

### 1.9.1 - Sicherheitswächter

Der dritte Wächter: Dependabot, Code-Scanning, Secret-Scanning, Branch-Schutz, Workflow-Berechtigungen und Code-Besitzer, mit Regeln je Signalart, demselben Filter im Reiter Alarme und einem Abzug in der Bewertung für offene kritische Alarme. Optional, im selben Release: Workflow-Hygiene (Actions, die nicht an einen Commit gebunden sind, Jobs ohne Zeitlimit, Workflows ohne Berechtigungen oder ohne Nebenläufigkeitsregel, gefährliche Nutzung von pull_request_target), aufgebaut auf dem Workflow-Prüfer, den das Projekt schon hat.

### 1.9.0 - Eine Bewertung

Metrik-Sammler je Konto und je Wächter (Erfolgsquote, Dauer, Zeit bis zur Behebung, Durchsatz), eine Bewertungs-Engine mit änderbaren Schwellen, ein Trend gegenüber dem Vorzeitraum, im Speicher abgelegte Momentaufnahmen, ein Bewertungs-Widget mit Sparkline, Alarme bei sinkender Bewertung und ein Kommandozeilen-Verb, das sie ausgibt.

### 1.8.4 - Stabilisierung

Keine großen Funktionen. Isolation zwischen Konten, die Seite, der Speicher, Anmeldung und Rollen, Benachrichtigungen, ein GitHub, das zeitweise ausfällt, der Start nach einer unterbrochenen Migration, die Wiederherstellung nach einem Abbruch, ein erweiterter Doctor, die Stellen, die auf GitHub schreiben, Protokolle ohne Token, eine Sicherheits-Checkliste für den Teammodus und Dokumente, die zum Verhalten passen. Die Serie läuft nur bei Bedarf bis 1.8.9 weiter.

### 1.8.3 - Benachrichtigungen je Benutzer

Einstellungen je Benutzer (Kanal, Wächter, niedrigste Stufe), ein Verteiler, der anhand von Einstellungen und Rollen entscheidet, wer benachrichtigt wird, Kanäle als einfache Plug-ins und Zusammenfassungen der noch ungelesenen Alarme. Außerdem: ein Bericht über die Wartezeit der Jobs in der Warteschlange je Runner, und ein wegen der beobachteten Pfade übersprungener Job wird getrennt von einem roten Job angezeigt.

### 1.8.2 - Offizielles Docker-Image und Dienstmodus

Ein mehrstufiges Image mit unprivilegiertem Benutzer, Volumes für Daten und Konfiguration, dokumentierte Umgebungsvariablen, ein Compose-Beispiel mit optionalem Reverse-Proxy und TLS, eine systemd-Unit für die klassische Installation und eine tiefe Gesundheitsprüfung, die fehlschlägt, wenn der Supervisor oder der Zyklus eines Kontos hängt. Ein Zugangsdatum, das GitHub widerruft oder ablaufen lässt, markiert nur dieses Konto als blind, löst einen kritischen Systemalarm aus und lässt sich ersetzen, ohne den Supervisor neu zu starten. Sicherung, Aktualisierung und erster Start als Dienst sind dokumentiert; die Seite sagt, ob sie auf diesem Rechner, im Netzwerk oder hinter einem Proxy lauscht; die Kommandozeile arbeitet gegen einen entfernten Monitor. Die Lite-Ausgabe bleibt lokal.

## Erledigt in 1.8.0

Alles Folgende wurde in der Reihe 1.8 ausgeliefert und ist getestet; nichts gilt als an echten Diensten bewiesen.

- Eine neue Ordnerstruktur (das Paket in `src/`, die Seite, die Beispiele und die Sprachen in `assets/`) mit einem Migrationswerkzeug, das eine alte flache Installation verschiebt, ohne etwas zu löschen.
- Eine Speicherschicht hinter einer einzigen Schnittstelle, mit dem Datei-Backend, das den Aufbau von `accounts/<id>/` beibehält, atomaren Schreibvorgängen und Sicherungen, die jedes Backend wiederherstellen kann.
- Ein optionales SQLite-Backend (standardmäßig aus), eine Datenbank je Konto, versionierte Migrationen, eine einstellbare Wartezeit und Werkzeuge, um den Zustand zwischen Datei-Backend und SQLite in beide Richtungen zu verschieben, zuerst mit einem Probelauf.
- Die Änderungshistorie ist bis 1.0.0 in den acht Sprachen übersetzt, und ein Test hält sie vollständig.
- Aufbewahrung und Rotation der Historie (Ereignisse und Analysen für eine Anzahl von Tagen, löschen oder archivieren, eine Prüfzeile je Durchlauf, eine Größenwarnung im Doctor; Zustand der Wächter und Konfiguration werden nie angefasst).
- Netzwerkmodus: Die Sperrbremse greift wieder, bevor das Token angesehen wird, ein deklarierter Reverse-Proxy gilt nie als dieser Rechner, entfernte Lesezugriffe auf die Einstellungen sind auf das begrenzt, was ein entfernter Client ändern darf, und die Bereitstellungsanleitung enthält das vollständige Rezept.
- Der KI-Feed wird Feld für Feld bereinigt, nur GitHub-Adressen geschlossener Formen passieren, und der Hook liefert keinen Log-Text, nur Repository, Workflow, Ergebnis und Link.
- Identitätsabfragen gehören immer dem Benutzer, ein Lesezugriff wird anhand einer Weißliste beurteilt, und die Token-Datei des zweiten Kontos bleibt im Kontenordner.
- Ein Rauchtest der Seite in einem echten Browser färbt die CI rot, wenn ein Reiter kaputt geht oder eine Funktion doppelt definiert ist.
- Eine einzeilige Fußleiste, die nur sagt, was die Felder oben nicht sagen, eine Zusammenfassung für die KI-Werkzeuge und ein Protokoll, die mit dem laufenden Monitor übereinstimmen, eine Seite, die anzeigt, wenn sie dem Monitor hinterherhinkt, und ein Ton, der sich mit einem Klick freischalten lässt und ein Neuladen übersteht.
- Ein optionales Lesen ruhiger Repositories über GraphQL (standardmäßig aus) mit eigener Abrechnung.
- Die aktive Benachrichtigung einer externen KI (standardmäßig aus, eine erste Bestätigung je Anbieter, nur die geschwärzten Felder einer geschlossenen Liste, eine Obergrenze für Aufrufe und Kosten pro Stunde, der Schlüssel über den Namen einer Variablen, und die KI führt nie eine Aktion aus).
- Die Terminal-Anwendung bearbeitet Listen und Zuordnungen.
- Teammodus (standardmäßig aus): Benutzer, Rollen (admin, maintainer, viewer) und Sitzungen im Speicher, eine Anmeldeseite, ein Bearer-Token für Clients, die kein Browser sind, stabile JSON-Fehler und eine Wiederherstellung eines Administrators über die Konsole dieses Rechners. Der Einzelmodus funktioniert weiter ohne Anmeldung, und die Lite-Ausgabe hat nie eine.
- Eine lebendigere Seite: animierte Symbole, Statuslämpchen, deren Bewegung ihrem Zustand folgt, Reaktionen auf Überfahren, Fokus und Klick; alles aus bei reduzierter Bewegung und schlank in der Lite-Ausgabe.

## Erledigt in 1.7.9

### Behoben

## Erledigt in 1.7.8

### Hinzugefügt

## Erledigt in 1.7.7

### Hinzugefügt

## Erledigt in 1.7.6

Die Verbindung zwischen Monitor und KI-Werkzeug: Der Feed stimmt immer mit der Seite überein, jede Warnung sagt, warum sie rot ist, ein Stream und drei MCP-Werkzeuge schieben die Neuigkeiten nach, ein Befehl installiert das Gate-Skript, die Leiste zeigt, ob eine KI verbunden ist, und jede Zustandsdatei gehört nur ihrem Besitzer.

## Erledigt in 1.7.5

Die Befehlszeile nimmt das Zugriffstoken unter seinem eigenen Namen, der Netzwerkmodus ist standardmäßig sicherer (die Adresse des Rechners wird vor dem Netz verborgen, die alte Adresse ?access= lässt sich abschalten, Benachrichtigungsziele im lokalen Netz werden abgelehnt, Warnung vor einfachem HTTP), Zeiten für Menschen nutzen Ihre eigene Zeitzone, ein Alarm lässt sich bis zur Änderung des Elements stummschalten, und falsche Zählungen und Prüfungen sind korrigiert.

## Erledigt in 1.7.4

Eine Leiste am Fuß der Seite mit dem wichtigsten Hinweis (und einem Fenster mit allen), der Verbindung, dem Kontingent, der letzten Lesung, dem Modus, der Adresse und der Uhr; ein Vollbild-Knopf; Tabellen für Repositories und Verlauf, die nach einer oder mehreren Spalten sortieren, mit den Spalten Ihrer Wahl; `bin/monitor_cli.py`, die Befehlszeile als Client des laufenden Monitors (`status`, `health`, `alerts`, `accounts`, `live`, `doctor`) mit `--json` und stabilen Exit-Codes samt Anleitung in acht Sprachen; die auf Reihenfolge geprüften Änderungsprotokolle, die README des Pakets ohne Verlauf darin und neu gezeichnete Bilder.

## Erledigt in 1.7.3

Ein zweiter Wächter für Issues und Pull Requests (Collab, standardmäßig aus, nur lesend, mit eigener Uhr), ein Reiter Alarme mit den Alarmen aller Wächter und Filter nach Herkunft und Stufe, lokale Stummschaltungen, die von selbst enden (ein Alarm, eine Regel oder ein Wächter; `alerts.mute_hours`), das Label, das ein Element ignorieren lässt, `GET /api/alerts` und `GET /api/events`, eine Checkliste für die Live-Ansicht, eine Anleitung zum Collab-Wächter in acht Sprachen und neu gezeichnete Bilder.

## Erledigt in 1.7.2

Die Kopfzeile mit ihren Zahlen in einer lesbaren Reihenfolge und in einem Raster, das der Breite folgt; die Schnellsteuerung (nur heiße, Geschwindigkeit, Gesundheit der Ökosysteme) fest oben rechts; Einstellungen, Hilfe und Info nur in der Seitenleiste; der Hinweis auf eine neue Version nicht mehr in der Kopfzeile; und die Tests, die keine Dateien mehr neben dem Code hinterlassen.

## Erledigt in 1.7.1

Eine Seite mit Seitenleiste (das Logo, die Kontoauswahl, die Bereiche in einklappbaren Gruppen, die Hilfe) und sechzehn Designs zusätzlich zu automatisch, hell und dunkel, die des Studios des Alarmsystems; und der CI-Wächter hinter einem Vertrag (`BaseSentinel`, `Alert`, `SentinelRegistry`, `SentinelCI`), damit weitere Wächter hinzukommen können, ohne dass der Monitor wissen muss, was jeder tut. Was angezeigt und entschieden wird, ändert sich nicht.

## Erledigt in 1.7.0

Mehrere Konten in der kompletten Ausgabe, jedes ein eigener Monitor unter einem Supervisor (`accounts/<id>/`, `--accounts`, `--account`, `--migrate-accounts`), die API der Konten, ein Webhook für alle, die Seite mit Auswahl und den Karten aller Konten, die Ansichten per Adresse (`?view=` und `?chrome=0`) und die Live-Ansicht mit dem Zustand des Webhook-Empfängers. Die Lite-Ausgabe bleibt unverändert.

## Erledigt in 1.6.8

Der HTTPS-Proxy aus 1.6.7 wird gegen einen echten Proxy auf Port 443 geprüft (`tools/manual_check_live.py proxy` und Tests, die einen Client über TLS, einen Reverse-Proxy und den Monitor durchlaufen), die Bilder sind neu aufgenommen mit zwei neuen zum Netzwerkmodus, und die Änderungshistorie ist in den anderen sieben Sprachen bis 1.6.3 übersetzt.

## Erledigt in 1.6.7

Ein HTTPS-Proxy auf dem Standardport 443 funktioniert jetzt mit dem Netzwerkmodus (`listen.proxy_public_host`, standardmäßig leer: der eine öffentliche Name des Proxys wird ohne Port akzeptiert, nur unter HTTPS, und er lässt sich nur vom Rechner selbst ändern), und die Änderungshistorie ist in den anderen sieben Sprachen für 1.6.7, 1.6.6 und 1.6.5 übersetzt.

## Erledigt in 1.6.6

Korrekturen nach 1.6.5: Der Netzwerkmodus funktioniert jetzt über HTTPS von der Seite aus (die Origin-Prüfung folgt dem Schema der Sitzung), jede vom Schema als sicher markierte Einstellung ändert nur der Rechner selbst, `act` gibt seinen Lauf nach Stopp frei und schließt seine Pipe, eine rote Leiste in den Einstellungen, wenn der Netzwerkmodus auf allen Schnittstellen lauscht, die Sitzung lässt sich per POST statt über die Adresse öffnen, ein Zähler verschluckter Fehler in `--doctor` und Info, `tools/make_screenshots.py` sagt, was es tut, und die Bilder sind neu aufgenommen, und das Änderungsprotokoll ist in acht Sprachen übersetzt.

## Erledigt in 1.6.5

Ein Release für Integrität und Sicherheit, ohne große neue Funktion: Ein grüner Commit braucht den erforderlichen Workflow des Repositorys, ein fehlgeschlagener Fetch stoppt den Start, der Katalog kann kein Werkzeug außerhalb des Werkzeugordners nennen und `dry_run`/`ref` nicht ändern, und ein Stapel ohne aufgezeichnete Commit-Prüfung wird nicht mehr zum Signieren angeboten; `act` bleibt im Arbeitsbereich und Stopp beendet den ganzen Prozessbaum samt Containern des Laufs; der Netzwerkmodus kann HTTPS liefern, sperrt falsche Token und akzeptiert nur IPv4; der Webhook lehnt Wiederholungen und Fluten ab; der MCP-Server übersteht fehlerhafte Nachrichten; `max_per_hour` zählt Nachrichten; Einstellungen werden unter einer Sperre gespeichert; das gespeicherte Token erreicht nur `gh`; `--doctor` warnt vor gefährlichen Kombinationen; der Test der sauberen Installation ist eine eigene Stufe der Release-Prüfung.

## Erledigt in 1.6.4

Isolationstests der Lite-Edition und der Demo, keinerlei Netzwerkanfrage, wenn die Versionsprüfung aus ist oder die Installation abgeschottet ist, ein README, das mit der Wahl des Starters beginnt, `--doctor --json`, eine dauerhafte Leiste für den Netzwerkmodus, die Hilfe und ihre Dokumente in acht Sprachen sowie die optionalen Funktionen (Netzwerkmodus, ein vom Monitor gespeichertes Token, Aktionen auf GitHub, `act`, lokale Kopie von Artefakten, eigene Runner, OpenTelemetry, FinOps nach Job-Labels); siehe Änderungsprotokoll und `ADVANCED.md`.

## Als Nächstes

Was 1.6.4 nicht erreicht hat, und warum:

- **Mehrere Eigentümer in einem Prozess und auf einer Seite**: seit 2.2.0 wird ein Repository nach Quelle, Eigentümer und Name erkannt, und `sources.multi_owner` (aus) lässt einen Monitor mehr als einen Eigentümer beobachten; mit Repositorys zweier echter Eigentümer ist das nicht belegt, daher bleiben die getrennten Konten der 1.7.0 der sichere Weg.
- **Der Abrechnungsbericht mit einem Login, der ihn lesen darf**: Die echte Antwort für einen Login ohne den Scope `user` ist „nicht gefunden“, und der Monitor fällt auf die Schätzung zurück (geprüft); die Zahlen selbst wurden nicht mit einem Abrechnungskonto verglichen.
- **Die Preise größerer Runner** in `quotas.json` stammen aus dem Gedächtnis der öffentlichen Preisliste und sind als ungeprüft markiert; vergleiche sie mit der Abrechnungsseite von GitHub und bearbeite die Datei.
- **`gh copilot`**: Seine Optionen werden mit `gh copilot -- --help` geprüft, was die Copilot-Kommandozeile braucht; sie ist hier nicht installiert, die Optionen bleiben ungeprüft.
- **Benachrichtigungen, Webhook, Enterprise Server und die Dienstbeispiele** gegen echte Dienste: `tools/manual_check_live.py` prüft sie von Hand; sie brauchen Ihre Kanäle und Hosts und wurden hier nicht ausgeführt.
- **Die Terminal-Anwendung** bearbeitet die einfachen Einstellungen, Listen und Zahlen-Maps und zeigt den KI-Status; die Erklärung eines einzelnen roten Workflows bleibt auf der Seite.
- **Nur der Eigentümer kann sie an einer echten Installation belegen**: mehrere Konten mit dem Collab-Wächter auf echten Repositories, eine GitHub App und ein zweites Nur-Lese-Konto mit echten Schlüsseln sowie der HTTPS-Proxy mit einem echten Zertifikat. Sie werden von Hand geprüft (`tools/manual_check_live.py`) und nicht als erledigt ausgegeben.
- **Eine neue Version, die sich selbst installiert**: niemals; der Monitor meldet sie und ein Mensch entscheidet.

## Später

- **Hardware-Telemetrie der Runner** über einen Agenten: heute wird nur ein optionaler Node-Exporter-Endpunkt gelesen.

## Ideen, die zuerst eine Entscheidung brauchen

- Eine PDF-Fassung der geplanten Berichte (heute HTML und Markdown).
- Eine Ansicht der bereiten oder blockierten Releases, eine je Repository, im Tab Team.
