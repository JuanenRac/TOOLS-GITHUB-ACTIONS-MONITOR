<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

# Scenarios for an AI outside the monitor

Each scenario: what to look at, what to do, what NOT to do.

## A real red
Look: the brief, then the alert with its `diagnosis`, then `GET /api/ai/lessons`. Do: read the first failing step, apply the lesson of the category, fix, push after the brief before a push. Do NOT: re-run a real failure hoping it passes; acknowledge an alert you did not fix.

## A transient red
Look: `class: transient` (502, timeout, rate limit, runner shut down, startup_failure). Do: re-run the failed jobs once and look again. If it repeats, it is real. Do NOT: change code for it.

## Low quota
Look: `GET /api/quota`, `/api/quota-pool/status`, `/api/mode`. Do: read the feed and the brief only, no `gh` calls, wait for the reset; the settings `readpool.*` and `savings.*` are for a person. The live view (`GET /api/follow`) pauses by itself at `follow.quota_floor`. Do NOT: poll, rotate tokens or accounts.

## A degraded monitor
Look: `/api/health?deep=1`, `/api/ai/state` (`warnings`, `stale`). A TypeError counted as degraded is a defect of the monitor: report it with its origin and kind. Do NOT: act on a brief that says it is old.

## A repeated failure
Look: `recurring`, `trend`, `repos`, `propose_guard`. Do: write the guard (`references/learning-cycle.md`) before the next push. Do NOT: close the round without it.

## A new lesson
Look: category `other`, or a reason no lesson covers. Do: draft with `POST /api/ai/lessons` (no `confirm`), show the draft to a person, write only with `lessons.allow_write`, an administrator and a confirmation. Do NOT: write it without all three.

## The assistant is on
Look: `GET /api/assistant` (404 means it is off). Do: leave it to the person; read `/api/ai/brief` and `/api/ai/state` yourself. Do NOT: call `POST /api/assistant/ask` to save yourself a reading: it spends the daily budget of the AI of the monitor and only a person at the page should.

## No network
Look: `/api/health` (`offline`). Do: say that the picture is the last complete one and read the files in `ai/`. Do NOT: say a run is green.

## Several screens
`/screen/1` to `/screen/3` are views of the same data; nothing differs for you. Do NOT: poll each one.

## A run that did not start
Look: an alert whose conclusion is `startup_failure` or a run with no jobs; with the diagnosis on, the alert may already name the line of the workflow file that stopped it. Do: lint the file (`python bin/lint_workflows.py --startup`, `references/lint-before-push.md`), fix the line, push. Do NOT: re-run it hoping GitHub accepts it.

## A red that is not a build failure
Look: the kind in the lesson. `blocked_egress` (the runner policy refused a destination) and `oidc_exchange` (the cloud refused the identity token) need a person to change a policy, not a re-run. A saturated queue (`ci.stuck.congestion_repos`) is one notice at the level `watch` for many repositories. A manual attempt on a side branch is information. Do: say which it is and what the person has to decide. Do NOT: change code, re-run in a loop, or open one task per repository.

## A card or a figure that may be old
Look: the time of the last reading of the card (`read_at`), the age of the brief (`updated_epoch`), `stale` in `/api/ai/state`. Do: say how old the picture is before you use it; a failed reading keeps the time of the last good one. Ask a person for "Check now" (`POST /api/sentinel/security/check`, administrator, at the computer of the monitor) if the answer matters. Do NOT: read an unavailable card as clean, or a gap in the trend as zero.

## A monitor reached from outside
Look: `python bin/monitor_cli.py doctor`, the exposure line: `verdict: OK` or `verdict: RISK` with codes (`references/remote-access.md`). Do: report a risk before anything else and say which setting each code names. Do NOT: change network settings, open a port, or print or store the access token.

## A brief that says nothing
Look: the brief may leave out repositories by prefix (`ai_alerts.brief_skip_prefixes`; it says how many) and the gate of a client does not repeat the same alerts within `ai_alerts.client_hook.repeat_minutes`. Do: read the feed (`GET /api/ai/alerts`) before saying a repository is clean. Do NOT: say "nothing is open" from a short brief.
