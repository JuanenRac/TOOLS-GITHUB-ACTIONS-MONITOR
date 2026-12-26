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
  <b>🇺🇸 English</b> |
  <a href="README_spa.md">🇪🇸 Español</a> |
  <a href="README_fra.md">🇫🇷 Français</a> |
  <a href="README_ita.md">🇮🇹 Italiano</a> |
  <a href="README_deu.md">🇩🇪 Deutsch</a> |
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
  <img src="https://img.shields.io/badge/Tests-7116_passing-brightgreen.svg" alt="7116 tests (exact)">
</p>

> Watches the workflows of every repository you own and tells you, on one local page, what is red, what is stuck and what is waiting for you.

**GitHub Actions Monitor** is a small program that runs on your own computer. It asks GitHub, through your own `gh` login, for the latest runs of every workflow of your repositories, decides what is really red, raises alerts (security, hygiene, releases that are ready, quota) and shows everything on a web page that only your machine can open. It has no dependencies beyond Python and `gh`, by default it stores no token and it only reads.

## What it is

- **A watcher that runs on your computer**: it reads your repositories with your own `gh` login and says what is red, stuck or waiting for you.
- **One local page** on `127.0.0.1`, plus a command line and a terminal view. It needs only Python and `gh`.
- **Two editions**: *Lite* only watches the runs. *Complete* has everything else on this page.
- **Read only unless you decide otherwise**: the sentinels only read. The ways to write are listed under [What can write to GitHub](#writes).
- **Yours**: the data stays on your computer. Anything that sends it somewhere else (notifications, AI, exports) is something you switch on.

## What it does

How to read it: everything is **Complete only** unless it says *both editions*. **Off** means it does nothing until you switch it on.

### Watch

- **Red or not, one rule** (both editions): the last finished run of each workflow on the default branch. Cancelled and skipped runs never hide an earlier failure.
- **The page** (both editions): running, queued, history and charts, from a phone to 4K, in eight languages, with About and offline Help.
- **Wall screens (off) and kiosk (off)**: overview, fleet, right now and sentinels; up to three page screens ([SCREENS](monitor/docs/SCREENS.md)).
- **Quotas** (both editions): billable minutes, API allowance, concurrency and jobs near the 6-hour limit.
- **Command line** (a few commands in Lite too): `bin/monitor_cli.py` (`status`, `alerts`, `doctor`, `score`) with `--json` and stable exit codes ([CLI](monitor/docs/CLI.md)).

### Sentinels and alerts

- **CI** (on): the checks of runs and workflows, security alerts, hygiene, releases ready to cut and builds waiting to be signed.
- **Collab, Security, Supply chain, Delivery** (each off): issues and pull requests that need a person; Dependabot, code and secret scanning and branch rules ([guide](monitor/docs/SENTINEL_SECURITY.md)); unpinned actions and wide permissions ([guide](monitor/docs/SENTINEL_SUPPLY.md)); releases and tags. What could not be read is named, never counted as fine.
- **Workflow linter**: pins and permissions, plus optional rules about real attacks, each off until you switch it on; a finding can be silenced in the file ([guide](monitor/docs/CONSOLE_TOOLS.md)).
- **One list of alerts** with a filter by origin and silences that end by themselves.
- **External CI** (off, read only): Buildbot, GitLab CI, Jenkins and Azure Pipelines. Tested against fake servers only; Jenkins and Azure are experimental and have their own switch ([guide](monitor/docs/EXTERNAL_CI.md)).
- **Posture** (off, read only): how repositories and organization are protected, mapped to OWASP and CIS. Not a certification; organization checks tested with made-up answers only ([guide](monitor/docs/POSTURE.md)).

### Understand

- **Score** (on): 0 to 100 with a letter and a trend, or "not enough data" ([SCORE](monitor/docs/SCORE.md)).
- **Health** of each repository and of the team, the ones that need a person first ([HEALTH](monitor/docs/HEALTH.md)).
- **Analytics** (on): durations, queue time, steps, flaky and slower workflows. **Comparing periods** (off).
- **Reports** on demand, or on a schedule (off) ([guide](monitor/docs/REPORT_SCHEDULE.md)). TXT, PDF or JSON of a tab.
- **Failures and lessons** (on, local): a book of failures and a brief before a push ([LESSONS](monitor/docs/LESSONS.md)).
- **Downloads and traffic** (off): a local history with CSV; visits and clones need push access ([TRAFFIC](monitor/docs/TRAFFIC.md)).
- **Runs in progress, followed live** (off): run, jobs and steps as a tree with moving clocks, dependencies and queue; logs when a job ends ([FOLLOW](monitor/docs/FOLLOW.md)).
- **Fleet by role and group**; CCTray and security read APIs (off) ([guide](monitor/docs/FLEET_APIS.md)).

<a name="writes"></a>

### What can write to GitHub

The sentinels and the views only read. These write:

- **Actions of the page** (off): re-run, cancel, close, merge, approve, enable or dispatch a workflow. Only the actions you allow, and **each one is confirmed** after showing what will be sent ([guide](monitor/docs/COLLABORATION.md)).
- **Commands proposed by the AI** (off): a person approves each one.
- **Batch commands you type**: `dispatch --go`, `dispatch --real` and `finalize --execute`.
- **Automatic, without a confirmation each time** (each off): one re-run of a run the infrastructure ended (`teamwork.auto_rerun`, also needs the actions on); asking GitHub to resend lost webhook deliveries (`webhook.redeliver.enabled`); the temporary webhooks of the WebSocket transport.
- **Keeping schedules alive** (off) only proposes; nothing is sent until you confirm. Not tried on a real repository.

The new actions of the collaboration views have been tested against made-up answers only.

### Tell others

- **Notifications** (off): Telegram, Discord, Slack, Matrix, MQTT, ntfy, Teams, e-mail, Apprise or a local address; per user in team mode. Tested against simulated servers ([guide](monitor/docs/NOTIFICATIONS.md)).
- **Outputs** (off): `ci_red.json`, Prometheus metrics and JSON for Grafana.
- **Incoming webhook** (off): signed events update a repository at once.
- **Read API v1**: open by itself when the monitor runs as a service, closed for one person ([guide](monitor/docs/API_V1.md)).

### AI (optional)

- **Assistant, summaries and chat** (off): a local model or a provider's API. The key stays in an environment variable.
- **Analysis of new red runs** and **advisor** (each off): the model tells cause, place and what to do for each new real failure, and advises on what the sentinels find, inside its own caps; it never dismisses or changes anything ([guide](monitor/docs/AI.md)).
- **Panel of the AI** (off): a tab with what the AI says (red runs, advice, summaries, answers) and what it spent against its caps, optionally on a wall screen, where writing to it is a separate switch ([guide](monitor/docs/AI.md)).
- **Proposals**: the AI suggests, people decide; it never runs a command by itself ([guide](monitor/docs/ASSISTANT.md)).
- **For outside AI tools**: an MCP server you start (read only by default; planning an action over MCP is off and a person still confirms it in the monitor), a feed, a stream, and two skills ([SKILLS](monitor/docs/SKILLS.md)).

### Teams, phones and service

- **Several accounts**, one process each; files or SQLite ([ACCOUNTS](monitor/docs/ACCOUNTS.md), [STORAGE](monitor/docs/STORAGE.md)).
- **Team mode** (off): users and roles. **Network mode** (off): reach it from another device, with a token.
- **Phone** (off): install the page as an app and pair it with a QR code. A native Android app is **not available**: its repository holds only scaffolding.
- **Service**: official Docker image, Compose and a systemd unit ([guide](monitor/docs/DEPLOYMENT.md)).
- **Public demo**: a static copy with invented data that you can build; nothing publishes it by itself.

### Extend, verify and comply

- **Plugins** (off): two official ones, and signed ones from other people. A signature is not a sandbox, and on Windows and macOS a plugin keeps network access ([guide](monitor/docs/PLUGINS.md)).
- **Secrets** (off): the GitHub token in the system keyring, or read from Vault, SOPS, Bitwarden or a cloud secret store. Tested against fake servers and a development Vault only.
- **Compliance** (off): strict read-only mode (refuses every write to GitHub), a network policy, a report, retention, legal hold and a signed or exported log of actions. The log itself is on. Not a certification ([guide](monitor/docs/COMPLIANCE.md)).
- **Signed releases**: from 2.2.0 the updater checks the signature. An installed 2.1.x does not check it on that first jump ([UPDATE](monitor/docs/UPDATE.md)).
- **Notice of a new version** (on): it never installs by itself.

## What it saves

Using the monitor instead of checking Actions by hand saves time. This is an **estimate, not a measurement**: about **85-95 % of the time spent watching CI and triaging failures** and, as a result, about **15-25 % of the overall productivity of a team** that works on many repositories. It assumes that, without the monitor, someone opens the Actions tab of each repository to see what is red and reads each failed log to find the cause, that failures happen every week, and that watching and triage take roughly a sixth to a third of the working time (the two figures only agree under that assumption). With few repositories, or if nobody watches by hand today, the saving is much smaller.

| Task | Without the monitor | With the monitor | Estimated saving |
| --- | --- | --- | --- |
| Watching every workflow of every repository | Open the Actions tab of each repository, again and again | One page and one list of alerts that update by themselves | 85-95 % |
| Deciding what is really red | Compare runs by eye (cancelled and skipped runs hide failures) | One rule: the last finished run of each workflow on the default branch | 85-95 % |
| Finding the cause of a failed run | Open the run, the job and the log | The alert already names the workflow and the failure, with the lessons that match it | 85-95 % |
| Learning of a failure in time | Notice it later, or when someone tells you | Alerts, notifications and a brief for AI tools | 85-95 % |
| Not repeating a known mistake, security, hygiene and releases ready | Depends on memory and manual reviews | Library of lessons and sentinels | Not quantified |

Method, assumptions and how to measure it in your own use: [`monitor/docs/PRODUCTIVITY.md`](monitor/docs/PRODUCTIVITY.md).

## At a glance

| | |
|---|---|
| **Version** | **2.2.7** · [all releases](https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases) |
| **Needs** | Python 3.11+ and the GitHub CLI (`gh auth login`); nothing else (the terminal view uses the optional package `rich`) |
| **Opens** | a page on `127.0.0.1` only, in eight languages |
| **Writes to GitHub** | never from a sentinel; page and AI actions and batch commands need your confirmation; a few automations exist, all off ([list](#writes)) |
| **Exports** | `ci_red.json`, Prometheus metrics and JSON for Grafana (all off until you switch them on) |

<!-- glance:begin -->

**Measured today** (v2.2.7)

| | |
|---|---|
| **Maturity** | functional |
| **Tests** | 7116 tests, exact, counted by the test runner (`python -m unittest discover -s monitor/tests`) |
| **Settings** | 1366 settings, all with help |
| **Languages** | 8 (English, Spanish, German, French, Italian, Japanese, Chinese, Portuguese) |
| **Tested in the CI on** | ubuntu, windows, Python 3.11, 3.13 |

## Project status

Each line is one part of this repository and the light says how far it is today: what the tests and the CI can show and what has run for real, not what is planned.

🟢 Done and verified · 🟡 Works, with known limits · 🟠 Partly done or not verified yet · 🔴 Not done or not working

| Area | State | What it means here |
|---|---|---|
| Monitor and page | 🟢 | Runs every day on a real account; the tests run in the CI on Ubuntu and Windows. |
| Sentinel (A1..A13) | 🟢 | Runs every day on a real account; its levels and rows are tested with fixtures. |
| Notifications | 🟡 | Tested against simulated servers; not every channel has been tried against the real service. |
| Connection with an AI tool and MCP | 🟡 | The feed, the state, the stream, the hook and the MCP tools are tested with a real server and a simulated client; no independent user has run them yet. |
| Lite edition | 🟡 | Tested in the CI and shares the channels and settings of the complete one; little real use so far. |
| GitHub App, central panel and Low mode | 🟠 | New: tested with simulated servers and files; not yet run for a long time against the real service. |
| Score of each account | 🟡 | Tested with synthetic series, fixtures and simulated servers; it has not been watched for weeks on real accounts yet. |
| Docker image and service mode | 🟡 | The image is built and tested in the CI (non-root, read-only, a revoked login); little time yet as a long-lived service. |
| Team mode and several accounts | 🟡 | Tested with real processes and simulated users; a real team has not used it for long. |
| Storage (files and SQLite) | 🟡 | Tested with both backends and the migrations between them; a database that is months old has not been through an upgrade yet. |
| Linux and macOS | 🟠 | Linux is tested in the CI only; macOS is not tested in the CI for now; the daily use is on Windows. |

<!-- glance:end -->

## Architecture

<p align="center"><img src="images/architecture.svg" alt="Architecture" width="640"></p>

## Start here: which edition?

| If you want... | Start | Port |
|---|---|---|
| to watch what runs and what failed, nothing more (**start here**) | `MONITOR_LITE_GITHUB_ACTIONS` | 8766 |
| the whole account watched for you: alerts, releases, signing, readiness, analytics | `MONITOR_GITHUB_ACTIONS` (with the [sentinel](monitor/docs/SENTINEL.md)) | 8765 |

The console window says which one is running, in its title and in its first line. Not sure yet? `python bin/actions_monitor.py --demo` opens the page with invented data, and `--doctor` checks your installation. [Your first five minutes](monitor/docs/FIRST_STEPS.md)

## Quick start

1. Install Python 3.11 or newer and the [GitHub CLI](https://cli.github.com/), then run `gh auth login`.
2. Download this repository (or the zip of the latest release) and open the `monitor` folder.
3. Start it: Windows `MONITOR_GITHUB_ACTIONS.bat`, Linux `./MONITOR_GITHUB_ACTIONS.sh`, macOS double-click `MONITOR_GITHUB_ACTIONS.command`, or `python bin/actions_monitor.py` anywhere.
4. Open the address it prints (`http://127.0.0.1:<port>`). On first start it creates `actions_monitor.json` from the example.
5. Open **Settings** to set your GitHub account, the ecosystems (groups of repositories by name prefix) and anything else.

> Updating from a version before 1.5.0? [`monitor/docs/MIGRATING.md`](monitor/docs/MIGRATING.md)

## The lite edition

A second, simpler product in the same package: the page of what is running and what failed, without the sentinel. It is for people who only want to watch their runs.

|  | Complete | Lite |
|---|---|---|
| Start | `MONITOR_GITHUB_ACTIONS` (`.bat` / `.sh` / `.command`) | `MONITOR_LITE_GITHUB_ACTIONS` (same three) |
| Port | 8765 | 8766 |
| Tabs | Now, Sentinel, Charts, Repositories, History, Settings | Now, Charts, Repositories, History, a short Settings |
| Header | all the tiles, readiness, signing | running, queued, failures and successes of 24 h, compute minutes, issues, red on main, repositories, allowance, connection |
| Sentinel (alerts, releases, signing queue, readiness, linter) | yes | no: it is not even imported |
| Analytics, notifications, webhook, AI, Prometheus / Grafana outputs | yes; analytics on, the rest off until you switch them on | no: those paths answer 404 |
| Configuration | `actions_monitor.json` | `actions_monitor_lite.json` (created on the first start; the sentinel is off in it) |
| State files | `etag_cache.json`, `analytics_history.json`... | the same names with the suffix `_lite` |

[`monitor/docs/LITE.md`](monitor/docs/LITE.md)

## Screenshots

### The page

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_now_light.png"><img src="docs/screenshots/web_now_dark.png" alt="Now" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_menu_groups_light.png"><img src="docs/screenshots/web_menu_groups_dark.png" alt="The menu in titled groups: Watch, Sentinels, Team, Reports and learning" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_palette_light.png"><img src="docs/screenshots/web_palette_dark.png" alt="The palette on Ctrl+K: a search box for any tab, repository or action" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_update_notice_light.png"><img src="docs/screenshots/web_update_notice_dark.png" alt="The window that announces a newer version" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_ci_light.png"><img src="docs/screenshots/web_sentinel_ci_dark.png" alt="Sentinel: CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_external_ci_light.png"><img src="docs/screenshots/web_external_ci_dark.png" alt="External CI sources: what each one says and why one could not be read" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_collab_light.png"><img src="docs/screenshots/web_sentinel_collab_dark.png" alt="Sentinel: collaboration" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_delivery_light.png"><img src="docs/screenshots/web_sentinel_delivery_dark.png" alt="Delivery sentinel: what is built but not yet delivered" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_supply_light.png"><img src="docs/screenshots/web_sentinel_supply_dark.png" alt="Supply chain sentinel: unpinned actions and wide permissions" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_security_light.png"><img src="docs/screenshots/web_sentinel_security_dark.png" alt="Security sentinel with findings" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_posture_light.png"><img src="docs/screenshots/web_posture_dark.png" alt="Posture report of repositories and organization against OWASP and CIS" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compliance_light.png"><img src="docs/screenshots/web_compliance_dark.png" alt="Compliance report of the installation: each line checked or declared" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_collaboration_light.png"><img src="docs/screenshots/web_collaboration_dark.png" alt="Collaboration views: what waits for a person and what could be done" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_roles_groups_light.png"><img src="docs/screenshots/web_roles_groups_dark.png" alt="Fleet by role of workflow and by group" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_traffic_light.png"><img src="docs/screenshots/web_traffic_dark.png" alt="Downloads and traffic: thirty days of downloads, visits and clones of each repository" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_follow_light.png"><img src="docs/screenshots/web_follow_dark.png" alt="Live view: the runs in progress, job by job and step by step, with their timers" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_screen_group.png" alt="Wall screen of one group" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_proposals_light.png"><img src="docs/screenshots/web_proposals_dark.png" alt="Proposals of the AI that a person decides" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_assistant_chat_light.png"><img src="docs/screenshots/web_assistant_chat_dark.png" alt="Chat with the AI, with read-only tools and the sources it read" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_extensions_light.png"><img src="docs/screenshots/web_extensions_dark.png" alt="Extensions: what runs, with which permissions and what is isolated" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_trend_light.png"><img src="docs/screenshots/web_sentinel_trend_dark.png" alt="Daily trend: one line for each figure" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_fleet_light.png"><img src="docs/screenshots/web_fleet_dark.png" alt="Fleet: every repository at a glance" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_reports_light.png"><img src="docs/screenshots/web_reports_dark.png" alt="Reports" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_report_dialog_light.png"><img src="docs/screenshots/web_report_dialog_dark.png" alt="Save the report of a tab: TXT, PDF or JSON, with the Save as window of the browser" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_theme_midnight.png" alt="The whole page in another theme (Midnight)" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_1080p.png" alt="Wall screen: overview" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_now_1080p.png" alt="Wall screen: right now" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_sentinels_1080p.png" alt="Wall screen: sentinels" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_rotate.png" alt="Wall screen that turns by itself through the three screens" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_midnight.png" alt="Wall screen with the logo of the organization and its own theme" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_alerts_light.png"><img src="docs/screenshots/web_alerts_dark.png" alt="Alerts: every sentinel in one list, with local silences" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_light.png"><img src="docs/screenshots/web_sentinel_dark.png" alt="Sentinel" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_queue_light.png"><img src="docs/screenshots/web_sentinel_queue_dark.png" alt="Signing queue (most urgent first)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_analytics_light.png"><img src="docs/screenshots/web_sentinel_analytics_dark.png" alt="A12 · Analytics: durations, queue time, steps and flaky workflows" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_saved_light.png"><img src="docs/screenshots/web_sentinel_saved_dark.png" alt="Time saved: an estimate in minutes a week, task by task, in the analytics of the CI sentinel" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_charts_light.png"><img src="docs/screenshots/web_charts_dark.png" alt="Charts" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compare_light.png"><img src="docs/screenshots/web_compare_dark.png" alt="Compare periods: this period against the one before" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_repositories_light.png"><img src="docs/screenshots/web_repositories_dark.png" alt="Repositories" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_team_light.png"><img src="docs/screenshots/web_team_dark.png" alt="Team: the health of the repositories, ranked" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_history_light.png"><img src="docs/screenshots/web_history_dark.png" alt="History" width="92%"></picture></p>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_about_light.png"><img src="docs/screenshots/web_about_dark.png" alt="About" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_updater.png" alt="The updater: every published version, to move to any of them" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_updates_light.png"><img src="docs/screenshots/web_updates_dark.png" alt="System menu, Updates: installed and available version" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_help_light.png"><img src="docs/screenshots/web_help_dark.png" alt="Help, searchable and offline" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_basic_light.png"><img src="docs/screenshots/web_settings_basic_dark.png" alt="Settings · Basic: plan, quotas and discovery" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_now_light.png"><img src="docs/screenshots/web_network_now_dark.png" alt="The network mode: the persistent red bar" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_notices_light.png"><img src="docs/screenshots/web_network_notices_dark.png" alt="The bar at the foot: the most important notice and the window with all of them" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_settings_light.png"><img src="docs/screenshots/web_network_settings_dark.png" alt="Settings · the network mode with its warning and the HTTPS proxy name" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_all_light.png"><img src="docs/screenshots/web_accounts_all_dark.png" alt="All the accounts: one card per account" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_one_light.png"><img src="docs/screenshots/web_accounts_one_dark.png" alt="The page of one account, with the switcher" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_live_light.png"><img src="docs/screenshots/web_accounts_live_dark.png" alt="Live view: the webhook receiver and the working mode" width="92%"></picture></p>

<details><summary><b>Settings, sub-tab by sub-tab</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_interface_light.png"><img src="docs/screenshots/web_settings_interface_dark.png" alt="Settings · This browser" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_general_light.png"><img src="docs/screenshots/web_settings_general_dark.png" alt="Settings · General" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_polling_light.png"><img src="docs/screenshots/web_settings_polling_dark.png" alt="Settings · Refresh and limits" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_cache_light.png"><img src="docs/screenshots/web_settings_cache_dark.png" alt="Settings · Reads and cache" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_quota_light.png"><img src="docs/screenshots/web_settings_quota_dark.png" alt="Settings · Quota" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_sentinel_light.png"><img src="docs/screenshots/web_settings_sentinel_dark.png" alt="Settings · Sentinel" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_surface_light.png"><img src="docs/screenshots/web_settings_surface_dark.png" alt="Settings · Surface checks (A10)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_readiness_light.png"><img src="docs/screenshots/web_settings_readiness_dark.png" alt="Settings · Readiness (A11)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_paths_light.png"><img src="docs/screenshots/web_settings_paths_dark.png" alt="Settings · Folders and files" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_outputs_light.png"><img src="docs/screenshots/web_settings_outputs_dark.png" alt="Settings · Outputs for other tools" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_ai_light.png"><img src="docs/screenshots/web_settings_ai_dark.png" alt="Settings · External AI for the sentinel" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_webhook_light.png"><img src="docs/screenshots/web_settings_webhook_dark.png" alt="Settings · Incoming webhook" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_notify_light.png"><img src="docs/screenshots/web_settings_notify_dark.png" alt="Settings · Notifications" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_analytics_light.png"><img src="docs/screenshots/web_settings_analytics_dark.png" alt="Settings · Analytics" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_lint_light.png"><img src="docs/screenshots/web_settings_lint_dark.png" alt="Settings · Workflow linter" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_console_light.png"><img src="docs/screenshots/web_settings_console_dark.png" alt="Settings · Terminal view" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_advanced_light.png"><img src="docs/screenshots/web_settings_advanced_dark.png" alt="Settings · Advanced (opt-in)" width="92%"></picture></p>

</details>

<details><summary><b>Console tools</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_read_report_light.png"><img src="docs/screenshots/console_read_report_dark.png" alt="read_report.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_migrate_state_light.png"><img src="docs/screenshots/console_migrate_state_dark.png" alt="migrate_state.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_plan_light.png"><img src="docs/screenshots/console_plan_dark.png" alt="gha_dispatch_all.py plan" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_lint_light.png"><img src="docs/screenshots/console_lint_dark.png" alt="lint_workflows.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_tui_light.png"><img src="docs/screenshots/console_tui_dark.png" alt="tui.py" width="92%"></picture></p>

</details>

<details><summary><b>The lite edition</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_now_light.png"><img src="docs/screenshots/web_lite_now_dark.png" alt="lite · Now" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_charts_light.png"><img src="docs/screenshots/web_lite_charts_dark.png" alt="lite · Charts" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_history_light.png"><img src="docs/screenshots/web_lite_history_dark.png" alt="lite · History" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_settings_light.png"><img src="docs/screenshots/web_lite_settings_dark.png" alt="lite · Settings" width="92%"></picture></p>

</details>

Each picture follows the light or dark theme of your GitHub page.

*Demo data: the repositories and names in the pictures are invented.*

## Settings

Everything lives in `actions_monitor.json` (created from `monitor/assets/examples/actions_monitor.example.json`). The **Settings** tab edits only a fixed list of keys, validated, with a backup before each save; tokens and secrets are never shown or written to that file. Ecosystems, build targets and batch profiles are separate files you point to (`ecosystems_file`, `targets_file`, `profiles_file`), with neutral `*.example.json` templates. Full reference: [`monitor/docs/SETTINGS.md`](monitor/docs/SETTINGS.md).

## Outputs for Grafana and dashboards

All off by default, local only (`127.0.0.1`) and with no extra token. When enabled in Settings you get `/metrics` (Prometheus format), `/api/outputs/grafana.json` and `/api/outputs/dashboard.json`, plus an importable Grafana dashboard in [`monitor/docs/grafana`](monitor/docs/grafana). Details: [`monitor/docs/OUTPUTS.md`](monitor/docs/OUTPUTS.md). The format of `ci_red.json`: [`monitor/docs/CI_RED_SCHEMA.md`](monitor/docs/CI_RED_SCHEMA.md).

## Security

- **This computer only** by default: it listens on `127.0.0.1` and refuses other `Host` or `Origin`. The network mode (off) asks for an access token on every request; it is plain HTTP unless you add TLS, so never expose it to the Internet.
- **No stored token** by default: it asks your own `gh`. Keeping a token in the monitor is optional and off.
- **Writing to GitHub**: exactly the cases under [What can write to GitHub](#writes). Strict read-only mode refuses all of them.
- **Team mode** (off): login, roles, lock-outs and an audit of the accesses ([DEPLOYMENT](monitor/docs/DEPLOYMENT.md), [ACCOUNTS](monitor/docs/ACCOUNTS.md)).
- **Limits**: plugins of other people are programs you trust; redaction cannot recognise every secret; there is no encryption at rest.

## Tests

They need no network and no extra package:

```
python -m unittest discover -s monitor/tests
```

## Repository structure

<p align="center"><img src="images/repository-structure.svg" alt="Repository structure" width="100%"></p>

```
TOOLS-GITHUB-ACTIONS-MONITOR/
├── monitor/                            the program
├── docs/                               architecture, screenshots, roadmap
├── tools/                              pictures, guides and demo
├── deploy/                             image, compose, systemd
├── images/                             banner and pictures
├── .github/                            CI and issue forms
├── CHANGELOG.md                        changes per version
├── LICENSE NOTICE AUTHORS              licences and author
├── CONTRIBUTING.md SECURITY.md         how to help, report
├── SUPPORT.md CODE_OF_CONDUCT.md       support and conduct
└── monitor/
    ├── MONITOR_GITHUB_ACTIONS.*        the launchers (double click)
    ├── MONITOR_LITE_GITHUB_ACTIONS.*   the lite edition (no sentinel)
    ├── BATCH_GITHUB_ACTIONS.*          the batch tools menu
    ├── src/                            the importable package
    ├── assets/                         examples, the page, languages
    ├── bin/                            the short commands (read_report, monitor_cli ...)
    ├── tests/                          offline tests
    ├── docs/                           guides, quickstarts, schemas, Grafana
    ├── skills/                         the two skills for AIs
    └── tools/                          release and migration scripts
```

## Documentation

- [`monitor/docs/SETTINGS.md`](monitor/docs/SETTINGS.md): every setting
- [`monitor/docs/OUTPUTS.md`](monitor/docs/OUTPUTS.md): metrics, Grafana and exports
- [`monitor/docs/CI_RED_SCHEMA.md`](monitor/docs/CI_RED_SCHEMA.md): the format of ci_red.json
- [`monitor/docs/CI_RED_BRIDGE.md`](monitor/docs/CI_RED_BRIDGE.md): carrying ci_red.json to a dashboard
- [`monitor/docs/WEBHOOK.md`](monitor/docs/WEBHOOK.md): the incoming webhook
- [`monitor/docs/CHATOPS.md`](monitor/docs/CHATOPS.md): read-only chat commands for Slack and Discord
- [`monitor/docs/SOUNDS.md`](monitor/docs/SOUNDS.md): one sound for each kind of event
- [`monitor/docs/UPDATE.md`](monitor/docs/UPDATE.md): the updater: move to another version and migrate the configuration
- [`monitor/docs/OPS.md`](monitor/docs/OPS.md): Operating the installation: complete backup, restore, scheduled copy, purge on demand, the doctor and its exit codes, systemd and Docker appliance
- [`monitor/docs/LITE.md`](monitor/docs/LITE.md): The lite edition
- [`monitor/docs/COMPLETE_INDIVIDUAL.md`](monitor/docs/COMPLETE_INDIVIDUAL.md): Complete edition for one person
- [`monitor/docs/COMPLETE_SERVICE.md`](monitor/docs/COMPLETE_SERVICE.md): Complete edition as a service
- [`monitor/docs/COMPLETE_TEAM.md`](monitor/docs/COMPLETE_TEAM.md): Complete edition for a team
- [`monitor/docs/API.md`](monitor/docs/API.md): The API for clients
- [`monitor/docs/API_V1.md`](monitor/docs/API_V1.md): The read API v1, step by step
- [`monitor/docs/ASSISTANT.md`](monitor/docs/ASSISTANT.md): The assistant: fixed read-only questions to your AI
- [`monitor/docs/NOTIFICATIONS.md`](monitor/docs/NOTIFICATIONS.md): notifications and the adapter contract
- [`monitor/docs/SKILLS.md`](monitor/docs/SKILLS.md): the two skills for AIs, how they are made and how to install them
- [`monitor/docs/EXTRAS.md`](monitor/docs/EXTRAS.md): optional extras - the log of the failed step and a read-only token of the GitHub App
- [`monitor/docs/SCREENS.md`](monitor/docs/SCREENS.md): sizes, orientation and several screens
- [`monitor/docs/LESSONS.md`](monitor/docs/LESSONS.md): the book of failures, the library of lessons and the brief before a push
- [`monitor/docs/AI.md`](monitor/docs/AI.md): the AI assistant: providers, safety and actions
- [`monitor/docs/ANALYTICS.md`](monitor/docs/ANALYTICS.md): analytics, conditional reads and the lost connection
- [`monitor/docs/CONSOLE_TOOLS.md`](monitor/docs/CONSOLE_TOOLS.md): the workflow linter and the terminal view
- [`monitor/docs/DEPLOYMENT.md`](monitor/docs/DEPLOYMENT.md): running it as a service (the official image, Compose, systemd), behind a proxy, when GitHub revokes the login, permissions
- [`monitor/docs/LAYOUT.md`](monitor/docs/LAYOUT.md): the folders of the monitor, the move from 1.8.1 and the map for the AIs
- [`monitor/docs/QUICKSTART_en.txt`](monitor/docs/QUICKSTART_en.txt): first steps, in eight languages
- [`monitor/docs/FIRST_STEPS.md`](monitor/docs/FIRST_STEPS.md): your first five minutes
- [`monitor/docs/SENTINEL.md`](monitor/docs/SENTINEL.md): the sentinel and its checks A1-A13
- [`monitor/docs/COLLAB.md`](monitor/docs/COLLAB.md): the Collab sentinel, the Alerts tab and the silences
- [`monitor/docs/SENTINEL_SECURITY.md`](monitor/docs/SENTINEL_SECURITY.md): The Security sentinel: Dependabot, code scanning, secrets, branch protection, workflow permissions and CODEOWNERS, and what it could not check
- [`monitor/docs/SENTINEL_SUPPLY.md`](monitor/docs/SENTINEL_SUPPLY.md): The Supply chain sentinel: unpinned actions, moving branches, wide or missing workflow permissions and pull_request_target with a checkout, and what it could not read
- [`monitor/docs/SENTINEL_DELIVERY.md`](monitor/docs/SENTINEL_DELIVERY.md): The Delivery sentinel: unreleased entries, tags without a release, releases without notes or files, versions that disagree and pins behind a shared contract, and what it could not read
- [`monitor/docs/AUDIT_LOG.md`](monitor/docs/AUDIT_LOG.md): The log of actions: who changed what, the chain of hashes, who reads it and the settings
- [`monitor/docs/HEALTH.md`](monitor/docs/HEALTH.md): The health of a repository and of the team: what it is made of, the Team tab, the deep links and the API
- [`monitor/docs/REPORT_SCHEDULE.md`](monitor/docs/REPORT_SCHEDULE.md): Scheduled reports: the score, what changed, the repositories that need a person and the open alerts as HTML and Markdown, the schedule and the files
- [`monitor/docs/CLI.md`](monitor/docs/CLI.md): the command line as a client of the monitor
- [`monitor/docs/CLI_OPERATOR.md`](monitor/docs/CLI_OPERATOR.md): the command line for the operator: formats, watch, completions and exit codes
- [`monitor/docs/KIOSK.md`](monitor/docs/KIOSK.md): the monitor on a TV or a wall
- [`monitor/docs/ACCOUNTS.md`](monitor/docs/ACCOUNTS.md): several accounts, one process each
- [`monitor/docs/QUOTAS.md`](monitor/docs/QUOTAS.md): quotas and plans of GitHub
- [`monitor/docs/MODES.md`](monitor/docs/MODES.md): working modes: normal, fast and turbo
- [`monitor/docs/EXTERNAL_CI.md`](monitor/docs/EXTERNAL_CI.md): External CI sources, read only: Buildbot, GitLab CI, Jenkins, Azure Pipelines
- [`monitor/docs/PLUGINS.md`](monitor/docs/PLUGINS.md): Plugins (off by default), their packages, isolation, and reading the token from a secret store
- [`monitor/docs/POSTURE.md`](monitor/docs/POSTURE.md): Posture of repositories and organization, read only
- [`monitor/docs/COMPLIANCE.md`](monitor/docs/COMPLIANCE.md): Compliance: strict read-only mode, network policy, report, retention and legal hold, signed and exported log of actions
- [`monitor/docs/TRAFFIC.md`](monitor/docs/TRAFFIC.md): Downloads and traffic
- [`monitor/docs/FOLLOW.md`](monitor/docs/FOLLOW.md): Runs in progress, followed live
- [`monitor/docs/ECOSYSTEM_TOOLS.md`](monitor/docs/ECOSYSTEM_TOOLS.md): The tools around the monitor and how far each is supported
- [`monitor/docs/EDITIONS.md`](monitor/docs/EDITIONS.md): Complete and Lite: what is in each edition
- [`monitor/docs/COLLABORATION.md`](monitor/docs/COLLABORATION.md): Collaboration views and optional actions on GitHub
- [`monitor/docs/FLEET_APIS.md`](monitor/docs/FLEET_APIS.md): Fleet by role and group, CCTray and security APIs, report digest, demo site
- [`monitor/docs/AI_CONNECTION.md`](monitor/docs/AI_CONNECTION.md): Connect an AI tool: everything the monitor says, as signals, in the brief, the endpoint, the MCP tools and the hook
- [`monitor/docs/AI_SETUP_PROMPT.md`](monitor/docs/AI_SETUP_PROMPT.md): Set up the monitor with an AI: a prompt to paste into your AI assistant that installs it, asks what you want and writes the configuration
- [`monitor/docs/QUOTA.md`](monitor/docs/QUOTA.md): More quota, less spending: Low mode, the central panel, a GitHub App and how to share the allowance
- [`monitor/docs/SCORE.md`](monitor/docs/SCORE.md): The score of an account: parts, states, API, the chip in the header, the alert and the settings
- [`monitor/docs/COMPARE.md`](monitor/docs/COMPARE.md): Comparing periods: this period against the one before, the figures, the calendar filter, the states without a number, the API, the command and the settings
- [`monitor/docs/STORAGE.md`](monitor/docs/STORAGE.md): Storage and retention: files or SQLite, backup, migration and what is kept
- [`monitor/docs/ADVANCED.md`](monitor/docs/ADVANCED.md): Advanced features (all off by default)
- [`monitor/docs/AI_ALERTS.md`](monitor/docs/AI_ALERTS.md): Alerts for AIs: the feed, the brief, the hook and the stream
- [`monitor/docs/AUDIT_PACKAGE.md`](monitor/docs/AUDIT_PACKAGE.md): Package for the auditor
- [`monitor/docs/LARGE_ACCOUNTS.md`](monitor/docs/LARGE_ACCOUNTS.md): Large accounts: hundreds of repositories
- [`monitor/docs/ORGANIZATIONS.md`](monitor/docs/ORGANIZATIONS.md): Organizations and big accounts
- [`monitor/docs/PRODUCTIVITY.md`](monitor/docs/PRODUCTIVITY.md): what the monitor saves: an estimate, its assumptions and how to measure it

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). Report bugs and ideas with the issue forms; report security problems as described in [SECURITY.md](SECURITY.md).

## Author

Written by **JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## License

The code is GPL-3.0-or-later; the documentation is CC BY-SA 4.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
