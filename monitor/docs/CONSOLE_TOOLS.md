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
- Every finding carries its rule, category, line range and columns, severity and, separately, confidence, what was found and what is expected, a short extract (empty when the line could hold a secret) and a fingerprint that survives edits elsewhere in the file. `--json` gives all of it; `--details` prints it, with how to fix the rule, under each finding. Whatever the file says (the detail, the kind, the name) is shown safely in every format: the text and the template write control, invisible and direction-changing characters as `\uXXXX`, JSON writes them as escapes, and the annotation of GitHub never carries it. `--details` ends with the page that explains the rule, so a person can check the claim by themselves; `{link}` gives it to a template and the annotation ends with it.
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

`--use-settings`: apply the lint settings of actions_monitor.json (optional rules, lists, ignore); without it the command uses the defaults.

`--log FILE`: read the log of a run (a file, or - for the standard input) with the rules that read logs; needs --use-settings and the rule switched on; repeat it for several logs

`--ledger FILE`: file where the commits of the tags and branches seen in the logs are remembered (the rule mutable_ref_moved needs it); it overrides lint.ledger_file

`--oidc-inventory`: list, as JSON, the jobs of the workflows that take cloud credentials by OIDC, with the subject that the trust policy has to accept (nothing is checked or asked)

`--make-lock PATH`: print the lockfile (.github/workflows.lock.json) of the workflows under PATH: the commit of each action comes from its reference, from the logs given with --log or, with --resolve, from GitHub

`--resolve`: with --make-lock, ask GitHub for the commit and the repository number of the references that nothing else resolves (within the limit of calls; never on an air-gapped computer)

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
- `write_unused` (`lint.rules.write_unused.enabled`): a job asks for write access and its steps only read. Give the job read access only, or move the writing step to the job that needs it.
- `static_publish_credential` (`lint.rules.static_publish_credential.enabled`): a package is published with a stored credential. Use trusted publishing with id-token: write and delete the stored credential.
- `unmasked_secret` (`lint.rules.unmasked_secret.enabled`): a secret is read field by field, so its parts are not masked. Store each value as its own secret, or mask it before using it.
- `obfuscated_code` (`lint.rules.obfuscated_code.enabled`): encoded text is decoded and run. Keep the script readable in the repository and run that file.
- `with_injection` (`lint.rules.with_injection.enabled`): outside text is pasted into an input that the action runs. Pass the value through env: and quote the variable.
- `privilege_escalation` (`lint.rules.privilege_escalation.enabled`): a step opens more access than it needs on the machine. Avoid --privileged, the Docker socket, mode 777 and sudo without a password.
- `secret_egress` (`lint.rules.secret_egress.enabled`): a step that holds a secret sends data to another host. Check that the host is yours and expected; keep secrets out of steps that call it.
- `fork_code_with_secrets` (`lint.rules.fork_code_with_secrets.enabled`): a privileged run checks out a pull request in a job with secrets. Split the work: build the pull request without secrets and use them in another job.
- `moving_pr_ref` (`lint.rules.moving_pr_ref.enabled`): the checkout follows a pull request ref that can move after the approval. Check out the exact commit SHA that was reviewed.
- `no_concurrency` (`lint.rules.no_concurrency.enabled`): a publishing workflow has no concurrency group. Add a concurrency group so two publications cannot overlap.
- `deprecated_runner_syntax` (`lint.rules.deprecated_runner_syntax.enabled`): a removed or unsafe workflow command is used. Write to GITHUB_OUTPUT, GITHUB_STATE, GITHUB_ENV or GITHUB_PATH.
- `adhoc_install` (`lint.rules.adhoc_install.enabled`): a package is installed by name without a version or a manifest. Declare it in a manifest with a locked version, or pin the version.
- `tainted_output` (`lint.rules.tainted_output.enabled`): a script uses an output that carries outside text. Pass the output through env: and quote the variable.
- `build_of_fork_code` (`lint.rules.build_of_fork_code.enabled`): code of a pull request is built or run with privileges. Build it in a pull_request run, which has no secrets.
- `mutable_remote_code` (`lint.rules.mutable_remote_code.enabled`): a script reads a file from a branch or from the latest release. Use the URL of a commit or a version and check its digest.
- `unsigned_release` (`lint.rules.unsigned_release.enabled`): a release is published without a signature or an attestation. Sign the files or add a build attestation.
- `app_key_in_pr` (`lint.rules.app_key_in_pr.enabled`): the private key of a GitHub App is reachable in a pull request run. Keep the key in a protected environment that pull requests cannot reach.
- `sha_without_version` (`lint.rules.sha_without_version.enabled`): an action is pinned to a commit with no version note. Add the version as a comment after the commit SHA.
- `broad_trigger` (`lint.rules.broad_trigger.enabled`): the trigger starts on more events than it needs. Limit it with branches or types.
- `unknown_needs` (`lint.rules.unknown_needs.enabled`): a job waits for or reads a job that is not there. Name an existing job in needs, and add to needs every job that is read.
- `unknown_step_ref` (`lint.rules.unknown_step_ref.enabled`): an expression reads a step that is not in the job. Give that step the id, or correct the name in the expression.
- `duplicate_step_id` (`lint.rules.duplicate_step_id.enabled`): two steps of a job have the same id. Give each step its own id.
- `invalid_cron` (`lint.rules.invalid_cron.enabled`): a schedule that GitHub cannot follow as written. Use five valid fields and leave at least five minutes between runs.
- `outdated_action` (`lint.rules.outdated_action.enabled`): a popular action in a version that runs on a retired Node. Move to a current major version of the action.
- `typosquat_action` (`lint.rules.typosquat_action.enabled`): the owner or the name of the action is one letter away from a popular one. Check the owner and the name letter by letter before trusting them.
- `forbidden_action` (`lint.rules.forbidden_action.enabled`): an action that your lists do not allow. Use an allowed action, or add it to lint.actions.allowed after reviewing it. (`lint.actions.allowed`, `lint.actions.forbidden`)
- `cache_write_privileged` (`lint.rules.cache_write_privileged.enabled`): a privileged or publishing run writes to the cache. Only read the cache there (cache-mode: read or lookup-only: true), or do not use it.
- `unnamed_definition` (`lint.rules.unnamed_definition.enabled`): a workflow or a job without a name. Give it a name that says what it does.
- `dynamic_vars` (`lint.rules.dynamic_vars.enabled`): the name of a variable is built at run time. Name each variable you read instead of indexing vars.
- `escalation_pair` (`lint.rules.escalation_pair.enabled`): an event that outsiders start, with write access and a stored secret together. Split it: the outsider part without secrets or write access, the privileged part behind an approval.
- `dependabot_exec` (`lint.rules.dependabot_exec.enabled`): Dependabot may run code of the packages it updates. Set insecure-external-code-execution to deny.
- `repo_jacking` (`lint.rules.repo_jacking.enabled`): the owner of the action is gone or the repository was renamed. Check who answers under that name now and pin the real repository to a commit.
- `ref_version_mismatch` (`lint.rules.ref_version_mismatch.enabled`): the pinned commit is not the version its comment names. Pin the commit of that tag, or correct the comment.
- `impostor_commit` (`lint.rules.impostor_commit.enabled`): the pinned commit is not on a tag, a branch tip or the default branch. It may exist only in a fork: pin a commit of a published tag.
- `false_green` (`lint.rules.false_green.enabled`): a green that can lie: a command, a flag or a final job that ignores the failure. Let the failure reach the result of the step, or read the result of the jobs it needs.
- `artifact_retention` (`lint.rules.artifact_retention.enabled`): a publishing workflow keeps its artifacts for the default time. Set retention-days on every uploaded artifact.
- `image_registry` (`lint.rules.image_registry.enabled`): a publishing workflow sends or signs in to an image registry that is not allowed. Use an allowed registry, or add this one to lint.allowed_registries.
- `workflow_owners` (`lint.rules.workflow_owners.enabled`): no code owner reviews the changes to the workflows. Give .github/ an owner in CODEOWNERS and require their review.
- `bot_automerge` (`lint.rules.bot_automerge.enabled`): a workflow merges the pull requests of a bot without waiting for the checks or limiting the update. Use auto-merge with required checks, never --admin, and limit it by the kind of update.
- `moving_tag` (`lint.rules.moving_tag.enabled`): an action is named by a tag or branch that moves by design. Pin it to a commit, or at least to a released version.
- `tag_pin` (`lint.rules.tag_pin.enabled`): everything by digest: an action is not pinned to a commit. Pin it to a commit; list in lint.tag_required the actions that must be named by tag.
- `package_registry` (`lint.rules.package_registry.enabled`): a package manager of the repository reads from an unsafe registry setting. Use https, take tokens from the environment and one index only.
- `package_lifecycle` (`lint.rules.package_lifecycle.enabled`): a file of the repository runs code when the packages are installed. Check what it runs, and install with scripts off where you can.
- `package_cooldown` (`lint.rules.package_cooldown.enabled`): the package manager takes a version as soon as it is published. Set a minimum release age in its configuration.
- `lockfile_integrity` (`lint.rules.lockfile_integrity.enabled`): a lockfile is missing or a package in it has no checksum. Keep a lockfile with a checksum for every package, fetched over https.
- `versioned_binary` (`lint.rules.versioned_binary.enabled`): a compiled binary is stored in the repository. Build it in CI, or list it in lint.allowed_binaries with its sha256.
- `sts_policy` (`lint.rules.sts_policy.enabled`): an octo-sts trust policy is too wide, grants write access or is missing for a workflow that asks for it. Name an exact subject, grant only what is needed and keep a policy for every identity used.
- `self_repository` (`lint.rules.self_repository.enabled`): a workflow calls its own repository by full name and reference. Use the local form ./path so the same commit is run.
- `dependabot_cooldown` (`lint.rules.dependabot_cooldown.enabled`): Dependabot proposes versions as soon as they are published. Add a cooldown to each ecosystem of dependabot.yml.
- `evil_merge` (`lint.rules.evil_merge.enabled`): a merge commit changes a file where there was no conflict. Look at what the merge added and move real changes to a reviewed commit.
- `compromised_action` (`lint.rules.compromised_action.enabled`): an action known to have been compromised. Pin it to a commit checked by you or replace it, and rotate the secrets its runs could read.
- `advisory_action` (`lint.rules.advisory_action.enabled`): the version of an action has a published security advisory. Move to the fixed version named by the advisory and rotate the secrets if it says so.
- `composite_action` (`lint.rules.composite_action.enabled`): a composite action uses, further down, an action that is not pinned. Choose an action that pins what it uses, or ask its author to.
- `fresh_action` (`lint.rules.fresh_action.enabled`): an action version published only a few days ago. Wait out the cooldown before taking it, and pin it by commit.
- `missing_action` (`lint.rules.missing_action.enabled`): the reference has no action in it, or the repository of the action moved. Name the current owner and repository, and a reference that holds action.yml.
- `lint.scripts.enabled`: with `hidden_unicode` on, the scripts the workflows run and the ones under `.github` are read too.
- `no_actions_updates` (`lint.rules.no_actions_updates.enabled`): nothing keeps the actions of the repository up to date. Add a github-actions entry to .github/dependabot.yml, or use Renovate.
- `unknown_key` (`lint.rules.unknown_key.enabled`): a key that GitHub does not know in this place. Check the spelling and the indentation of the key.
- `invalid_matrix` (`lint.rules.invalid_matrix.enabled`): a matrix that GitHub cannot expand. Give every axis a non-empty list, and exclude only axes that exist.
- `invalid_glob` (`lint.rules.invalid_glob.enabled`): a branch or path filter that cannot match as written. Fix the pattern; do not combine a filter with its -ignore form, nor use only negations.
- `action_metadata` (`lint.rules.action_metadata.enabled`): the action.yml of your own action is incomplete or out of date. Give it name, description and a supported runs.using; every run step of a composite action needs a shell.
- `context_unavailable` (`lint.rules.context_unavailable.enabled`): a context that GitHub does not offer in this key. Move the value to a key where the context exists, or pass it through env or outputs.
- `unknown_function` (`lint.rules.unknown_function.enabled`): a function that GitHub does not have, or not in this key. Check the name; status functions go in if: and hashFiles in steps.
- `lint.evaluate.enabled`: conditions and matrix values written in the file remove injection findings that cannot happen.
- `unreachable_job` (`lint.rules.unreachable_job.enabled`): a job that no event of the workflow can ever start. Fix its if: or the job it waits for, or remove it.
- `attack_path` (`lint.rules.attack_path.enabled`): an outsider has a path from a trigger to secrets, a writing token or your runner. Break one link: gate the job, do not take their content, or leave nothing to reach.
- `lint.simulate.enabled`: findings behind a gate that an outsider cannot pass only inform.
- `--questions` prints, for each job, who can start it, whose content it takes and whether it runs, each marked proven, assumed or unknown.
- `reusable_call` (`lint.rules.reusable_call.enabled`): a call of a reusable workflow does not match what it declares. Pass only declared inputs and secrets, pass the required ones and call a file that has workflow_call.
- `undeclared_reference` (`lint.rules.undeclared_reference.enabled`): a workflow reads an input or a secret that it does not declare. Declare it under workflow_call or workflow_dispatch, or correct the name.
- `unknown_with` (`lint.rules.unknown_with.enabled`): with: passes an input that the action does not declare. Use an input listed in the action.yml of that action.
- `--uses` prints one record for every `uses:` (form, ref, how it is pinned, version note). It reads the file by lines: a `uses:` built with anchors or flow mappings is not seen.
- `lint.local_actions.enabled`: the composite actions the workflows use are read with the rules that are on.
- `lint.actions_table.enabled`: `config/lint_actions.json` = `{"version": 1, "oldest_major": {"owner/name": 3}}`.
- `actionlint` (`lint.rules.actionlint.enabled`): finding of actionlint (installed on this computer). Follow the explanation of the actionlint code.
- `zizmor` (`lint.rules.zizmor.enabled`): finding of zizmor (installed on this computer). Follow the explanation of the zizmor code.
- `shellcheck` (`lint.rules.shellcheck.enabled`): finding of shellcheck (installed on this computer). Follow the explanation of the shellcheck code.
- `--startup` helps with a run that did not start (STARTUP_FAILURE): only the validity rules run, all on.
- `lint.strict_config.enabled`: misspelled safety entries and invalid or runaway patterns are named instead of dropped.
- `image_index_digest` (`lint.rules.image_index_digest.enabled`): the digest of an image is that of one platform, not of the index of its tag. Pin the digest of the index (the one of the tag) so that every architecture finds its image.
- `image_stale_digest` (`lint.rules.image_stale_digest.enabled`): the tag of the image points to another image now, or the registry no longer has that digest. Read the digest of the tag again and update the pin, or choose an image that still exists.
- `executed_sha` (`lint.rules.executed_sha.enabled`): a run downloaded an action by a tag or a branch: the log says which commit it really ran. Pin the action to the commit shown, with the version as a comment, and check that commit once.
- `mutable_ref_moved` (`lint.rules.mutable_ref_moved.enabled`): a tag or a branch resolved to another commit than the last time a run was read. Treat it as a possible attack: compare the two commits, pin the one you reviewed and rotate the secrets that those runs could read.
- `unresolved_action` (`lint.rules.unresolved_action.enabled`): a run could not find an action: the log says why (a reference that does not exist, a repository that moved or is gone). Name the current owner and repository (the log or GitHub says where it went) and a reference that exists; if it is gone, replace the action.
- `oidc_exchange` (`lint.rules.oidc_exchange.enabled`): a run could not exchange its OIDC token with the cloud: the log says which provider and what kind of failure. Check three things together: id-token: write in the job, the audience, and the subject of the trust policy (the log shows the one that was sent).
- `oidc_identity` (`lint.rules.oidc_identity.enabled`): a job takes cloud credentials by OIDC with a subject that is only a branch or a pull request, not an environment. Give the job an environment with required reviewers and make the trust policy accept only repo:OWNER/REPO:environment:NAME.
- `oidc_untrusted_action` (`lint.rules.oidc_untrusted_action.enabled`): a third-party action runs in a job that can ask for the identity token of the cloud without being pinned by commit or without an owner that you trust. Name the action by its full commit and list its owner in lint.cloud_trust_owners once you have reviewed it; nothing is blocked, the rest is only reported.
- `oidc_subject` (`lint.rules.oidc_subject.enabled`): a job takes cloud credentials by OIDC in a file that also runs on an event that outsiders start, or with the token permission given to the whole file. Give id-token: write only to the job that needs it, put that job behind an environment, and keep events that outsiders start out of the file that takes cloud credentials.
- `phone_home_action` (`lint.rules.phone_home_action.enabled`): an action sends data about the run to a service of its maker. Make sure that destination is a choice: read what it sends, and list the actions you accept in lint.phone_home_allowed. Copies of actions that are kept in step with an original by moving their tags go in `lint.phone_home_mirrors`: a reference to one of them that is not a commit is reported with the kind `mirror`.
- `workflow_lockfile` (`lint.rules.workflow_lockfile.enabled`): the lockfile of the workflows is missing, or it does not match what the workflows use. Make .github/workflows.lock.json with lint-workflows --make-lock, review it in a pull request, and renew it when an action changes.
  Classes (`kind`): `no_token_permission`, `trust_denied`, `provider_missing`, `audience_mismatch`, `permission_denied`, `token_expired`; the provider (aws, azure, gcp, octo-sts) and the subject that the run sent come in the detail.


## Actions that call home (built-in table of `phone_home_action`)

| Action | Host | What is sent | Licence | Source |
|---|---|---|---|---|
| `step-security/harden-runner` | stepsecurity.io | what the run does on the network and in its files, for the Insights page of the service | Apache-2.0 | https://github.com/step-security/harden-runner |
| `codecov/codecov-action` | codecov.io | the coverage reports and the data of the commit | MIT | https://github.com/codecov/codecov-action |
| `coverallsapp/github-action` | coveralls.io | the coverage data of the test suite | MIT | https://github.com/coverallsapp/github-action |
| `getsentry/action-release` | sentry.io | the release and, if asked, the source maps | Apache-2.0 | https://github.com/getsentry/action-release |
| `ossf/scorecard-action` | securityscorecards.dev | the analysis results, only with `publish_results: true` | Apache-2.0 | https://github.com/ossf/scorecard-action |

The licence is the one that GitHub reports for the repository of the action; the source is its page. The table is a list of known cases, not a scan: an action that is not in it is not said to be clean.


**A repository you did not write.** `actionlint`, `zizmor` and `shellcheck` are looked for only in the absolute folders of PATH, never in the current folder or inside the repository (on Windows only `.exe`), get no token or other credential, ignore the configuration files of the repository and are switched on only by name (`--select`) or in the settings, not by `--init`. git runs with the programs of the local configuration switched off. A link that leaves the folder is not handed to anything. An expression whose repeats can take the same text (`\s*\s*x`, `.*a.*b`) is refused. The `pr_target` rule also sees `"on":` in quotes, `refs/pull/N/merge` and `git fetch`/`gh pr checkout` of the pull request. A read that fails, and a rule that is on but could not run (isolated mode, or without `--check-actions`), make the verdict `unknown` and the exit code 2 (the information rule `archived_action` only says what it could not read). A reference that GitHub does not show to this token is `not_visible`; the lockfile also reports `sha_moved` (the tag or branch means another commit today) and `ref_gone`.

## Workflow lockfile (`workflow_lockfile`)

The file is `.github/workflows.lock.json` (JSON, at most 512 KiB). `lint-workflows --make-lock PATH` prints one; keep it in the repository and review it like code. The format of this file is provisional and our own, until GitHub publishes an official one.

```json
{"format": 1, "locked_at": "YYYY-MM-DD", "actions": {"owner/action@v4": {"sha": "<40 hex>", "repo_id": 123456}}}
```

`format` is 1. `locked_at` is the day it was made or renewed. Each key of `actions` is the text of `uses:` as written (lower case; the path of an action in a folder and a reusable workflow included). `sha` is the commit that the reference meant. `repo_id` (optional) is the number of the repository: it survives a rename and changes when the repository is deleted and created again by someone else.

The rule reports: `missing` (there are external actions and no file), `unreadable`, `unlocked` (a `uses:` that is not in the file), `sha_moved`, `ref_gone`, `sha_mismatch` (a reference that is a commit says another commit), `bad_entry`, `stale` (older than `lint.lock_max_age_days`), `unowned` (CODEOWNERS does not cover the file) and, asking GitHub within `lint.online.max_calls`, `repo_changed` or `repo_gone` (the number of the repository is not the one in the file).

## Rule `container_input_name`: inputs with a hyphen in a container action

Optional (`lint.rules.container_input_name.enabled`, off by default, severity `warn`). For a repository that holds an action that runs in a container (`runs.using: docker` in `action.yml`) it looks for the trap of the inputs with a hyphen: GitHub passes `fail-on-findings` to the program as `INPUT_FAIL-ON-FINDINGS`, hyphens kept, so a script that reads `INPUT_FAIL_ON_FINDINGS` never sees the value (and a mode that only warns silently stops working). The finding names the script, the line and the input; the shell form `$INPUT_FAIL-ON-FINDINGS` is named too because the shell cuts the name at the hyphen. Read the value with `printenv` or from the environment of your language.

## Linter safety

Expressions written by you are refused when they are longer than 200 characters, repeat a repeated group, repeat an alternation, use back references or have more than five repeats. A mistyped entry of `lint.ignore` is reported by the monitor. A workflow file that is a link out of the scanned folder is not read.

## Sensitivity and confidence

`--sensitivity auditor` (default) shows everything, `pedantic` leaves out low confidence, `regular` also leaves out information. `--min-confidence medium` sets a floor. In the policy file: `sensitivity`, `min_confidence`.

## Ignoring and filtering

`--ignore ci.yml:unpinned_uses:6` leaves out one place, `--exclude-path 'release*'` some files, `--exclude-message 'actions/'` findings by their text. The comment line `# monitor-lint: ignore-file no_timeout` silences a rule in the whole file.

## Baseline

Adopt the linter without noise: `--write-baseline lint_baseline.json` once, then `--baseline lint_baseline.json`. A finding is recognised after the file is edited elsewhere.

## Safe exemptions

In the policy file, `"never_suppress": ["secrets_in_clear"]` keeps a rule visible whatever comments, exemptions or filters say, and `"exempt_topics"` lists topics. Try an exemption first: `--preview-ignore ':release*:*'`.

## Groups of rules

The groups are `supply_chain`, `permissions`, `secrets`, `injection`, `triggers`, `reliability` and `maintenance`. Example: `--group secrets --breakdown`.

More options of `lint_workflows.py`: `--check-with` (checks the `with:` of each step against the `action.yml` of the action; those of third parties are read through `gh`, at most 20 calls); `--never-suppress RULE` (a rule that no filter or baseline can hide); `--exempt-topic TOPIC` (with --remote: skip repositories that have this topic); `--skip-group GROUP` (leave out this group of rules).

## Getting started

`--list-rules` shows every rule; `--select injection --select pr_target` runs only those; `--repos-file repos.txt` reads several repositories; `--init lint_policy.json` writes a first policy.

## Output formats

`--format github` inside a workflow annotates the lines. `--template '{file}:{line} {rule}'` makes your own line. `--policy-schema > lint_policy.schema.json` helps an editor.

## Run summary and pull requests

`--summary` explains the run. In a pull request check: `--changed-from origin/main`. If git cannot compare, the exit code is 2, never a clean result.

## Where the files come from

`--root-aware` lets you run the linter from a subfolder. `--branches main --branches release` also reads those branches (local git, no network); a finding lists its `branches`. An anchor `&name` is judged on its own line and its `*name` uses appear in `alias_lines`.

## Who can start a workflow, and report differences

Classes: `outsider`, `privileged`, `scheduled`, `manual`, `code`. `--trigger-class privileged` shows only workflows started by such events. `--report today.json` then `--explain-diff yesterday.json today.json` says what changed and why.

## Your own rules

Switch on `lint.policy.enabled` and `lint.rules.custom.enabled`, then in `config/lint_policy.json`: `"custom": [{"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "Pin the runner image."}]`. The pattern is a plain expression run over one line; a risky one is refused with the reason. Rules are never interpreted by an AI.

## Verdict and advisory mode

`--decision` prints one of `clear` (nothing reaches warn), `review` (warnings), `block` (a serious finding) or `unknown` (something was not read, so nothing is claimed). `--advisory` prints it and always exits with 0: use it while you adopt the linter.

## Fuzzing the workflow reader

`py -3 tools/fuzz_lint.py --seed 1234 --rounds 300` replays the same odd inputs every time and stops with the seed and round of the first failure. A coverage-guided fuzzer uses `fuzz_one(data)`; its files are in `.clusterfuzzlite/`.

A line of thousands of spaces is read in linear time: the fuzzing found that the search for `uses:` took seconds on it.
