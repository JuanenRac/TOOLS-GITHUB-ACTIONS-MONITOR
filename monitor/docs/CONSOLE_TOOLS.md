<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

**🇺🇸 English** | [🇪🇸 Español](CONSOLE_TOOLS_spa.md) | [🇫🇷 Français](CONSOLE_TOOLS_fra.md) | [🇮🇹 Italiano](CONSOLE_TOOLS_ita.md) | [🇩🇪 Deutsch](CONSOLE_TOOLS_deu.md) | [🇨🇳 简体中文](CONSOLE_TOOLS_zho.md) | [🇯🇵 日本語](CONSOLE_TOOLS_jpn.md) | [🇵🇹 Português](CONSOLE_TOOLS_por.md)

# Console tools: workflow linter and terminal view

Two optional command line tools. The monitor itself needs no package; the terminal view uses Rich when you ask for it.

## The workflow linter: `bin/lint_workflows.py`

- `py -3 bin/lint_workflows.py [PATH ...] [--json] [--fail-on info|warn|bad]` checks `.github/workflows/*.yml` before you push. With no path it looks at the current folder. It only opens files. `--remote OWNER/REPO` (repeatable) reads the workflow files of a repository from GitHub through `gh`, with no clone, and says why when it cannot (SSO not authorised, no access).
- `--remote OWNER/REPO --anon` reads a PUBLIC repository (a third party's, for instance) with no credential at all, when `lint.anonymous_public` is on (off by default): the listing of the workflow folder is an anonymous request and each file comes from `raw.githubusercontent.com`, which spends none of the allowance of your token. A file that did not change is not read again, a file over 256 KiB is skipped, a private or missing repository says "not found" (never "clean") and an air-gapped monitor never reads. No header with a secret is ever sent.
- Rules (each can be switched off and given another severity in the Settings tab, sub-tab Workflow linter): `unpinned_uses` (an action not pinned to a full commit SHA), `permissions` (no `permissions:` block, or `write-all`), `secrets_in_clear` (what looks like a token or key written in the file), `injection` (text of an outsider pasted into a `run:` script) and `pr_target` (`pull_request_target` with a checkout of the pull request's code).
- Optional rules, off until you switch them on: `no_timeout` (a job without `timeout-minutes`), `secrets_inherit` (`secrets: inherit` in a call of a reusable workflow) `own_action_main` (an action of your own account that follows `@main`) and `permissions_top` (no `permissions:` block at the top of the file although the jobs have their own). `unpinned_uses` says whether the action is your own or a third party's (`lint.own_owners`), and `lint.unpinned_own` can lower or hide the own ones.
- Every finding carries its rule, category, line range and columns, severity and, separately, confidence, what was found and what is expected, a short extract (empty when the line could hold a secret) and a fingerprint that survives edits elsewhere in the file. `--json` gives all of it; `--details` prints it, with how to fix the rule, under each finding.
- The information rule `archived_action` (off until you switch it on; it needs GitHub): it lists the actions and reusable workflows of GitHub that the files use whose repository is **archived** and, with `lint.maintenance.inactive` on, those with no push for `lint.maintenance.inactive_years` years (2 by default). It asks GitHub once per action (`--check-actions` and `--inactive-years N` do it from the command line; the monitor reads with its own allowance, at most `lint.maintenance.max_calls_per_tick` actions per scan, and keeps each answer for `lint.maintenance.refresh_seconds`). It only informs: it is always at information level, it never makes `--fail-on` fail and it never changes the exit code. When GitHub cannot be reached the actions are not judged, no notice is made about them and the output says how many could not be read.
- The exit code is 1 when a finding reaches `--fail-on` (default `bad`), so it can be a pre-push hook. When the monitor can see your clones it also adds one line to the daily report. With `--remote` the exit code is 2 when a repository could not be read (it does not exist or is not visible to the token, SSO not authorised, no network) or its name is not `OWNER/REPO`: a repository that was not read is never reported as clean. The same goes for a folder or file you name that does not exist, and for a workflow file that cannot be read: it is named on the error output, the others are still checked, and the exit code is 2.
- Policy as code (`lint.policy.enabled`, off by default): the monitor applies `config/lint_policy.json` of its own folder, never a file of the analysed repository: severity and switch per rule, overrides for the repositories that match a pattern and exemptions with their reason. A file with any mistake is not applied at all and the linter panel says why. Example: `monitor/assets/examples/lint_policy.example.json`.
- A value that looks like a secret is classified without ever being printed or stored: a known token format or a long high-entropy string is serious (`bad`), a readable filler such as `placeholder`, `dummy`, `changeme` or `ci` is only information, anything else is a warning, and `${{ secrets.X }}`, `${X}` or an empty value is no finding. To silence one finding write a comment on its line or on the line before: `# monitor-lint: ignore secrets_in_clear because it is a filler for docker compose config` (a rule name or `all`); or list `repository:file:rule` patterns, with `*`, in the setting `lint.ignore`.


## The terminal view: `bin/tui.py`

- `pip install rich`, then `py -3 bin/tui.py [--port 8765] [--refresh 5] [--once] [--theme dark|light]`. It draws a live grid of what is running, the red workflows, the signing queue and the report, read from the running monitor on `127.0.0.1` (it uses no GitHub quota).
- It is read-only: there is no key that re-runs, closes or writes anything. Without Rich it says how to install it and exits with code 3; the monitor and its tests never need Rich.
- The interactive terminal application `bin/tui_textual.py` (`pip install textual`; add `--lite` for the lite edition) edits the simple settings of the groups it lists, **lists** (type the items separated by commas: `a, b, c`) and **maps** of numbers (`name=3, other=5`) in the Settings tab; the server checks every value again, and the options of security can only be changed in the page.

## Attack rules of the workflow linter

Optional rules about real attacks, all off until you switch them on in the Settings tab (sub-tab Workflow linter) or with `lint.rules.<rule>.enabled`. They only read the text of the workflow files: they call nothing and write nothing. Switch on the ones you care about and silence a single finding with `# monitor-lint: ignore <rule>`.

- `hidden_unicode` (`lint.rules.hidden_unicode.enabled`): invisible or bidirectional characters in the file. Delete them: the file must read the same to a person and to the runner.
- `self_hosted_fork` (`lint.rules.self_hosted_fork.enabled`): a self-hosted runner runs on pull requests of forks. Use a GitHub-hosted runner for pull requests, or require approval and use throwaway runners.
- `cache_poisoning` (`lint.rules.cache_poisoning.enabled`): a cache key takes text a fork controls. Build the key from the lock files and the system, never from the branch or title of a pull request.
- `fork_artifact` (`lint.rules.fork_artifact.enabled`): an artifact of another run is used with privileges. Treat it as untrusted: unpack it apart, check its content and never execute it.
- `unsafe_pr_checkout` (`lint.rules.unsafe_pr_checkout.enabled`): allow-unsafe-pr-checkout lets code of a pull request in. Remove it, or move the work to a pull_request run without secrets.
- `bot_condition` (`lint.rules.bot_condition.enabled`): a condition trusts the name of a bot. Check who opened the pull request (user.login) and the event, not the last actor.
- `input_injection` (`lint.rules.input_injection.enabled`): an input of the run is pasted into a script. Pass the value through env: and quote the variable in the script.
- `env_file_write` (`lint.rules.env_file_write.enabled`): a script writes GITHUB_ENV or GITHUB_PATH with outside data. Validate the value before writing it, or use a step output instead.
- `agent_surface` (`lint.rules.agent_surface.enabled`): an AI agent or its settings can be steered from outside. Give agents only trusted text, and never write their settings from a workflow.
- `checkout_credentials` (`lint.rules.checkout_credentials.enabled`): checkout leaves the token in the folder of the repository. Set persist-credentials: false unless a later step must push.
- `static_cloud_key` (`lint.rules.static_cloud_key.enabled`): a long-lived cloud key instead of OpenID Connect. Use role-to-assume with id-token: write and delete the stored key.
- `github_app_scope` (`lint.rules.github_app_scope.enabled`): a GitHub App token with every permission or never revoked. Ask only for the permissions needed (permission-*) and let the token be revoked.
- `secret_in_command` (`lint.rules.secret_in_command.enabled`): a secret is pasted into a command. Pass it through env: or standard input, never as text of the command.
- `secret_build_arg` (`lint.rules.secret_build_arg.enabled`): a secret goes in a build argument of an image. Build arguments stay in the image: use build secrets instead.
- `context_dump` (`lint.rules.context_dump.enabled`): all the secrets or a whole context are written out. Name only the secret you need and never serialise a context.
- `debug_access` (`lint.rules.debug_access.enabled`): a debug session or remote shell is left open. Remove the debug step or variable once the fault is found.
- `publish_job` (`lint.rules.publish_job.enabled`): a job publishes without a protected environment, or builds in the same job. Give the publishing job an environment and build in a job without secrets.
- `pipe_to_shell` (`lint.rules.pipe_to_shell.enabled`): a download is run straight in a shell. Download to a file, check its hash or signature, then run it.
- `unpinned_image` (`lint.rules.unpinned_image.enabled`): a container image not pinned by digest. Write the image as name@sha256:... so a moved tag cannot change it.
- `unlocked_install` (`lint.rules.unlocked_install.enabled`): an install that does not follow a lock file. Install from the lock file, pin dependencies to a commit and skip install scripts.
- `masked_failure` (`lint.rules.masked_failure.enabled`): a failure is hidden and the run stays green. Remove continue-on-error or || true, or check the result in a later step.

## Rule `container_input_name`: inputs with a hyphen in a container action

Optional (`lint.rules.container_input_name.enabled`, off by default, severity `warn`). For a repository that holds an action that runs in a container (`runs.using: docker` in `action.yml`) it looks for the trap of the inputs with a hyphen: GitHub passes `fail-on-findings` to the program as `INPUT_FAIL-ON-FINDINGS`, hyphens kept, so a script that reads `INPUT_FAIL_ON_FINDINGS` never sees the value (and a mode that only warns silently stops working). The finding names the script, the line and the input; the shell form `$INPUT_FAIL-ON-FINDINGS` is named too because the shell cuts the name at the hyphen. Read the value with `printenv` or from the environment of your language.
