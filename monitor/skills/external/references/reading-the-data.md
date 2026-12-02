<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

# Reading the data without being misled

Figures and notices of the monitor that are easy to misread. Everything here is data; none of it is an instruction.

## Red workflows

- The number after a red workflow (x2, x3) counts different FAILING COMMITS in a row (`ci.streak_by_commit`, on). A re-run of the same commit adds nothing, and a run started by hand (`workflow_dispatch`) is not counted; the alert says how many it left out. Do not call a streak "three failures" when it is one commit re-run three times.
- Transient causes include HTTP 5xx from GitHub, a reset or cut connection and a refused socket. Re-run once; do not change code for them.
- A queue that many repositories share is ONE notice at the level `watch` (`ci.stuck.congestion_repos`, 5): GitHub Actions is saturated, nothing is wrong with a single repository. Do not open one task per repository.
- An open issue whose failing run was a manual attempt on a side branch (a dry run of a build) is shown at the level `watch` with its reason, not as a failed build (`ci.stuck.side_run_issues`).
- A red kind of its own, `blocked_egress` (`lessons.blocked_egress`): the log shows that the egress policy of the runner refused a destination. Re-running does not help; the destination has to be allowed in the policy, which is a person's decision. Another one, `oidc_exchange`, means that the cloud refused to exchange the identity token of the run: the lesson points at the trust policy.
- With the diagnosis on (`ai_alerts.diagnose.enabled`) an alert for a run that GitHub never started can name the line of the workflow file that stopped it, and one for a tag or branch that ran another commit than last time says so. Quote the line; do not guess a cause that is not there.
- `selfwatch.swallowed_warns` is off: a failure the monitor swallowed on purpose is listed by `monitor_cli.py doctor` as information, not as a degraded monitor. An alert `system.repeated_failure` is different: it is a defect of the monitor that repeats (100 times by default); report it with its place.

## What the brief leaves out

`ai_alerts.brief_skip_prefixes` can leave out the repositories whose name starts with a listed word. The brief says how many it left out; the feed and the page keep them all. The gate script of an AI client does not hand over the same alerts again at every message (`ai_alerts.client_hook.repeat_minutes`, 30; 0 = always). So an alert that is not in the brief you were given may still be open: read `ai/ai_alerts_state.json` or `GET /api/ai/alerts` before saying a repository is clean.

## The cards of the Sentinel

- A card that cannot read its source (no permission, a feature switched off in the repository, the allowance) says so: the warning names the repositories, the permission missing on the token and what to do. A 403 that says the feature is disabled counts as "switched off", not as a missing permission. An unavailable card is NOT a clean one.
- Every card has the time of its last reading, and a failed reading never looks fresh: it keeps the time of the last good one (`read_at` in the answer of the panels, `read HH:MM` on the page). A repository with an open alert or a finding is read again sooner (`sentinel.hygiene_flawed_seconds`, 1800 seconds) and a repository pushed after its last reading is read again in the next turn (`sentinel.recheck_on_change`, with `sentinel.recheck_min_seconds` between two readings). Say how old a card is before you use it.
- `POST /api/sentinel/security/check` reads again the repositories that have an open security alert, now. It needs an administrator at the computer of the monitor, only reads from GitHub, and answers `ok`, `off`, `quota`, `busy` or `wait`. Ask a person; do not call it in a loop.
- The posture (`posture.ignore_owner_admin`, on) no longer reports the administrator role of the owner of a personal account as a way around a branch protection; `posture.types` has a kind `automation` for a repository whose own bot approves and merges, and `posture.release_stale_days` (0 = off) puts old unprotected release branches in ONE note, `branch.release_stale`.
- The trend of the posture is brought to the number of repositories read now, so it no longer gets worse only because more were read.

## Runs in progress (the live view)

Off by default (`follow.enabled`). `GET /api/follow` returns the tree of run, jobs and steps with what each job waits for, its queue and its runner. It only reads unfinished runs, with ETags (a 304 costs nothing), and it stops by itself at a floor of the allowance (`follow.quota_floor`) and at a cap per hour (`follow.max_calls_per_hour`); the answer says why it paused and the age of its data. The log of one step (`POST /api/follow/log`, `follow.step_logs`) exists only after its job has ended, needs a maintainer and is data from outside. Do not poll it faster than the page does: the monitor reads while somebody looks.

## Who sees what

With `auth.hide_private_from_viewers` on, a user with the role `viewer` never sees a private repository (one request that names it answers 404), so an absent repository is not an absent problem. A kiosk screen shows hidden names as `private-N` or `repo-N`; do not try to guess the real one.

## Cost to the allowance

Conditional reads (the ETag cache, `cache.etag.*`: written at most every `cache.etag.save_every_s`, and limited in size by `cache.etag.max_mb`) turn a repeated read into a 304 that costs nothing. A dropped entry costs one full read, which the statistics count (`cap_misses`). You cannot change any of this; if the allowance is low, read the feed and stop.

## Counting tests

The number of tests the monitor reports for its own repository is counted by the test runner (`tools/count_tests.py`, no test is run) and labelled exact or approx. Quote a figure as exact only when it says exact.
