<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

# Roadmap

What has shipped, what comes next and what is only an idea, in that order of certainty. They are directions, not commitments; an issue or a pull request is the best way to move one forward.

## Where the monitor is now

Version 2.2.8. The lite edition shows what runs and what failed. The complete edition adds three sentinels (CI, Collab and Security), one list of alerts, several accounts and a team with roles, the score of each account, the health of each repository and of the team, scheduled reports, a log of actions, notifications (ntfy, Teams, e-mail and Apprise), an optional AI assistant with presets of compatible services, the service mode with Docker, and a page for every size of screen from a phone to 4K. Releases are signed from this version on, and plugins, external CI sources, posture checks, collaboration and fleet views, a strict read-only mode and a compliance report are there, all off until you switch them on.

## Planned, in this order

Each version carries only real content: a version with nothing real to add is skipped and never published empty. Nothing here is claimed as proven on live services unless its guide says so.

What the optional parts of 2.2.0 have not been tried against (real external CI servers, real organizations, real AI providers, signing and attestations over several releases) is proved or corrected in the versions that follow.

The monitor's own workflows keep to what the hygiene sentinel will ask of others: actions pinned to a commit, the least permissions and a time limit on every job.

## Done in 1.8.2 to 2.2.8

### 2.2.8 - Fewer writes, and batches and updates that do not surprise

The monitor writes far less to the disk. A batch of workflows asks for confirmation before it fires and never fires a build twice, an update that died half way can be undone, a leaked credential is no longer written to disk and a commit with many checks is no longer read as green. An answer of the AI cut by the provider is now marked, and testing its connection respects the budgets.

### 2.2.7 - A quiet processor with the page open

The monitor no longer keeps a processor busy while the page is open: it cleans each lesson, alert and line of the book of failures once instead of on every answer, and one refresh of the feed builds the picture of the CI sentinel once. What is hidden stays the same, and an edited lesson or another language shows at once.

### 2.2.6 - The built-in AI analyses and advises

The built-in AI can now analyse each new real red run by itself and advise on what the sentinels find, with its own caps, a check of the line it quotes and your vote on each answer. Both are off by default and never dismiss or change anything. Over MCP, ai_explain now needs --allow-ai. Also fixed: the Anthropic provider with the current models, the free chat reading with its tools, more secrets hidden before any text leaves, runners that never took a job and alerts that stayed red after being closed.

### 2.2.5 - Fewer false alarms and honest readings

Corrections found while using 2.2.4 every day. A queued run that GitHub lost is no longer reported as stuck and one that cannot be cancelled can be set aside, releases of site repositories and repositories with Actions switched off are no longer flagged, the actions card reads the default branch of the remote instead of a local clone, the brief for AI tools keeps real reds apart from the rest and a cut connection is not counted as a failure of the monitor. New, to use if you want them: repositories left out of the hygiene card and a filter of the alerts by repository name.

### 2.2.4 - Fixes to the workflow linter, privacy and honest readings

Security and honesty fixes after 2.2.3. If you use the 2.2.3 workflow linter on Windows, update: external checkers could be run from the folder being analysed, with your credentials. Also: the linter follows no link out of the folder, viewers never learn private repositories, one visitor behind a proxy cannot take every connection, and what was never read is no longer shown as clean or green. Behaviour changes: stricter linter verdicts (unknown instead of clear), some regular expressions are now refused, backups no longer carry paired devices (pair again), and new default values for what you never set (refresh 120 s, quiet repositories 1200 s, 8 workers, floor of 1500 requests).

### 2.2.3 - Everything since 2.2.1: a workflow linter, live runs and safer defaults

Everything built since 2.2.1 (the 2.2.2 block is inside this version). A workflow linter with over 100 optional rules that read your workflows safely (attack paths, pinned actions and image digests, OIDC identities, a lockfile, your own rules, baseline and policy as code), runs in progress followed live, paired phones that only read by default, remote access that is safer by default with an exposure verdict, viewers who never see private repositories, a strict script policy for the page, skills for AIs rewritten for what is new, an updater that installs nothing unsigned unless told to, release drafts published only when their signatures verify, and far fewer false alarms and restarts. To know: with a single user, approving a proposal of the AI needs ai.actions.second_person set to same_user_again.

### 2.2.1 - Corrections after a review of 2.2.0 and its real use

Version 2.2.1 has no new function. What was not looked at is no longer shown as fine, there are far fewer false alarms (slow workflows, security alerts already closed, tags, informative rows), and the team approvals, the traffic history, the updater, the plugins, the strict read-only mode and the log of actions are hardened. The detail is in the changelog.

### 2.2.0 - Signed releases, optional parts for larger setups and a page that fits a phone better

Version 2.2.0 brings together everything planned for 2.1.9 and 2.2.0. Releases are signed and the updater checks the signature; a window announces newer versions; two bills of materials and attestations go with each release. All off until you switch them on: signed plugins and secret stores, proposals of the AI that people decide, external CI sources read only, posture checks, collaboration views with confirmed actions, fleet views and APIs, a strict read-only mode and a network policy, a compliance report, retention with legal hold and a signed log of actions. A repository is told apart by source, owner and name, the Settings groups are a list on the left and the page works again on a phone held sideways. It also keeps, if you switch it on, a history of downloads and traffic on your computer, and About has a voluntary, public link to say that you use it.

### 2.1.8 - A review of 2.1.7: honest sentinels, working approvals of AI proposals, stricter network access, a proxy tunnel and a safer release image

Version 2.1.8 adds no new function: it corrects what a review of 2.1.7 found. The CI sentinel is no longer green when the list of runs may hide a workflow; approving or rejecting a proposal of the AI works; a revoked device loses the streams it had open; connections have a time and a number limit; the proxy tunnel works; going back no longer runs over an update in progress; the container image is only published from a tag; and the screens, the kiosk, the command line and the documentation say what the program does.

### 2.1.7 - Screens and kiosks that keep up, a phone view, real-time delivery and recovery, scale and observability, honest sentinels and a release chain with immutable releases

Version 2.1.7 brings together everything planned for 2.1.6 and 2.1.7. By theme: screens and kiosks (reload on a new version, a Fleet screen, density, palette, contrast, overscan, print and save of a report); phone and PWA (install as an app, compact view, QR pairing, palette and shortcuts); real-time and recovery (webhook queue, WebSocket without a public address, GitHub status, heartbeat); scale and observability (histograms, allowance by bucket, OpenTelemetry, workspaces, cost and carbon); the command line and the AI (formats, watch, doctor, proposals with approval, alerts history); the Sentinels, with honest reads and no false findings; and the release chain (immutable releases, a zizmor job, an updater that keeps copies and a log).

### 2.1.5 - A complete configuration, records and caches that cannot be fooled, an assistant of fixed questions, a read API with a contract and a richer daily trend

The example file carries every setting and the Settings tab shows a default for all of them; the configuration file is checked when the monitor starts. Every record the monitor keeps carries the version of its schema and, after a restart, the page shows the last picture at once. The sentinels have a time ceiling, the audit of accesses is written under the lock of the operating system, the cache of conditional reads belongs to the credential that read it and a listing that comes back empty is never believed. Optional switches look at the runs that are still going, judge the webhook repository by repository and let a monitor under a systemd user service be updated from the page. The update shows its progress as events and is tested end to end. The assistant gets a guide of its own, fixed read-only questions, an air-gapped mode that can be proved and the origin of the figures of a model; the read API has a complete OpenAPI document, a contract suite and a version header. The Daily trend has more figures, release marks, thresholds and a copy as an image, and each signal of the sentinel panels has its own card.

### 2.1.3 - Help on every setting, a tab for Yesterday vs today, a harder Updates menu and panels that no longer overlap

The Settings tab shows a tooltip on every setting with what it does, its range or values, its default and what a switch does on and off. Yesterday vs today has a menu entry of its own. The Updates menu pauses after a run of failed attempts, says why an update is blocked and reads its progress file only when it is a plain small file, the workflow linter cuts hostile files, the guides are checked for the same structure in the eight languages, and the folding panels of the Sentinel tabs no longer paint one over another.

### 2.1.2 - The monitor updates itself from a menu, compares a period with the one before, and the unfolded panels reach the bottom

The Updates menu (Complete edition) shows the installed version and the published ones with their notes, applies an update with a copy first, a check of the zip against SHA256SUMS, the migration of the configuration and a restart, and goes back with one click when the new version does not start; the stand-alone updater stays as the way back. The comparison puts a period next to the one before it, with honest states when a figure cannot be told, a what-changed report, a route, a command, a section of the Charts tab and an optional section of the scheduled report. The files that several processes write use the lock of the operating system, the unfolded panel of a Sentinel tab reaches the bottom of its box, starting the monitor from the updater no longer opens a console window for every git and gh call, and the architecture picture shows what the monitor has become.

### 2.1.1 - Two new sentinels, one for the supply chain and one for delivery, and a stricter release gate

Two new sentinels, off by default and in the Complete edition only, read what a repository builds and what it delivers without writing anything to GitHub: the supply chain one checks the workflow files for unpinned actions, moving branches and wide or missing permissions, and the delivery one compares releases, tags, the changelog, the version files and the pinned versions. The doctor now shows in red an incoming webhook that has no secret, the webhook coverage no longer stays live when the clock is set back, and the release gate compares the content of every file of the zip with the commit, accepts a complete green run by the count that unittest gave and can say how far its suites are.

### 2.1.0 - Wall screens with a theme, a logo and a rotating mode, a backup you can restore, and an updater

The wall screens wear the theme of the product and can carry the logo of the organization; one window can turn through the three screens and jump to a new red; the overview shows the map of the fleet by groups; a failing Dependabot update is an alert of its own; and every kind of event has its sound on this computer too. The installation can be copied whole, verified and restored, on a schedule if you wish, the doctor checks the operation with exit codes that do not change and a purge can be run on demand. The updater moves an installation to any published version, copies it first and goes back if something fails. The release gate names the tests that fail and accepts a green run it has already seen, the status labels of the detail panels stay on one line, the links of the page are checked by reading the address, and the guide of the container says how to open the first session.

### 2.0.9 - A safer independent audit, menus with groups, a sound for each kind of event and read-only chat commands

The independent audit hardened the monitor: the access token no longer travels in the address by default, a silence by pattern no longer silences what is not a workflow, the cleaner of text catches more forms of a real log, a header with a secret never follows a redirect, a webhook delivery is checked and cannot be replayed, and a provider on the internet or on a private address needs its own switch. The menu on the left has titled groups, each kind of event has its own sound, read-only commands answer in Slack and Discord (off by default), the wall screens follow the language of the main page, and the integrated AI has one budget that also counts the active notice. The log of actions can be made a condition of the actions and keeps a number of rotated files you choose, a cycle counts once for all the stages of the sentinel, and a workflow for the audit of the container image, with the faults it found in the container, is part of the version.

### 2.0.8 - A safer webhook secret, check runs and a guide to set the webhook up (the closing version of the fourth phase)

The shared secret of the incoming webhook only travels in the environment (or in a file the setting names), the webhook also takes check run events, the Live view says how much of the time the events cover, and a guide in eight languages (`docs/WEBHOOK.md`) sets the webhook up in GitHub step by step. The studies of real accounts add three rows: a workflow whose file was deleted is not one you can enable, a fork that was never pushed is not recently pushed, and the runner `codspeed` is recognised as a paid third-party runner. The documents no longer say that macOS runs in the CI. This is the version that closes the fourth phase: a stabilization version that comes before the audit.

### 2.0.7 - A read API for clients, the original repository of each fork and workflows switched off by hand

A read API under `/api/v1/` for clients (`me`, `repos` and `openapi`, off by default, with a frozen contract); an optional follow of the original repository of each fork (`upstream.enabled`, off by default, with a limit of requests an hour); and a workflow that the owner switched off by hand is no longer a red but is told apart (`ci.disabled_apart`).

### 2.0.6 - Three wall screens, drawn and off by default

The three wall screens are drawn: Overview (score, fleet lamps, charts, heat map, runners and the allowance), Right now (running runs, queue, approvals, recent failures and a live line) and Sentinels (a card for each sentinel with an animated radar). The page draws every chart itself, a new failure flashes once and calms down, nothing moves for who asked for less motion, everything shifts a little every minute against burn-in, the page can dim at night, one window can turn through the three pages, and a browser test checks them in 1080p, 4K and turned in the eight languages. The screens are off by default (`screens.enabled`), and the README and the guide of the screens now show them.

### 2.0.5 - Fewer false reds, dormant repositories and questions that show in full screen

A red now counts by where the event came from: the workflows GitHub makes for itself (`dynamic/`) are neither red CI nor files, the lookup of a hidden workflow obeys the same origin rule, runs queued for days are told apart as a ghost queue (7 days by default), and a red nobody attends to ages after 30 days and becomes inactive; dormant and inactive repositories are a state of their own, neither green nor red; forks enter the hygiene, the lint and the score only when they have a CI of their own in the last 90 days; the protection of the default branch is judged by what is in force by default, from every public source; and the five confirmations of the page use a dialog of the page that shows in full screen.

### 2.0.4 - A model for each task, independent menus and a help that opens the right topic

The AI of the monitor can use a model for each kind of task, a chain of fallbacks when the main model fails and a budget for each model, all off until written in the settings; Alerts, Reports and Lessons are three independent entries of the menu, each with its own panel, badge, help topic and address; the History tab keeps one count instead of piling up copies at every refresh; the button "Help of this tab" opens the topic of the open tab in every tab; and the tests of the browser skip cleanly when the tools folder is not there.

### 2.0.3 - Large accounts, fewer false reds, linting without clones and safer storage

A fleet view, paginated lists, a budget of requests and an honest coverage of the list of runs for accounts with hundreds of repositories; a red counts only when the repository itself caused it, and runs that wait for an approval, abandoned workflows, workflows that only react to issues, the merge queue and maintenance branches each get the right place; the workflow linter and the surface checks work through the API or a sparse clone without cloning; the models of the AI provider are read and checked, and every link of the page goes through the address filter; the locks and the log of actions are safer on Windows and the score ledger is never written over; wall screens for a monitor or a TV, off by default; the tests of the repository no longer run on macOS for now.

### 2.0.2 - Safer logs, cleaner AI text and a fairer score

Everything an AI can read goes through one cleaner that knows more forms of a secret, the integrated assistant keeps its key and no longer follows redirects or proxies, the log of actions is one chain in one file for each account and cannot be read by a viewer, the image and the processes of the accounts no longer carry secrets, the score penalizes a failure that is never fixed and no longer counts an unreadable source as clean, and a long list of fixes for storage, backups, migration, the terminal views and the launcher.

### 2.0.1 - Packaging and a missing key

The published zip now carries the AI presets file and every other data file of the package, and the release gate fails when one is missing from the zip; the all-accounts page no longer shows an untranslated state key, and a test checks that every key the page uses exists in the eight catalogues.

### 2.0.0 - Maturity

The read API and the public interfaces are frozen: a contract file with the keys and types of every read endpoint and the error codes, a suite of tests and a tool that check it against any running monitor, a test that fixes the fields of an alert and the methods of a sentinel and a storage, and one guide for each use (lite, one person, service, team) and for the clients of the API, in eight languages. The versions 1.9.6 to 1.9.9 had nothing real to add after the closing reviews and were skipped.

### 1.9.5 - Live events stream

A stream of the live events of the incoming webhook for clients and wall screens that cannot poll, off by default, read only, with a limit of listeners and a time limit for each one.

### 1.9.4 - AI presets

A table of twelve hosted services and six local servers that speak a protocol the monitor already knows, a selector in the AI settings that fills the address, the name of the variable of the key and an example model, local servers that work without a key, and the addresses of the main services read in their public documentation.

### 1.9.3 - Scheduled reports and audit log

Report templates in HTML and Markdown (PDF optional) with the score, the top alerts and the changes, a scheduler, and an append-only audit log of who did what and when, with no secret in it. Optional, in the same release: a "release ready / blocked" view with the last green commit of each repository.

### 1.9.2 - Repository health and team health

A health view of each repository (CI, issues and pull requests, security, readiness for a release, activity) and one of the team with ranking, totals and filters; pages for both with deep links for wall screens. Optional, in the same release: a panel of nightly benchmarks against a budget (median against a baseline per class of machine) and a panel of software bills of materials and attestations of each release.

### 1.9.1 - Security sentinel

The third sentinel: Dependabot, code scanning, secret scanning, branch protection, workflow permissions and code owners, with rules by kind of signal, the same filter in the Alerts tab and a penalty in the score for open critical alerts. Optional, in the same release: workflow hygiene (actions that are not pinned to a commit, jobs without a time limit, workflows without permissions or without concurrency, dangerous use of pull_request_target), built on the workflow checker the project already has.

### 1.9.0 - One score

Collectors of metrics per account and per sentinel (success rate, duration, time to recover, throughput), a score engine with thresholds you can change, a trend against the previous period, snapshots kept in the storage, a score widget with a sparkline, alerts when the score drops, and a command line verb that prints it.

### 1.8.4 - Stabilization

No large features. Isolation between accounts, the page, the storage, login and roles, notifications, a GitHub that fails now and then, start after an interrupted migration, recovery after a kill, a wider doctor, the places that write to GitHub, logs without tokens, a security checklist of team mode, and documents that agree with the behaviour. The series goes on to 1.8.9 only if needed.

### 1.8.3 - Notifications per user

Preferences per user (channel, sentinel, lowest level), a dispatcher that resolves who is told from the preferences and the roles, channels as simple plugins, and digests of the alerts not yet read. Also: a report of the time jobs wait in the queue for each runner, and a job skipped because of the paths it watches is shown apart from a red job.

### 1.8.2 - Official Docker image and service mode

A multi-stage image with a non-root user, volumes for data and configuration, documented environment variables, a compose example with an optional reverse proxy and TLS, a systemd unit for those who prefer a classic install, and a deep health check that fails when the supervisor or the cycle of an account is stuck. A credential that GitHub revokes or lets expire marks only that account as blind, raises a critical system alert and can be replaced without restarting the supervisor. Backup, upgrade and first start as a service are documented; the page says whether it listens on this computer, on the network or behind a proxy; the command line works against a remote monitor. The lite edition stays local.

## Done in 1.8.0

Everything listed here shipped in the 1.8 series and is tested; nothing is claimed as proven on live services.

- A new folder layout (the package in `src/`, the page, the examples and the languages in `assets/`), with a migration tool that moves an old flat installation without deleting anything.
- A storage layer behind one interface, with the file backend that keeps the layout of `accounts/<id>/`, atomic writes and backups that any backend can restore.
- An optional SQLite backend (off by default), one database per account, versioned migrations, a busy timeout that can be set, and tools to move the state between the file backend and SQLite in either direction with a dry run first.
- The history of changes is translated in the eight languages back to 1.0.0, and a test keeps it complete.
- Retention and rotation of the history (events and analytics kept for a number of days, delete or archive, one audit line per pass, a size warning in the doctor; the state of the sentinels and the configuration are never touched).
- Network mode: the lock-out brakes again before the token is looked at, a declared reverse proxy is never taken for this computer, remote reads of the settings are limited to what a remote client may change, and the deployment guide has the full recipe.
- The AI feed is cleaned field by field, only GitHub addresses of closed shapes pass, and the hook hands over no log text, only the repository, the workflow, the result and the link.
- Identity reads are always the user's, a read is judged on a white list, and the token file of the second account stays inside the accounts folder.
- A smoke test of the page in a real browser turns the CI red when a tab breaks or a function is defined twice.
- A one-line bottom bar that says only what the boxes at the top do not, a brief for the AI tools and a log that agree with a running monitor, a page that shows when it is out of step with the monitor, and a sound that can be unlocked with one click and survives a reload.
- An optional read of quiet repositories through GraphQL (off by default) with its accounting.
- The active notice to an external AI (off by default, a first confirmation per provider, only the redacted fields of a closed list, a cap of calls and of cost an hour, the key by the name of a variable, and the AI never runs an action).
- The terminal application edits lists and maps.
- Team mode (off by default): users, roles (admin, maintainer, viewer) and sessions kept in the storage, a login page, a Bearer token for clients that are not a browser, stable JSON errors and a recovery of an administrator from the console of this computer. Individual mode keeps working without a login and the lite edition never has one.
- A livelier page: animated icons, status bulbs whose motion follows their state, answers to hover, focus and click, all of it off with reduced motion and light in the lite edition.

## Done in 1.7.9

### Fixed

## Done in 1.7.8

### Added

## Done in 1.7.7

### Added

## Done in 1.7.6

The connection between the monitor and an AI tool: the feed always agrees with the page, each alert says why it is red, a stream and three MCP tools push the news, a command installs the gate script, the bar shows whether an AI is connected, and every state file is private to its owner.

## Done in 1.7.5

The command line takes the access token under its own name, the network mode is safer by default (the address of the computer is hidden from the network, the old ?access= address can be turned off, notification destinations on the local network are refused, a warning about plain HTTP), times for people use your own time zone, an alert can be silenced until the item changes, and the counts and checks that gave wrong answers are corrected.

## Done in 1.7.4

A bar at the foot of the page with the most important notice (and a window with all of them), the connection, the allowance, the last read, the mode, the address and the clock; a full screen button; Repositories and History tables that sort by one or several columns with the columns of your choice; `bin/monitor_cli.py`, the command line as a client of the running monitor (`status`, `health`, `alerts`, `accounts`, `live`, `doctor`) with `--json` and stable exit codes, and its guide in eight languages; the changelogs checked to be in order, the README of the package without a history inside, and the pictures drawn again.

## Done in 1.7.3

A second sentinel for issues and pull requests (Collab, off by default, read only, on a clock of its own), one Alerts tab with the alerts of every sentinel and a filter by origin and level, local silences that end by themselves (an alert, a rule or a sentinel; `alerts.mute_hours`), the label that makes an item ignored, `GET /api/alerts` and `GET /api/events`, a checklist for the Live view, a guide of the Collab sentinel in eight languages and the pictures drawn again.

## Done in 1.7.2

The header with its figures in an order that reads and in a grid that follows the width; the quick controls (hot only, speed, health of the ecosystems) fixed at the top right; Settings, Help and About only in the side panel; the notice of a new version out of the header; and the tests that no longer leave files next to the code.

## Done in 1.7.1

A page with a side panel (the logo, the account switcher, the sections in groups that fold, the help) and sixteen themes besides auto, light and dark, the ones of the alarm system Studio; and the CI sentinel behind one contract (`BaseSentinel`, `Alert`, `SentinelRegistry`, `SentinelCI`), so that the next sentinels can be added without the monitor knowing what each one does. What is shown and decided does not change.

## Done in 1.7.0

Several accounts in the complete edition, each one a monitor of its own under a supervisor (`accounts/<id>/`, `--accounts`, `--account`, `--migrate-accounts`), the API of the accounts, one webhook for all of them, the page with a switcher and the cards of all the accounts, the views by address (`?view=` and `?chrome=0`) and the Live view with the state of the webhook receiver. The lite edition is unchanged.

## Done in 1.6.8

The HTTPS proxy of 1.6.7 is checked against a real proxy on port 443 (`tools/manual_check_live.py proxy`, and tests that run a client over TLS, a reverse proxy and the monitor), the pictures are taken again with two new ones of the network mode, and the history of changes is translated in the other seven languages back to 1.6.3.

## Done in 1.6.7

An HTTPS proxy on the default port 443 now works with the network mode (`listen.proxy_public_host`, empty by default: the one public name of the proxy is accepted without a port, only under HTTPS, and it can only be changed from the computer itself), and the history of changes is translated in the other seven languages for 1.6.7, 1.6.6 and 1.6.5.

## Done in 1.6.6

Corrections after 1.6.5: the network mode now works over HTTPS from the page (the origin guard follows the scheme of the session), every setting the schema marks secure can only be changed from the computer itself, `act` frees its run after Stop and closes its pipe, a red bar in Settings when the network mode listens on every interface, the session can be opened by POST instead of the address, a counter of swallowed failures in `--doctor` and About, `tools/make_screenshots.py` says what it does and the pictures are taken again, and the history of changes is translated into eight languages.

## Done in 1.6.5

A release of integrity and security, with no large new feature: a green commit needs the required workflow of the repository, a failed fetch stops the dispatch, the catalogue cannot name a tool outside the tools folder or change `dry_run`/`ref`, and a batch without a recorded commit check is no longer offered for signing; `act` stays inside the workspace and Stop ends the whole tree of processes and the containers of the run; the network mode can serve HTTPS, locks out wrong tokens and accepts IPv4 only; the webhook refuses replays and floods; the MCP server survives malformed messages; `max_per_hour` counts messages; settings are saved under a lock; the stored token reaches `gh` only; `--doctor` warns about dangerous combinations; the clean-install test is its own stage of the release gate.

## Done in 1.6.4

Isolation tests of the lite edition and of the demo, no network request at all when the update check is off or the installation is air-gapped, a README that starts with the choice of launcher, `--doctor --json`, a persistent bar for the network mode, the Help and its documents in eight languages, and the opt-in features (network mode, a token kept by the monitor, actions on GitHub, `act`, a local mirror of artifacts, self-hosted runners, OpenTelemetry, FinOps by job labels); see the changelog and `ADVANCED.md`.

## Next

What 1.6.4 did not reach, and why:

- **Several owners in one process and one page**: since 2.2.0 a repository is identified by source, owner and name, and `sources.multi_owner` (off) lets one monitor watch more than one owner; it has not been proved on repositories of two real owners, so the separate accounts of 1.7.0 remain the safe way.
- **The billing report against a login that may read it**: the real answer for a login without the `user` scope is "not found" and the monitor degrades to the estimate (checked); the figures themselves have not been compared with a billing account.
- **The prices of larger runners** in `quotas.json` come from memory of the public price list and are marked as unverified; compare them with the billing page of GitHub and edit the file.
- **`gh copilot`**: its flags are checked with `gh copilot -- --help`, which needs the Copilot command line; it is not installed here, so they stay unverified.
- **Notifications, webhook, Enterprise Server and the service examples** against live services: `tools/manual_check_live.py` checks them by hand; they need your channels and hosts, so they were not run here.
- **The terminal application** edits the simple settings, lists and maps of numbers and shows the AI status; the explanation of a single red workflow stays in the page.
- **Only the owner can prove them on a real installation**: several accounts with the Collab sentinel on real repositories, a GitHub App and a second read-only account with real keys, and the HTTPS proxy with a real certificate. They are run by hand (`tools/manual_check_live.py`) and are not claimed as done.
- **A new release that installs itself**: never; the monitor tells, and a person decides to update.

## Later

- **Hardware telemetry of runners** through an agent: today only an optional node exporter endpoint is read.

## Ideas that need a decision first

- A PDF version of the scheduled reports (today HTML and Markdown).
- A view of the releases that are ready or blocked, one per repository, on the Team tab.
