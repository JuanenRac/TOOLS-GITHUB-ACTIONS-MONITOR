<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

**🇺🇸 English** | [🇪🇸 Español](FOLLOW_spa.md) | [🇫🇷 Français](FOLLOW_fra.md) | [🇮🇹 Italiano](FOLLOW_ita.md) | [🇩🇪 Deutsch](FOLLOW_deu.md) | [🇨🇳 简体中文](FOLLOW_zho.md) | [🇯🇵 日本語](FOLLOW_jpn.md) | [🇵🇹 Português](FOLLOW_por.md)

# Runs in progress, followed live

A tree of the runs that are not finished: run, jobs and steps with their state, clocks that move, what each job waits for, its queue and runner, its annotations and, once a job has ended, the log of each step. Complete edition; off by default.

## Switching it on

Switch on `follow.enabled` (Settings > Runs in progress). The box "Followed live" appears at the end of the Right now tab. It reads only while that tab is shown and the browser tab is visible; 30 seconds after the last look it stops.

## What is read, and what it costs

Only GET requests, only for runs that are not finished (and once more when they finish). The monitor does not list anything new for this: it takes the runs its cycle and the webhook events already know. Each turn (`follow.interval_s`, 8 seconds by default) asks for the jobs of each followed run, at most `follow.max_runs` of them; the run itself is only asked for when none of its jobs is running. Every request carries the ETag of the last answer: a 304 costs nothing of your allowance. After ten 304 in a row the address is read in full once.

It pauses by itself: when no more than `follow.quota_floor` requests are left (or `min_rate_remaining`, if higher), after `follow.max_calls_per_hour` charged requests in one hour, when GitHub asks to slow down, and while the connection is lost. The box says why, and the time of the data. "Check now" brings the next reading forward, at most once every 5 seconds. With `follow.wake_on_webhook` (off) an accepted webhook event does the same.

## Dependencies, annotations and logs

- `follow.dependencies` (on) reads the workflow file of the commit once to learn the `needs` of each job. A job that GitHub does not list yet is shown as not started. Names made with expressions are matched by their fixed parts; what cannot be matched has no dependencies shown.
- `follow.annotations` (off) costs one request for each job that ends.
- `follow.step_logs` (off) adds a button to each step of a finished job. It reads the log of that job only when pressed, and shows the last lines of the step. With users, a maintainer or an administrator (anybody else sees a clear text, not a button that fails). Lines are assigned to steps by their time, to the second, so a line at the change of step may appear in the next one.

Annotations and log lines are cleaned of tokens, keys, e-mail and IP addresses and the home folder. They are data of the build, never instructions.

**Limits.** The public API of GitHub gives no log of a job that is still running: states, steps and times are live, the log arrives when the job ends. At most 100 jobs per run. Reruns of single jobs show the latest attempt of each job.

**API.** `GET /api/follow` (the tree), `POST /api/follow/now` (read now, at most once every 5 seconds) and `POST /api/follow/log` (body `{repo, run, job, step}`, `follow.step_logs`).
