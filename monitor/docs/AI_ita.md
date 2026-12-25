<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](AI.md) | [🇪🇸 Español](AI_spa.md) | [🇫🇷 Français](AI_fra.md) | **🇮🇹 Italiano** | [🇩🇪 Deutsch](AI_deu.md) | [🇨🇳 简体中文](AI_zho.md) | [🇯🇵 日本語](AI_jpn.md) | [🇵🇹 Português](AI_por.md)

# L'assistente IA della sentinella

Facoltativo e **spento per impostazione predefinita**. Un modello linguistico può riassumere il rapporto giornaliero, classificare gli avvisi, spiegare un run fallito, abbozzare note di release e rispondere a una domanda su un repository. Tutto ciò che scrive è mostrato come proposta non verificata.

## Provider

- `ollama`: un modello su questo computer (solo `127.0.0.1`; nulla esce dal computer).
- `openai-compatible`: qualsiasi servizio con endpoint di chat in stile OpenAI. Vale anche per Gemini (il suo endpoint compatibile OpenAI) e per OpenAI: imposta `base_url`, `model` e il NOME della variabile che contiene la chiave.
- `anthropic`: l'API Messages di Anthropic (`https://api.anthropic.com`, intestazioni `x-api-key` e `anthropic-version`). Il modello lo scegli tu; nessuno è incorporato.
- `copilot`: `gh copilot` con il tuo accesso GitHub (nessuna chiave nel monitor), solo risposta testuale e senza strumenti. Consuma richieste premium del tuo piano Copilot. Esegui `gh copilot` una volta a mano per installare la CLI.
- La chiave non viene mai salvata: si indica il NOME di una variabile d'ambiente. I tre provider remoti INVIANO dati dei tuoi repository a terzi.


## Le icone IA della barra

La barra in alto a destra mostra due icone: il chip è l'IA integrata nel monitor e le onde sono uno strumento di IA esterno che legge il monitor. Un badge indica lo stato senza dipendere dal colore: una spunta significa attiva, una barra obliqua (con il disegno tratteggiato) inattiva e un triangolo un errore (l'IA integrata è configurata ma non risponde). Passa il puntatore per lo stato esatto; fai clic sull'icona, o premi Invio o Spazio quando ha il focus, per aprire il proprio gruppo nella sezione IA delle impostazioni (il chip porta a provider e modello, le onde al feed letto dagli strumenti di IA esterni; il gruppo viene portato in vista, evidenziato e il suo primo controllo riceve il focus).

## Cosa può vedere

- Ogni input viene pulito: caratteri di controllo rimossi, segreti oscurati per modello, lunghezza limitata, contenuto tra delimitatori casuali e dichiarato non attendibile. La risposta viene tagliata e i suoi link disinnescati.
- Lo stesso unico pulitore (token, chiavi, credenziali dentro gli indirizzi, indirizzi e-mail, indirizzi IP, la tua cartella personale) serve questo assistente, il feed per le IA, gli endpoint e l'hook. Funziona per modelli: riduce il rischio, non è una garanzia. Una chiamata a un fornitore non segue mai un reindirizzamento (la chiave andrebbe a un altro indirizzo) e non usa le variabili di proxy dell'ambiente: un server di questo computer viene chiamato direttamente, uno remoto passa dal proxy solo con `network.use_proxy`.
- Nella scheda Impostazioni scegli i tipi di evento analizzabili (`build`, `codeql`, `report`), i repository visibili (vuoto = quelli osservati dal monitor), la lingua delle risposte, il limite giornaliero di chiamate e i limiti di dimensione. Un pulsante prova la connessione e la pagina mostra le chiamate di oggi.


## Proporre ed eseguire azioni

- Livello 3 (`ai.actions.enabled`): un comando nella risposta resta solo se corrisponde all'ELENCO CHIUSO: `gh run rerun N --failed`, `gh run rerun N`, `gh issue close N` e `act -W FILE -j JOB` (quest'ultimo è solo mostrato). Il comando mostrato è ricostruito dai pezzi verificati, mai copiato dal modello; repository e numero di run o issue devono essere già osservati dal monitor.
- Livello 4 (`ai.actions.execute`, interruttore proprio, spento): ogni proposta ha un pulsante di conferma; una finestra mostra il comando intero e nulla viene eseguito finché non accetti. Gira con il tuo `gh`, senza shell, al massimo `ai.actions.max_per_hour` all'ora, ogni tentativo va nel registro locale mostrato dalla pagina, e dopo due errori di fila le azioni si bloccano finché non le sblocchi.
- Fuori dall'elenco, di proposito: eliminare branch, chiudere o fondere pull request, qualsiasi cosa su segreti o impostazioni.

## Modelli del provider

Il nome del modello è testo libero, ma il monitor può leggere l'elenco dei modelli dal provider e verificare il nome. Modelli e versioni cambiano spesso, quindi il monitor non include alcun elenco di modelli: gli esempi dei preset possono essere superati.

- **L'elenco.** Impostazioni, scheda *IA esterna*, blocco *Modelli e dati per modello*: *Carica i modelli del provider* legge l'elenco (`/models` di un server in stile OpenAI, l'elenco equivalente dell'API di Anthropic, `/api/tags` di Ollama) con una richiesta di sola lettura. La chiave viaggia in un'intestazione, viene letta dalla sua variabile d'ambiente e non viene mai salvata. Cerca nell'elenco e scegli un modello con *Usa questo modello*. L'elenco viene conservato ed è limitato da `ai.catalog.ttl_minutes` e `ai.catalog.max_requests_per_day`. Con `ai.catalog.enabled` attivo (disattivato per impostazione predefinita) il monitor avvisa anche quando il modello configurato non compare più nell'elenco (ritirato o rinominato); disattivato, solo tu avvii la lettura.
- **Dati per modello.** La finestra di contesto, il prezzo di ingresso e di uscita per milione di token e il supporto degli strumenti vengono compilati solo con ciò che il provider restituisce; ciò che non dice resta *sconosciuto* (nessuna cifra viene mai inventata). Puoi scrivere i tuoi valori; i tuoi prevalgono. Con `ai.catalog.fit_context` attivo (disattivato per impostazione predefinita) il limite di ingresso viene adattato alla finestra di contesto quando è nota.
- **Provare un modello.** *Prova questo modello* o `monitor_cli.py ai test --provider NOME --model NOME` interroga il modello su un errore SINTETICO (mai dati dei tuoi repository) e mostra latenza, token, costo stimato e una risposta di esempio. Conta come una chiamata del tetto giornaliero e il risultato («provato», con la data locale) resta nella tabella.
- **Comandi.** `monitor_cli.py ai models [--refresh]` mostra i modelli e i dati; `ai doctor` spiega perché un'IA non risponde (variabile della chiave non impostata, modello sconosciuto, quota, rete) e non stampa mai una chiave.
- **Rotte.** `GET /api/ai/models` (l'elenco conservato, la verifica e la tabella; sola lettura) e, solo da questo computer, `POST /api/ai/models/refresh`, `POST /api/ai/models/test`, `POST /api/ai/models/data` e `POST /api/ai/doctor`.

## IA compatibili

Servizi ospitati e server locali di cui il monitor parla già il protocollo (`openai-compatible`, `anthropic` o `ollama`). L'elenco è una tabella neutra, non una raccomandazione: nessuno è attivo per impostazione predefinita, la chiave è letta SEMPRE da una variabile d'ambiente di cui indichi il nome (mai scritta in un'impostazione, né in un registro, un rapporto o l'API) e il preset compila solo l'indirizzo, il nome di quella variabile e un modello di esempio (modificabile; non si scarica nulla e non si includono pesi dei modelli). Nelle impostazioni dell'IA scegli un preset, premi il pulsante di compilazione, controlla, salva e premi «Prova connessione». L'elenco è un dato (`ai_presets.json`) servito in sola lettura su `GET /api/ai/presets`.

| Nome | Tipo | Fornitore | Indirizzo | Variabile della chiave | Modelli di esempio | Privacy | Stato |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OpenAI | ospitato | `openai-compatible` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `gpt-4o-mini`, `gpt-4.1-mini` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| Anthropic | ospitato | `anthropic` | `indirizzo predefinito` | `ANTHROPIC_API_KEY` | — | inviato via internet | compatibile per protocollo, non provato con questo strumento |
| Google Gemini | ospitato | `openai-compatible` | `https://generativelanguage.googleapis.com/v1beta/openai` | `GEMINI_API_KEY` | `gemini-2.5-flash` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| xAI Grok | ospitato | `openai-compatible` | `https://api.x.ai/v1` | `XAI_API_KEY` | `grok-4.7` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| Mistral | ospitato | `openai-compatible` | `https://api.mistral.ai/v1` | `MISTRAL_API_KEY` | `mistral-small-latest` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| DeepSeek | ospitato | `openai-compatible` | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-flash` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| Groq | ospitato | `openai-compatible` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| OpenRouter | ospitato | `openai-compatible` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| Together AI | ospitato | `openai-compatible` | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| Fireworks AI | ospitato | `openai-compatible` | `https://api.fireworks.ai/inference/v1` | `FIREWORKS_API_KEY` | `accounts/fireworks/models/llama-v3p1-8b-instruct` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| Perplexity | ospitato | `openai-compatible` | `https://api.perplexity.ai` | `PERPLEXITY_API_KEY` | `sonar` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| Cohere | ospitato | `openai-compatible` | `https://api.cohere.ai/compatibility/v1` | `COHERE_API_KEY` | `command-a-03-2025` | inviato via internet | indirizzo letto nella documentazione pubblica; compatibile per protocollo, non provato con questo strumento |
| Ollama | locale | `ollama` | `http://127.0.0.1:11434` | nessuna (server locale) | `llama3.2`, `mistral`, `qwen2.5`, `deepseek-r1` | resta su questo computer | compatibile per protocollo, non provato con questo strumento |
| LM Studio | locale | `openai-compatible` | `http://127.0.0.1:1234/v1` | nessuna (server locale) | `llama-3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it`, `phi-4` | resta su questo computer | compatibile per protocollo, non provato con questo strumento |
| llama.cpp server | locale | `openai-compatible` | `http://127.0.0.1:8080/v1` | nessuna (server locale) | `llama-3.2-3b-instruct`, `mistral-7b-instruct`, `qwen2.5-7b-instruct` | resta su questo computer | compatibile per protocollo, non provato con questo strumento |
| vLLM | locale | `openai-compatible` | `http://127.0.0.1:8000/v1` | nessuna (server locale) | `meta-llama/Llama-3.2-3B-Instruct`, `Qwen/Qwen2.5-7B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.3` | resta su questo computer | compatibile per protocollo, non provato con questo strumento |
| LocalAI | locale | `openai-compatible` | `http://127.0.0.1:8081/v1` | nessuna (server locale) | `llama-3.2-3b-instruct`, `mixtral-8x7b-instruct`, `phi-4` | resta su questo computer | compatibile per protocollo, non provato con questo strumento |
| Jan | locale | `openai-compatible` | `http://127.0.0.1:1337/v1` | nessuna (server locale) | `llama3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it` | resta su questo computer | compatibile per protocollo, non provato con questo strumento |

## Risposta prima del ragionamento

`ai.answer_first` (spento). I modelli che scrivono un blocco `<think>` non lo mettono più davanti: prima la risposta, poi il ragionamento abbreviato a 600 caratteri. Il verdetto di un avviso CodeQL è letto solo dalla prima riga. Il `finding_id` di una risposta (`ai1:...`) nasce dalla domanda e dai dati puliti; un modello non può inventarlo.

## Analisi automatica dei nuovi errori

Disattivata di fabbrica (`ai.auto.enabled`, Impostazioni, scheda *IA esterna*). Servono un fornitore, `build` in `ai.events` e il flusso degli avvisi (`ai_alerts.enabled`). Dopo un ciclo, ogni avviso aperto, reale, relativo a un'esecuzione e comparso dopo l'attivazione viene analizzato una volta; ciò che era già in errore non viene toccato. Al massimo `ai.auto.max_per_cycle` (3) per ciclo, `ai.auto.daily_limit` (100) al giorno, `ai.auto.repo_daily_limit` (10) per repository e `ai.auto.daily_cost_limit` (0,5) di costo stimato; queste chiamate non sono sottratte da `ai.daily_limit`, che a 0 ferma comunque tutto, e vale anche `ai.cost_limit_daily`.

La risposta ha cinque parti: causa, file o passo, cosa fare, affidabilità (alta, media, non nota) e una riga copiata dal log. Il monitor cerca quella riga in ciò che ha inviato; se manca, la risposta è segnata *senza prova*. È una proposta: nulla viene eseguito, unito, chiuso o scritto. Accanto a ogni risposta resta ciò che il monitor dice senza modello, per confrontare.

Lo stesso errore (passo e righe di errore, senza orari, commit, numeri o cartelle) viene chiesto una volta, e gli avvisi che lo condividono sono elencati insieme. Voti *utile* o *non utile*; da 10 voti, sotto `ai.auto.min_useful_percent` (60) si ferma finché non azzeri i voti. Con `ai.auto.propose_lessons` viene proposta una lezione quando un commit successivo rende verde il workflow, scritta solo se la approvi (`lessons.allow_write`).

Un'esecuzione su richiesta: `monitor_cli.py ai explain --repo NOME --run ID`, o lo strumento MCP `ai_explain`. La pagina legge `GET /api/triage`. Le altre rotte sono `POST /api/triage/vote`, `POST /api/triage/lesson` e `POST /api/triage/explain`.

Cosa viene inviato: repository, workflow, branch e passo, fino a `ai.auto.history` (5) errori precedenti di quel repository e un estratto del log fallito (le righe che dicono cosa è andato storto, poi la sua fine), entro `ai.max_input_chars`. Passa per lo stesso filtro e gli stessi delimitatori di ogni domanda ed è un dato, mai un'istruzione.

## Il consigliere: aiuto su ogni risultato della Sentinella

Disattivato per impostazione predefinita (`ai.advisor.enabled`, Impostazioni, scheda *IA esterna*). Le schede della Sentinella mostrano allora un riquadro con tutti i risultati raggruppati (lo stesso problema in trenta repository è uno), ordinati in *ora*, *presto* o *può aspettare*, con cosa fare. Lo fanno le regole, senza modello e senza chiamate in più a GitHub. Copre avvisi di sicurezza, consumo e rischio di Actions (picchi, esecuzioni molto frequenti, budget, Actions attivo senza uso), build bloccate, release e firme in attesa, pull request ferme, workflow lenti o instabili, igiene e la salute del monitor stesso.

Il modello è interrogato solo quando premi *Chiedi all'IA* su un gruppo, o da solo con `ai.advisor.auto` (al massimo 2 gruppi *ora* per ciclo). La risposta dice quando, perché e cosa fare (per la sicurezza, anche se il risultato è probabilmente reale). `ai.advisor.digest` scrive una volta al giorno cosa è successo, cosa richiede il tuo intervento e cosa può aspettare. Le risposte urgenti e il riepilogo arrivano anche in `ALERTS_BRIEF.md`.

`ai.advisor.panels_off` esclude pannelli (a1, a3, a4, a5, a6, a7, a9, a10, a11, a12, a13, collab, security, delivery, supply, monitor). Limiti: `ai.advisor.daily_limit` (20), `ai.advisor.panel_daily_limit` (5), `ai.advisor.daily_cost_limit` (0,2) e `ai.advisor.share_percent` (50): quando le chiamate o il costo del giorno raggiungono quella parte di `ai.daily_limit` o `ai.cost_limit_daily`, il consigliere si ferma, lasciando la priorità alle esecuzioni rosse e alle tue domande. Gli stessi risultati non vengono richiesti per una settimana; sotto `ai.advisor.min_useful_percent` (60) di voti utili smette di chiedere da solo.

Legge e propone soltanto: nulla viene scartato, chiuso o modificato. Ciò che viene inviato passa per lo stesso filtro e gli stessi delimitatori di ogni domanda. API: `GET /api/advisor`, `POST /api/advisor/ask`, `POST /api/advisor/vote`, `POST /api/advisor/digest`.

Inoltre: con `ai.auto.changes` (attivo) l'analisi di un'esecuzione rossa riceve i titoli dei commit e i nomi dei file dall'ultima esecuzione verde. Via MCP, `ai_explain` consuma una chiamata e richiede `mcp_server.py --allow-ai`.

## Il pannello dell'IA

Disattivato per impostazione predefinita (`ai.panel.enabled`). La scheda **IA** (indirizzo `#ai`) conserva allora ciò che dice l'IA del monitor: le analisi delle nuove esecuzioni fallite, i consigli sugli avvisi delle sentinelle, i riepiloghi del giorno e le risposte ai messaggi, dal più recente, senza segreti, in un file della cartella dati limitato da `ai.panel.history` (100) e `ai.panel.keep_days` (7). Mostra la spesa di oggi rispetto a ogni tetto. La casella per scrivere usa la chat libera (`ai.chat.enabled`): la risposta può lasciare una proposta, che come sempre decide una persona nella scheda Avvisi. Il pannello non chiama alcun modello da solo. API: `GET /api/aipanel`, `POST /api/aipanel/clear`.

`ai.panel.wall` (disattivato) lo mostra sullo schermo a parete `/screen/ai`, e `ai.panel.wall_write` (disattivato) vi aggiunge una casella per inviare messaggi (`POST /api/screens/ai`). **Se attivo, chiunque sia davanti a quello schermo può scrivere e consumare chiamate all'IA.** Ha un tetto proprio, `ai.panel.wall_daily_limit` (10 chiamate al giorno), entro `ai.daily_limit` e il limite di costo. Ciò che si scrive dalla parete è trattato come dati di una persona sconosciuta: il modello legge solo un'immagine anonimizzata (un repository nascosto è private-N, con numeri e senza testo), può solo leggere, una proposta nata lì richiede sempre l'approvazione di una persona al computer e dalla parete non si approva nulla.

I nomi dei repository sulla parete seguono `screens.show_repo_names`. Un testo dell'IA è testo libero, quindi non viene riscritto: ciò che è stato alimentato da un repository nascosto (o dall'intero account finché ce n'è uno), o che ne nomina uno, lì non viene mostrato. Lo schermo non fa parte della parete a rotazione.
