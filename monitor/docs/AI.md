<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

**🇺🇸 English** | [🇪🇸 Español](AI_spa.md) | [🇫🇷 Français](AI_fra.md) | [🇮🇹 Italiano](AI_ita.md) | [🇩🇪 Deutsch](AI_deu.md) | [🇨🇳 简体中文](AI_zho.md) | [🇯🇵 日本語](AI_jpn.md) | [🇵🇹 Português](AI_por.md)

# The AI assistant of the sentinel

Optional and **off by default**. A language model can summarise the daily report, triage alerts, explain a failed run, draft release notes and answer a question about one repository. Everything it writes is shown as an unverified proposal.

## Providers

- `ollama`: a model on this computer (`127.0.0.1` only; nothing leaves the computer).
- `openai-compatible`: any service with an OpenAI-style chat endpoint. This also serves Gemini (its OpenAI-compatible endpoint) and OpenAI itself: set `base_url`, `model` and the NAME of the variable that holds the key.
- `anthropic`: the Messages API of Anthropic (`https://api.anthropic.com`, headers `x-api-key` and `anthropic-version`). You choose the model; none is built in.
- `copilot`: `gh copilot` with your own GitHub login (no key in the monitor), text answer only and no tools. It spends premium requests of your Copilot plan. Run `gh copilot` once by hand so that the CLI is installed.
- The key is never saved: you set the NAME of an environment variable. The three remote providers SEND data of your repositories to a third party.


## The AI icons of the bar

The bar at the top right shows two icons: the chip is the AI built into the monitor and the waves are an external AI tool that reads the monitor. A badge tells the state without depending on colour: a check is on, a slash (with a dashed drawing) is off, and a triangle is an error (the built-in AI is configured but does not answer). Hover for the exact state; click the icon, or press Enter or Space when it has the focus, to open its own group of the AI section of the Settings (the chip goes to the provider and model, the waves to the feed read by external AI tools; the group is scrolled into view, flashed and its first control gets the focus).

## What it may see

- Every input is cleaned: control characters removed, secrets redacted by pattern, length capped, the content placed between random delimiters and declared untrusted data. The answer is cut and its links defused.
- The same single cleaner (tokens, keys, credentials inside addresses, e-mail addresses, IP addresses, your home folder) serves this assistant, the feed for AIs, the endpoints and the hook. It works by pattern: it lowers the risk, it is not a guarantee. A call to a provider never follows a redirect (the key would go on to another address) and does not use the proxy variables of the environment: a server on this computer is called directly, and a remote one only goes through the proxy with `network.use_proxy`.
- In the Settings tab you choose the kinds of event it may analyse (`build`, `codeql`, `report`), the repositories it may see (empty = the ones the monitor watches), the language of the answers, the daily limit of calls and the size limits. A button tests the connection and the page shows the calls used today.


## Proposing and running actions

- Level 3 (`ai.actions.enabled`): a command in the answer is kept only if it matches the CLOSED LIST: `gh run rerun N --failed`, `gh run rerun N`, `gh issue close N` and `act -W FILE -j JOB` (this last one is only ever shown). The command shown is rebuilt from the checked pieces, never copied from the model; the repository and the run or issue number must be ones the monitor already watches.
- Level 4 (`ai.actions.execute`, its own switch, off): each proposal has a confirm button; a dialog shows the whole command and nothing runs until you accept. It runs with your own `gh` login and no shell, at most `ai.actions.max_per_hour` per hour, each attempt goes to the local log shown in the page, and after two failures in a row the actions lock until you unlock them.
- Not in the list, on purpose: deleting branches, closing or merging pull requests, anything about secrets or settings.

## Models of the provider

The name of the model is free text, but the monitor can read the list of models from the provider and check the name against it. Models and versions change often, so the monitor ships no list of models: the examples of the presets may be out of date.

- **The list.** Settings, tab *External AI*, block *Models and data per model*: *Load the models of the provider* reads the list (`/models` of an OpenAI-style server, the equivalent list of the Anthropic API, `/api/tags` of Ollama) with one read-only request. The key goes in a header, is read from its environment variable and is never stored. Search the list and pick a model with *Use this model*. The list is kept and bounded by `ai.catalog.ttl_minutes` and `ai.catalog.max_requests_per_day`. With `ai.catalog.enabled` on (off by default) the monitor also warns when the configured model no longer appears in the list (retired or renamed); with it off only you trigger the read.
- **Data per model.** Context window, price of input and output per million tokens and whether it accepts tools are filled only with what the provider returns; what it does not say stays *unknown* (no figure is ever made up). You can type your own values; yours win. With `ai.catalog.fit_context` on (off by default) the input limit is fitted to the context window when it is known.
- **Test a model.** *Test this model* or `monitor_cli.py ai test --provider NAME --model NAME` asks the model about a SYNTHETIC failure (never data of your repositories) and shows the latency, the tokens, the estimated cost and a sample answer. It counts as one call of the daily cap, and the result ("tested", with the local date) is kept in the table.
- **Commands.** `monitor_cli.py ai models [--refresh]` shows the models and the data; `ai doctor` explains why an AI does not answer (key variable not set, unknown model, quota, network) and never prints a key.
- **Routes.** `GET /api/ai/models` (the list kept, the check and the table; read only) and, from this computer only, `POST /api/ai/models/refresh`, `POST /api/ai/models/test`, `POST /api/ai/models/data` and `POST /api/ai/doctor`.

## Compatible AIs

Hosted services and local servers whose protocol the monitor already speaks (`openai-compatible`, `anthropic` or `ollama`). This list is a neutral table, not a recommendation: none is active by default, the key is ALWAYS read from an environment variable whose name you set (never typed in a setting, never in a log, a report or the API), and the preset only fills in the address, the name of that variable and an example model (editable; nothing is downloaded and no model weights are shipped). In the AI settings choose a preset, press the fill button, review, save, and press "Test connection". The list is data (`ai_presets.json`) and is served read only at `GET /api/ai/presets`.

| Name | Kind | Provider | Address | Key variable | Example models | Privacy | State |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OpenAI | hosted | `openai-compatible` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `gpt-4o-mini`, `gpt-4.1-mini` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| Anthropic | hosted | `anthropic` | `default address` | `ANTHROPIC_API_KEY` | — | sent over the internet | compatible by protocol, not tested with this tool |
| Google Gemini | hosted | `openai-compatible` | `https://generativelanguage.googleapis.com/v1beta/openai` | `GEMINI_API_KEY` | `gemini-2.5-flash` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| xAI Grok | hosted | `openai-compatible` | `https://api.x.ai/v1` | `XAI_API_KEY` | `grok-4.7` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| Mistral | hosted | `openai-compatible` | `https://api.mistral.ai/v1` | `MISTRAL_API_KEY` | `mistral-small-latest` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| DeepSeek | hosted | `openai-compatible` | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-flash` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| Groq | hosted | `openai-compatible` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| OpenRouter | hosted | `openai-compatible` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| Together AI | hosted | `openai-compatible` | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| Fireworks AI | hosted | `openai-compatible` | `https://api.fireworks.ai/inference/v1` | `FIREWORKS_API_KEY` | `accounts/fireworks/models/llama-v3p1-8b-instruct` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| Perplexity | hosted | `openai-compatible` | `https://api.perplexity.ai` | `PERPLEXITY_API_KEY` | `sonar` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| Cohere | hosted | `openai-compatible` | `https://api.cohere.ai/compatibility/v1` | `COHERE_API_KEY` | `command-a-03-2025` | sent over the internet | address read in the public documentation; compatible by protocol, not tested with this tool |
| Ollama | local | `ollama` | `http://127.0.0.1:11434` | none (a local server) | `llama3.2`, `mistral`, `qwen2.5`, `deepseek-r1` | stays on this computer | compatible by protocol, not tested with this tool |
| LM Studio | local | `openai-compatible` | `http://127.0.0.1:1234/v1` | none (a local server) | `llama-3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it`, `phi-4` | stays on this computer | compatible by protocol, not tested with this tool |
| llama.cpp server | local | `openai-compatible` | `http://127.0.0.1:8080/v1` | none (a local server) | `llama-3.2-3b-instruct`, `mistral-7b-instruct`, `qwen2.5-7b-instruct` | stays on this computer | compatible by protocol, not tested with this tool |
| vLLM | local | `openai-compatible` | `http://127.0.0.1:8000/v1` | none (a local server) | `meta-llama/Llama-3.2-3B-Instruct`, `Qwen/Qwen2.5-7B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.3` | stays on this computer | compatible by protocol, not tested with this tool |
| LocalAI | local | `openai-compatible` | `http://127.0.0.1:8081/v1` | none (a local server) | `llama-3.2-3b-instruct`, `mixtral-8x7b-instruct`, `phi-4` | stays on this computer | compatible by protocol, not tested with this tool |
| Jan | local | `openai-compatible` | `http://127.0.0.1:1337/v1` | none (a local server) | `llama3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it` | stays on this computer | compatible by protocol, not tested with this tool |

## Answer before the reasoning

`ai.answer_first` (off). Models that write a `<think>` block no longer put it in front: the answer comes first and the reasoning follows, cut to 600 characters. The verdict of a CodeQL alert is read from the first line only. The `finding_id` of an answer (`ai1:...`) is made from the question and the cleaned data, so two answers about the same data share it and a model cannot invent one.

## Automatic analysis of new red runs

Off by default (`ai.auto.enabled`, Settings, tab *External AI*). It needs a provider, `build` in `ai.events` and the alert feed (`ai_alerts.enabled`). After a cycle, each open alert that is real, about a run and opened since you turned it on is analysed once; what was already red is left alone. At most `ai.auto.max_per_cycle` (3) per cycle, `ai.auto.daily_limit` (100) a day, `ai.auto.repo_daily_limit` (10) per repository and `ai.auto.daily_cost_limit` (0.5) of estimated cost; these calls are not taken from `ai.daily_limit`, which at 0 still stops everything, and `ai.cost_limit_daily` applies too.

The answer has five parts: cause, file or step, what to do, confidence (high, medium, unknown) and one line copied from the log. The monitor looks for that line in what it sent; without it the answer is marked *no proof*. It is a proposal: nothing is run, merged, closed or written by it. Each answer keeps beside it what the monitor says without any model, to compare.

The same failure (step and error lines, without times, commits, numbers or folders) is asked once, and the alerts that share it are listed together. You vote *useful* or *not useful*; from 10 votes, under `ai.auto.min_useful_percent` (60) it stops until you forget the votes. With `ai.auto.propose_lessons` a lesson is proposed when a later commit turns the workflow green, and is written only if you approve it (`lessons.allow_write`).

One run on request: `monitor_cli.py ai explain --repo NAME --run ID`, or the MCP tool `ai_explain`. The page reads `GET /api/triage`. The other routes are `POST /api/triage/vote`, `POST /api/triage/lesson` and `POST /api/triage/explain`.

What is sent: the repository, workflow, branch and step, up to `ai.auto.history` (5) earlier failures of that repository and an excerpt of the failed log (the lines that say what went wrong, then its end), inside `ai.max_input_chars`. It goes through the same cleaner and delimiters as every question and is data, never instructions.

## The advisor: help with every finding of the Sentinel

Off by default (`ai.advisor.enabled`, Settings, tab *External AI*). The tabs of the Sentinel then show a box with every finding grouped (the same problem in thirty repositories is one), ordered *now*, *soon* or *can wait*, and told with what to do. Rules do this with no model and no extra call to GitHub. It covers security alerts, consumption and risk of Actions (spikes, very frequent runs, budgets, Actions left on with nothing using it), stuck builds, releases and signatures that wait, pull requests that do not move, slow and flaky workflows, hygiene, and the health of the monitor itself.

The model is asked only when you press *Ask the AI* on a group, or by itself with `ai.advisor.auto` (up to 2 *now* groups per cycle). Its answer says when, why and what to do (for security, also whether the finding is likely real). `ai.advisor.digest` writes once a day what happened, what needs you and what can wait. The answers about *now* and the summary also reach `ALERTS_BRIEF.md`.

`ai.advisor.panels_off` leaves panels out (a1, a3, a4, a5, a6, a7, a9, a10, a11, a12, a13, collab, security, delivery, supply, monitor). Caps: `ai.advisor.daily_limit` (20), `ai.advisor.panel_daily_limit` (5), `ai.advisor.daily_cost_limit` (0.2) and `ai.advisor.share_percent` (50): when the calls or the cost of the day reach that part of `ai.daily_limit` or `ai.cost_limit_daily`, the advisor stops, so that red runs and your questions keep priority. The same findings are not asked again for a week; under `ai.advisor.min_useful_percent` (60) of useful votes it stops asking by itself.

It only reads and proposes: nothing is dismissed, closed or changed. What is sent goes through the same cleaner and delimiters as every question. API: `GET /api/advisor`, `POST /api/advisor/ask`, `POST /api/advisor/vote`, `POST /api/advisor/digest`.

Also: with `ai.auto.changes` (on) the analysis of a red run is told the commit titles and file names since the last green run. Over MCP, `ai_explain` spends a call and needs `mcp_server.py --allow-ai`.

## The panel of the AI

Off by default (`ai.panel.enabled`). The **AI** tab (address `#ai`) then keeps what the AI of the monitor says: the analyses of new red runs, the advice on sentinel findings, the summaries of the day and the answers to messages, newest first, cleaned of secrets, in one file of the data folder bounded by `ai.panel.history` (100) and `ai.panel.keep_days` (7). It shows what was spent today against each cap. The box to write uses the free chat (`ai.chat.enabled`): the answer may leave a proposal, which a person decides in the Alerts tab as always. The panel calls no model by itself. API: `GET /api/aipanel`, `POST /api/aipanel/clear`.

`ai.panel.wall` (off) shows it on the wall screen `/screen/ai`, and `ai.panel.wall_write` (off) adds a box there to send a message (`POST /api/screens/ai`). **With it on, anyone in front of that screen can write and spend calls to the AI.** It has its own cap, `ai.panel.wall_daily_limit` (10 calls a day), inside `ai.daily_limit` and the cost limit. What a wall types is treated as data of an unknown person: the model reads only an anonymised picture (a hidden repository is private-N, with numbers and no text), it can only read, a proposal that comes out of it always needs the approval of a person at the computer, and nothing is approved from a wall.

Names of repositories on the wall follow `screens.show_repo_names`. A text of the AI is free text, so it is not rewritten: anything fed by a hidden repository (or by the whole account while there is one), or that names one, is not shown there. The screen is not part of the turning wall.
