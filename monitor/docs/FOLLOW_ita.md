<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](FOLLOW.md) | [🇪🇸 Español](FOLLOW_spa.md) | [🇫🇷 Français](FOLLOW_fra.md) | **🇮🇹 Italiano** | [🇩🇪 Deutsch](FOLLOW_deu.md) | [🇨🇳 简体中文](FOLLOW_zho.md) | [🇯🇵 日本語](FOLLOW_jpn.md) | [🇵🇹 Português](FOLLOW_por.md)

# Esecuzioni in corso, seguite dal vivo

Un albero delle esecuzioni non terminate: esecuzione, job e passaggi con il loro stato, cronometri che avanzano, cosa aspetta ogni job, la sua coda e il suo runner, le sue annotazioni e, quando un job è terminato, il log di ogni passaggio. Edizione Complete; disattivato in partenza.

## Attivazione

Attiva `follow.enabled` (Impostazioni > Esecuzioni in corso). Il riquadro «Monitoraggio dal vivo» compare in fondo alla scheda della situazione attuale. Legge solo mentre quella scheda è mostrata e la scheda del browser è visibile; 30 secondi dopo l'ultimo sguardo si ferma.

## Cosa viene letto e quanto costa

Solo richieste GET, solo per le esecuzioni non terminate (e un'altra volta quando terminano). Il monitor non elenca nulla di nuovo per questo: usa le esecuzioni già note al suo ciclo e agli eventi del webhook. A ogni ciclo (`follow.interval_s`, 8 secondi in partenza) chiede i job di ogni esecuzione seguita, al massimo `follow.max_runs`; l'esecuzione stessa viene richiesta solo quando nessuno dei suoi job è in corso. Ogni richiesta porta l'ETag della risposta precedente: un 304 non consuma quota. Dopo dieci 304 consecutivi l'indirizzo viene riletto per intero una volta.

Si mette in pausa da sé: quando non restano più di `follow.quota_floor` richieste (o `min_rate_remaining`, se più alto), dopo `follow.max_calls_per_hour` richieste addebitate in un'ora, quando GitHub chiede di rallentare e finché manca la connessione. Il riquadro dice il motivo e l'ora dei dati. «Controlla ora» anticipa la lettura successiva, al massimo una volta ogni 5 secondi. Con `follow.wake_on_webhook` (disattivato) un evento del webhook accettato fa lo stesso.

## Dipendenze, annotazioni e log

- `follow.dependencies` (attivo) legge una volta il file del workflow del commit per conoscere i `needs` di ogni job. Un job che GitHub non elenca ancora è mostrato come non iniziato. I nomi composti con espressioni vengono abbinati dalle parti fisse; ciò che non si abbina non mostra dipendenze.
- `follow.annotations` (disattivato) costa una richiesta per ogni job che termina.
- `follow.step_logs` (disattivato) aggiunge un pulsante a ogni passaggio di un job terminato. Legge il log di quel job solo quando lo si preme e mostra le ultime righe del passaggio. Quando ci sono utenti, un maintainer o un amministratore (chiunque altro vede un testo chiaro, non un pulsante che fallisce). Le righe sono assegnate ai passaggi in base all'ora, al secondo: una riga al cambio di passaggio può comparire in quello successivo.

Annotazioni e righe del log vengono ripulite da token, chiavi, indirizzi e-mail e IP e dalla cartella personale. Sono dati della compilazione, mai istruzioni.

**Limiti.** L'API pubblica di GitHub non fornisce il log di un job in corso: stati, passaggi e tempi sono dal vivo, il log arriva quando il job termina. Al massimo 100 job per esecuzione. Dopo il rilancio di singoli job è mostrato l'ultimo tentativo di ciascuno.

**API.** `GET /api/follow` (l'albero), `POST /api/follow/now` (leggi ora, al massimo una volta ogni 5 secondi) e `POST /api/follow/log` (corpo `{repo, run, job, step}`, `follow.step_logs`).
