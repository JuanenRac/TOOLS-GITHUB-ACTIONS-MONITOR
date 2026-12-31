<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

# Settings

Generated from the code: every key of the Settings page with its default. `secure` marks a switch that widens what leaves the computer or what may be done. Change them in the page, or with `POST /api/settings`.

| key | default | tab | label |
| --- | --- | --- | --- |
| `account.plan` | `"unknown"` | basic | Your GitHub plan |
| `act.allow_symlinks` (secure) | `false` | advanced | Allow clones that are links |
| `act.allowed` (secure) | `[]` | advanced | Workflows that can run (closed list) |
| `act.enabled` (secure) | `false` | advanced | Allow running workflows here with act |
| `act.timeout_seconds` | `900` | advanced | Time limit of a run |
| `ai.actions.allowed` | `-` | ai | Allowed actions |
| `ai.actions.enabled` (secure) | `-` | ai | Proposals on |
| `ai.actions.execute` (secure) | `-` | ai | Run with confirmation |
| `ai.actions.max_per_hour` | `-` | ai | Actions per hour |
| `ai.actions.require_approval` (secure) | `-` | ai | Approve before it runs |
| `ai.actions.second_person` (secure) | `-` | ai | Who the second person is |
| `ai.actions.second_wait_seconds` | `-` | ai | Wait before the second confirmation |
| `ai.actions.ttl_seconds` | `-` | ai | Proposal lifetime |
| `ai.advisor.auto` (secure) | `false` | ai | Ask by itself about what needs attention now |
| `ai.advisor.daily_cost_limit` | `0.2` | ai | Estimated cost of the advisor a day, at most |
| `ai.advisor.daily_limit` | `20` | ai | Calls of the advisor a day, at most |
| `ai.advisor.digest` (secure) | `false` | ai | Write a summary of the day |
| `ai.advisor.enabled` (secure) | `false` | ai | Show the advisor |
| `ai.advisor.min_useful_percent` | `60` | ai | Stop asking by itself under this share of useful answers |
| `ai.advisor.panel_daily_limit` | `5` | ai | Calls a day for one panel |
| `ai.advisor.panels_off` | `[]` | ai | Panels left out |
| `ai.advisor.share_percent` | `50` | ai | Share of the caps of the AI it may use |
| `ai.airgap_hosts` (secure) | `-` | ai | Private addresses allowed |
| `ai.airgapped` (secure) | `-` | ai | Air-gapped mode of the AI |
| `ai.allow_private_targets` (secure) | `-` | ai | Allow an AI provider on a private address |
| `ai.allowed_repos` | `-` | ai | Repositories it may see |
| `ai.answer_first` | `-` | ai | Answer before the reasoning |
| `ai.answer_language` | `-` | ai | Language of the answers |
| `ai.api_key_env` | `-` | ai | Key variable |
| `ai.assistant.can_propose` (secure) | `false` | ai | The assistant may propose actions |
| `ai.assistant.enabled` (secure) | `-` | ai | Assistant panel |
| `ai.assistant.max_context` | `-` | ai | Context sent per question |
| `ai.assistant.max_tool_calls` | `-` | ai | Tool calls per question |
| `ai.assistant.tools` (secure) | `-` | ai | Tools it may use |
| `ai.auto.changes` | `true` | ai | Send what changed since the last green run |
| `ai.auto.daily_cost_limit` | `0.5` | ai | Estimated cost a day, at most |
| `ai.auto.daily_limit` | `100` | ai | Automatic analyses a day, at most |
| `ai.auto.enabled` (secure) | `false` | ai | Analyse each new real red run by itself |
| `ai.auto.history` | `5` | ai | Earlier failures of the repository sent with the question |
| `ai.auto.max_per_cycle` | `3` | ai | Analyses in one cycle |
| `ai.auto.min_useful_percent` | `60` | ai | Stop when fewer of the answers are useful than |
| `ai.auto.notify` | `true` | ai | Send the analysis to the notification channels |
| `ai.auto.propose_lessons` | `true` | ai | Propose a lesson when a later commit fixes a red run |
| `ai.auto.repo_daily_limit` | `10` | ai | Analyses a day for one repository |
| `ai.base_url` (secure) | `-` | ai | Endpoint of an OpenAI-compatible service |
| `ai.catalog.enabled` (secure) | `-` | ai | Check the model against the provider's list |
| `ai.catalog.fit_context` | `-` | ai | Fit the input to the context window |
| `ai.catalog.max_requests_per_day` | `-` | ai | Requests for the list per day |
| `ai.catalog.ttl_minutes` | `-` | ai | Life of the list of models |
| `ai.chat.enabled` (secure) | `false` | ai | Free chat with the AI |
| `ai.cost_limit_daily` | `-` | ai | Estimated cost per day (all models) |
| `ai.daily_limit` | `-` | ai | Calls per day |
| `ai.events` | `-` | ai | Events it may analyse |
| `ai.fallback` (secure) | `-` | ai | Models to try when the main one fails |
| `ai.fallback_after_seconds` | `-` | ai | Give up the main model after |
| `ai.fallback_cloud_allowed` (secure) | `-` | ai | Providers on the internet allowed as a fallback |
| `ai.fallback_max_attempts` | `-` | ai | Most models tried per question |
| `ai.max_input_chars` | `-` | ai | Input size |
| `ai.max_output_chars` | `-` | ai | Answer size |
| `ai.model` | `-` | ai | Model |
| `ai.model_cost_limit_daily` | `-` | ai | Estimated cost per model per day |
| `ai.model_daily_limit` | `-` | ai | Calls per model per day |
| `ai.ollama_url` | `-` | ai | Ollama address |
| `ai.panel.enabled` (secure) | `false` | ai | Keep what the AI says in a panel of its own |
| `ai.panel.history` | `100` | ai | Entries kept, at most |
| `ai.panel.keep_days` | `7` | ai | Days an entry is kept |
| `ai.panel.wall` (secure) | `false` | ai | Show the panel of the AI on wall screens |
| `ai.panel.wall_daily_limit` | `10` | ai | Calls a day from wall screens, at most |
| `ai.panel.wall_write` (secure) | `false` | ai | Let a wall screen send messages to the AI |
| `ai.prompt_log.enabled` (secure) | `-` | ai | Local record of prompts |
| `ai.prompt_log.keep` | `-` | ai | Prompts kept |
| `ai.provider` (secure) | `"none"` | ai | AI service |
| `ai.rag.enabled` (secure) | `false` | ai | Similar alerts by a local embedding model |
| `ai.rag.max_mb` | `200` | ai | Largest size of the index (MB) |
| `ai.rag.model` | `""` | ai | Embedding model |
| `ai.rag.url` (secure) | `"http://127.0.0.1:11434"` | ai | Address of the local model |
| `ai.redact.extra_patterns` (secure) | `-` | ai | Patterns to always hide |
| `ai.redact.extra_terms` (secure) | `-` | ai | Words to always hide |
| `ai.report_summary.enabled` | `-` | ai | AI draft for the summary of a report |
| `ai.similar.enabled` | `-` | ai | Similar alerts |
| `ai.similar.max` | `-` | ai | Most similar alerts |
| `ai.skill` | `-` | ai | Give the AI its guide |
| `ai.skill_max_chars` | `-` | ai | Size of the guide in the prompt |
| `ai.tasks.alert.max_input_chars` | `-` | ai | Input limit (0 = the general one) |
| `ai.tasks.alert.max_output_chars` | `-` | ai | Output limit (0 = the general one) |
| `ai.tasks.alert.model` | `-` | ai | Model (empty = the general one) |
| `ai.tasks.alert.provider` (secure) | `-` | ai | Provider (empty = the general one) |
| `ai.tasks.alert.timeout_seconds` | `-` | ai | Time limit (0 = the general one) |
| `ai.tasks.build.max_input_chars` | `-` | ai | Input limit (0 = the general one) |
| `ai.tasks.build.max_output_chars` | `-` | ai | Output limit (0 = the general one) |
| `ai.tasks.build.model` | `-` | ai | Model (empty = the general one) |
| `ai.tasks.build.provider` (secure) | `-` | ai | Provider (empty = the general one) |
| `ai.tasks.build.timeout_seconds` | `-` | ai | Time limit (0 = the general one) |
| `ai.tasks.codeql.max_input_chars` | `-` | ai | Input limit (0 = the general one) |
| `ai.tasks.codeql.max_output_chars` | `-` | ai | Output limit (0 = the general one) |
| `ai.tasks.codeql.model` | `-` | ai | Model (empty = the general one) |
| `ai.tasks.codeql.provider` (secure) | `-` | ai | Provider (empty = the general one) |
| `ai.tasks.codeql.timeout_seconds` | `-` | ai | Time limit (0 = the general one) |
| `ai.tasks.diagnose.max_input_chars` | `-` | ai | Input limit (0 = the general one) |
| `ai.tasks.diagnose.max_output_chars` | `-` | ai | Output limit (0 = the general one) |
| `ai.tasks.diagnose.model` | `-` | ai | Model (empty = the general one) |
| `ai.tasks.diagnose.provider` (secure) | `-` | ai | Provider (empty = the general one) |
| `ai.tasks.diagnose.timeout_seconds` | `-` | ai | Time limit (0 = the general one) |
| `ai.tasks.report.max_input_chars` | `-` | ai | Input limit (0 = the general one) |
| `ai.tasks.report.max_output_chars` | `-` | ai | Output limit (0 = the general one) |
| `ai.tasks.report.model` | `-` | ai | Model (empty = the general one) |
| `ai.tasks.report.provider` (secure) | `-` | ai | Provider (empty = the general one) |
| `ai.tasks.report.timeout_seconds` | `-` | ai | Time limit (0 = the general one) |
| `ai.timeout_seconds` | `-` | ai | Time limit |
| `ai.untrusted_text_max` | `-` | ai | Size of outside text |
| `ai_alerts.brief_max_bytes` | `2048` | ai | Size of the brief |
| `ai_alerts.brief_only_prefixes` | `-` | ai | Repositories of the brief |
| `ai_alerts.brief_skip_prefixes` | `-` | ai | Repositories left out of the brief |
| `ai_alerts.briefs.access_log` | `false` | ai | Record of the briefs read |
| `ai_alerts.cascade.enabled` | `true` | ai | Group alerts that fall together |
| `ai_alerts.client_hook.block_on_stop` (secure) | `false` | ai | Ask the AI to look before it ends a turn |
| `ai_alerts.client_hook.cooldown_minutes` | `20` | ai | Minutes between requests |
| `ai_alerts.client_hook.enabled` | `true` | ai | Gate script for AI tools |
| `ai_alerts.client_hook.max_chars` | `2400` | ai | Characters shown |
| `ai_alerts.client_hook.max_lines` | `12` | ai | Alert lines shown |
| `ai_alerts.client_hook.repeat_minutes` | `-` | ai | Do not repeat the same brief for |
| `ai_alerts.client_hook.stale_hours` | `3` | ai | Warn when the brief is older than |
| `ai_alerts.diagnose.enabled` (secure) | `false` | ai | Read the failing step of a red run |
| `ai_alerts.diagnose.executed_refs` (secure) | `false` | ai | Name references that ran another commit |
| `ai_alerts.diagnose.log_lines` | `10` | ai | Lines of log kept |
| `ai_alerts.diagnose.max_bytes` | `1500` | ai | Size of a diagnosis |
| `ai_alerts.diagnose.max_per_cycle` | `3` | ai | Diagnoses per cycle |
| `ai_alerts.diagnose.startup_lint` (secure) | `false` | ai | Explain a run that did not start |
| `ai_alerts.enabled` | `false` | ai | Write the alert feed for AIs |
| `ai_alerts.folder` | `""` | ai | Folder of the feed |
| `ai_alerts.heartbeat.enabled` | `true` | ai | Note when an AI reads the feed |
| `ai_alerts.heartbeat.window_minutes` | `15` | ai | An AI counts as connected for |
| `ai_alerts.hook.enabled` (secure) | `false` | ai | Tell a script of mine about a new real alert |
| `ai_alerts.hook.max_per_hour` | `6` | ai | Hook calls per hour |
| `ai_alerts.hook.url` (secure) | `""` | ai | Local address of the hook |
| `ai_alerts.stream.enabled` (secure) | `false` | ai | Stream of alerts for AIs |
| `ai_alerts.stream.max_clients` | `3` | ai | Streams at once |
| `ai_alerts.stream.max_seconds` | `3600` | ai | Longest stream |
| `ai_notify.confirmed_provider` (secure) | `""` | ai | Confirm the provider (type its name) |
| `ai_notify.cost_per_call_cents` (secure) | `5` | ai | Cost of one notice (cents) |
| `ai_notify.enabled` (secure) | `false` | ai | Tell an external AI about new real alerts |
| `ai_notify.max_calls_per_hour` (secure) | `4` | ai | Notices per hour at most |
| `ai_notify.max_cost_per_hour_cents` (secure) | `50` | ai | Cost cap per hour (cents) |
| `ai_notify.timeout_seconds` (secure) | `30` | ai | Seconds to wait for the answer |
| `airgapped` (secure) | `false` | basic | Air-gapped installation |
| `alerts.digest.minutes` | `0` | sentinel | Minutes between summaries (0 = off) |
| `alerts.digest.threshold` | `10` | sentinel | Notifications per hour before summarising |
| `alerts.group.by_commit` | `false` | sentinel | Group new reds of the same commit |
| `alerts.group.min` | `3` | sentinel | Workflows needed to group |
| `alerts.mute_hours` | `-` | sentinel | Hours of a silence |
| `alerts.service.enabled` | `false` | sentinel | Treat short crons as services |
| `alerts.service.failures` | `3` | sentinel | Failures in a row before it alerts |
| `alerts.service.rate_percent` | `0` | sentinel | Or when this share of its last runs failed |
| `alerts.service.workflows` | `[]` | sentinel | More workflows of the service class |
| `alerts.silences` | `[]` | sentinel | Permanent silences |
| `alerts.silences_expire_days` | `0` | sentinel | Days after the review date when a silence expires |
| `analytics.enabled` | `-` | analytics | Analytics on |
| `analytics.flaky` | `-` | analytics | Flaky detection |
| `analytics.jobs_budget_s` | `-` | analytics | Time for reading jobs per cycle |
| `analytics.jobs_per_cycle` | `-` | analytics | Jobs read per cycle |
| `analytics.keep_days` | `-` | analytics | History |
| `analytics.max_samples` | `-` | analytics | Most samples |
| `analytics.min_samples` | `-` | analytics | Least samples |
| `analytics.query_timeout_s` | `-` | analytics | Time ceiling of a heavy query |
| `analytics.slow_factor` | `-` | analytics | Slower than usual |
| `analytics.slow_min_days` | `-` | analytics | Slower: least history |
| `analytics.slow_min_seconds` | `-` | analytics | Slower: least difference |
| `analytics.steps` | `-` | analytics | Time per step |
| `api.cursor_ttl_seconds` | `900` | advanced | Seconds a page cursor lives |
| `api.default_limit` | `50` | advanced | Items per page |
| `api.experimental_routes` | `false` | advanced | Routes that are not frozen in /api/v1/ |
| `api.gzip_min_bytes` | `1024` | advanced | Smallest answer to compress (bytes) |
| `api.max_limit` | `200` | advanced | Most items per page |
| `api.v1_enabled` | `"auto"` | advanced | Read API under /api/v1/ |
| `audit_checkpoints.enabled` (secure) | `false` | compliance | Signed checkpoints of the log of actions |
| `audit_dir` | `""` | paths | Folder of audit files |
| `audit_export.allow_private_targets` (secure) | `false` | compliance | Allow private addresses |
| `audit_export.batch` (secure) | `100` | compliance | Lines per send |
| `audit_export.ca_file` (secure) | `""` | compliance | Certificate authority file |
| `audit_export.enabled` (secure) | `false` | compliance | Export the log of actions |
| `audit_export.host` (secure) | `""` | compliance | Syslog server |
| `audit_export.max_mb` (secure) | `50` | compliance | Size of the export file |
| `audit_export.path` (secure) | `""` | compliance | File of the export |
| `audit_export.port` (secure) | `6514` | compliance | Syslog port |
| `audit_export.spool_mb` (secure) | `50` | compliance | Waiting limit before the alert |
| `audit_export.target` (secure) | `"file"` | compliance | Destination kind |
| `audit_export.tls` (secure) | `true` | compliance | Syslog with TLS |
| `audit_export.token_env` (secure) | `""` | compliance | Variable with the token |
| `audit_export.url` (secure) | `""` | compliance | Address of the HTTP receiver |
| `audit_feed.clone_alert.bot_patterns` | `["-bot", "_bot", "deploy", "guardian"]` | sentinel | Names that are robots |
| `audit_feed.clone_alert.check_minutes` | `30` | sentinel | Minutes between two reads of the audit log |
| `audit_feed.clone_alert.enabled` | `false` | sentinel | Warn about abnormal clones |
| `audit_feed.clone_alert.threshold` | `5` | sentinel | Repositories cloned before warning |
| `audit_feed.clone_alert.window_hours` | `24` | sentinel | Window of the clones (hours) |
| `audit_log.enabled` (secure) | `-` | sentinel | Log of actions on |
| `audit_log.keep_generations` (secure) | `-` | sentinel | Rotated files kept |
| `audit_log.maintainers_can_read` (secure) | `-` | sentinel | Maintainers may read it |
| `audit_log.max_mb` | `-` | sentinel | Size before it is rotated |
| `audit_log.required` (secure) | `-` | sentinel | No action without the log |
| `auth.allow_bearer` (secure) | `false` | advanced | Tokens for scripts and apps |
| `auth.audit` (secure) | `true` | advanced | Audit of the accesses |
| `auth.enabled` (secure) | `false` | advanced | Team mode: users and roles |
| `auth.hide_private_from_viewers` (secure) | `false` | advanced | Hide private repositories from viewers |
| `auth.lockout_minutes` (secure) | `15` | advanced | Lock time |
| `auth.max_failed_logins` (secure) | `5` | advanced | Wrong passwords before a lock |
| `auth.min_length` (secure) | `10` | advanced | Shortest password |
| `auth.session_hours` (secure) | `12` | advanced | Session length |
| `auth.stream_revalidate_min` (secure) | `10` | advanced | Look at a live stream's session every |
| `backpressure.enabled` | `false` | polling | Limit the reads of a cycle (backpressure) |
| `backpressure.max_reads_per_cycle` | `0` | polling | Most reads per cycle (0 = no fixed limit) |
| `backpressure.min_reads` | `20` | polling | Fewest reads per cycle when it cuts |
| `backpressure.shed_percent` | `150` | polling | Cut the reads when a cycle lasts this share of the pause |
| `cache.etag.enabled` | `true` | cache | Conditional reads on |
| `cache.etag.max_mb` | `40` | cache | Largest size of the cache file |
| `cache.etag.revalidate_active` | `true` | cache | Read lists with running work in full |
| `cache.etag.save_every_s` | `1800` | cache | Write the large data files at most every |
| `cache.etag.skip_stateful` | `true` | cache | Always read live state in full |
| `cache.etag.ttl_hours` | `24` | cache | Entry lifetime |
| `cache.heavy_fresh_s` | `5` | cache | Fresh for |
| `cache.negative_ttl_s` | `300` | cache | Remember a refusal for |
| `cache.stale_serve_h` | `1` | cache | Serve a stale copy for |
| `central.max_age_minutes` | `120` | quota | Minutes before the central panel is behind |
| `central.source` (secure) | `"off"` | quota | Central panel as a base line |
| `chatops.allowed_channels` (secure) | `[]` | webhook | Allowed channels |
| `chatops.allowed_teams` (secure) | `[]` | webhook | Allowed teams or servers |
| `chatops.allowed_users` (secure) | `[]` | webhook | Allowed users |
| `chatops.allowed_words` (secure) | `["help", "status", "alerts", "red", "queue", "score"]` | webhook | Commands the chat may run |
| `chatops.discord.enabled` (secure) | `false` | webhook | Discord on |
| `chatops.discord.public_key_env` (secure) | `"MONITOR_DISCORD_PUBLIC_KEY"` | webhook | Environment variable with the Discord public key |
| `chatops.discord.state` | `-` | webhook | Discord public key |
| `chatops.enabled` (secure) | `false` | webhook | Chat commands (Slack and Discord) |
| `chatops.links` (secure) | `true` | webhook | Link to the repository |
| `chatops.max_age_seconds` | `300` | webhook | Oldest request accepted |
| `chatops.max_rows` | `8` | webhook | Rows per answer |
| `chatops.rate_per_channel_per_minute` | `20` | webhook | Commands per channel per minute |
| `chatops.rate_per_minute` | `60` | webhook | Commands per minute (whole chat) |
| `chatops.rate_per_user_per_minute` | `6` | webhook | Commands per user per minute |
| `chatops.show_repo_names` (secure) | `"public"` | webhook | Repository names in the chat |
| `chatops.slack.enabled` (secure) | `false` | webhook | Slack on |
| `chatops.slack.signing_secret_env` (secure) | `"MONITOR_SLACK_SIGNING_SECRET"` | webhook | Environment variable with the Slack signing secret |
| `chatops.slack.state` | `-` | webhook | Slack signing secret |
| `ci.automation_counts` | `false` | sentinel | Count automation workflows |
| `ci.branches_by_repo` | `[]` | sentinel | Branches to watch, by repository |
| `ci.copilot_alerts` | `false` | sentinel | Notice when Copilot workflows fail |
| `ci.count_fork_runs` | `false` | sentinel | Count runs of forks |
| `ci.dependabot_alerts` | `true` | sentinel | Alert when the Dependabot updates fail |
| `ci.disabled_apart` | `true` | sentinel | A workflow switched off by hand is not red |
| `ci.dormant_repos` | `true` | sentinel | Count dormant and inactive repositories apart |
| `ci.extra_branches` | `[]` | sentinel | Maintenance branches to watch |
| `ci.failed_jobs.enabled` | `false` | sentinel | Show which jobs of a red run failed |
| `ci.failed_jobs.group_by` | `"auto"` | sentinel | Group jobs by |
| `ci.failed_jobs.max_per_cycle` | `4` | sentinel | Runs read per cycle |
| `ci.fork_own_ci_days` | `90` | sentinel | Days of own CI that a fork needs |
| `ci.forks_need_own_ci` | `true` | sentinel | Judge only the forks that have a CI of their own |
| `ci.group.min` | `2` | sentinel | Workflows needed for a shared cause |
| `ci.group.reusable` | `false` | sentinel | Group reds by shared workflow |
| `ci.inactive_days` | `90` | sentinel | Days until a workflow is inactive |
| `ci.orphan_workflows` | `false` | sentinel | List orphan workflows |
| `ci.red_age_days` | `30` | sentinel | Days until a red ages |
| `ci.red_ages` | `true` | sentinel | A red nobody attends to ages |
| `ci.red_events` | `["push", "schedule", "workflow_dispatch", "merge_group", "workflow_run", "repository_dispatch"]` | sentinel | Events that can make a branch red |
| `ci.rerun_timing` | `false` | sentinel | Ask GitHub for the duration of re-runs |
| `ci.reusable_out_of_rankings` | `false` | sentinel | Keep reusable workflows out of the failure lists |
| `ci.stale_result_hours` | `0` | sentinel | Hours until a result is called stale |
| `ci.streak_by_commit` | `true` | sentinel | Count failing commits, not runs |
| `ci.stuck.awaiting_stuck` | `true` | sentinel | A run waiting for approval can be stuck |
| `ci.stuck.congestion_max_minutes` | `120` | sentinel | Longest wait that still counts as congestion |
| `ci.stuck.congestion_repos` | `5` | sentinel | Repositories with a queue that mean congestion |
| `ci.stuck.ghost_days` | `7` | sentinel | Days in the queue until a run is a ghost |
| `ci.stuck.ghost_enabled` | `true` | sentinel | Tell apart runs queued for days |
| `ci.stuck.learned` | `false` | sentinel | Learn the limit of each workflow |
| `ci.stuck.margin` | `2.0` | sentinel | Margin over that duration |
| `ci.stuck.max_minutes` | `720` | sentinel | Largest learned limit |
| `ci.stuck.min_minutes` | `30` | sentinel | Smallest learned limit |
| `ci.stuck.min_samples` | `3` | sentinel | Finished runs needed to learn |
| `ci.stuck.no_runner_check` | `false` | sentinel | Name a label nobody has |
| `ci.stuck.percentile` | `95` | sentinel | Percentile of the durations |
| `ci.stuck.queue_minutes` | `0` | sentinel | Limit for a run waiting for a runner |
| `ci.stuck.runner_minutes` | `[]` | sentinel | Fixed limits per runner label |
| `ci.stuck.side_run_issues` | `true` | sentinel | Issues of a manual attempt on a side branch are information |
| `ci.stuck.side_run_window_minutes` | `120` | sentinel | How long before the issue the attempt may have started |
| `ci.stuck.workflow_minutes` | `[]` | sentinel | Fixed limits per workflow |
| `cli.default_format` | `"text"` | general | Default format of the command line |
| `cli.prefer_v1` | `true` | advanced | The command line asks /api/v1/ first |
| `cli.status_codes` | `"classic"` | general | Exit codes of status |
| `cli.watch.branch_timeout_seconds` | `900` | general | How long watch branch waits |
| `cli.watch.default_interval_seconds` | `5` | general | Usual interval of watch |
| `cli.watch.min_interval_seconds` | `2` | general | Fastest refresh of watch |
| `cold_refresh_seconds` | `1200` | polling | Refresh of cold repositories |
| `cold_runs_per_repo` | `10` | polling | Runs read per cold repository |
| `compare.cache_seconds` | `60` | sentinel | Keep the answer (seconds) |
| `compare.default_days_filter` | `"all"` | sentinel | Days counted |
| `compare.default_window_days` | `7` | sentinel | Default period (days) |
| `compare.enabled` | `false` | sentinel | Compare periods |
| `compare.include_in_report` | `false` | sentinel | Add to the scheduled report |
| `compare.min_days_of_history` | `14` | sentinel | Least days watched |
| `compare.min_repo_runs` | `3` | sentinel | Least runs per repository |
| `compare.min_resolved` | `3` | sentinel | Least resolved alerts |
| `compare.min_runs_per_window` | `20` | sentinel | Least finished runs per period |
| `compare.min_snapshots` | `12` | sentinel | Least hourly snapshots |
| `compare.progressive` | `false` | sentinel | Answer a long window at once and finish it in the background |
| `compare.progressive_days` | `7` | sentinel | Days of the first answer |
| `compare.top_changes` | `10` | sentinel | Rows in the changes |
| `compare.workdays` | `["1", "2", "3", "4", "5"]` | sentinel | Workdays |
| `config_check.strict` | `false` | basic | Refuse to start with a bad configuration |
| `discover_limit` | `1000` | polling | Repositories listed |
| `discover_refresh_seconds` | `3600` | polling | Search for new repositories |
| `discovery.auto_frequency` | `false` | basic | Adjust the refresh to the real activity |
| `discovery.events` | `true` | basic | Tell me about new, vanished and archived repositories |
| `discovery.fork_checks_per_pass` | `30` | basic | Forks checked per listing |
| `discovery.fork_ci_days` | `90` | basic | A fork is maintained if its CI ran in the last |
| `discovery.fork_policy` | `"show"` | basic | Forks |
| `discovery.hide` | `[]` | basic | Leave out repositories of these kinds |
| `discovery.min_keep_pct` | `-` | basic | Smallest listing believed (%) |
| `discovery.skip_archived` | `true` | basic | Leave out archived repositories |
| `discovery.suggest_groups` | `true` | basic | Suggest groups for unclassified repositories |
| `dispatch.required_ci` | `["ci.yml"]` | advanced | Workflows that must pass before a build is fired |
| `display.blink_red_tiles` | `true` | general | Blink red tiles |
| `display.density` | `"normal"` | general | Density of the page |
| `display.live_throttle_s` | `30` | general | Seconds between updates while you read |
| `display.palette` | `"default"` | general | Colours for colour blindness |
| `display.reduce_motion` | `"auto"` | general | Less movement |
| `display.timezone` | `"local"` | general | Time zone of the texts |
| `display.whats_new` | `true` | general | Show what's new after an update |
| `ecosystems` | `"all"` | general | Ecosystems watched |
| `ecosystems_file` | `-` | paths | Ecosystems file |
| `events_feed.enabled` | `false` | polling | Find changes with the events of the account |
| `events_feed.interval_seconds` | `60` | polling | Seconds between reads of the events |
| `events_feed.max_per_tick` | `20` | polling | Repositories read again per turn |
| `events_feed.owner_kind` | `"auto"` | polling | Kind of account |
| `exclude` | `[]` | general | Repositories to skip |
| `expected_red.enabled` | `false` | sentinel | Expected red |
| `expected_red.max_days` | `30` | sentinel | Most days of an expected red |
| `external_ci.alert.enabled` | `true` | extci | Alert on a failed external build |
| `external_ci.alert.level` | `"error"` | extci | Level of that alert |
| `external_ci.allow_private_targets` (secure) | `false` | extci | Allow private addresses |
| `external_ci.azure.enabled` (secure) | `false` | extci | Azure Pipelines sources (experimental) |
| `external_ci.breaker.failures` | `3` | extci | Failures before waiting longer |
| `external_ci.buildbot.max_builders` | `50` | extci | Buildbot: builders at most |
| `external_ci.enabled` (secure) | `false` | extci | Read external CI sources |
| `external_ci.experimental` | `true` | extci | Show the experimental label |
| `external_ci.gitlab.max_pipelines` | `30` | extci | GitLab: pipelines at most |
| `external_ci.jenkins.enabled` (secure) | `false` | extci | Jenkins sources (experimental) |
| `external_ci.logs.enabled` (secure) | `false` | extci | Fetch the end of failed logs |
| `external_ci.logs.keep_hours` | `72` | extci | Hours a log is kept |
| `external_ci.logs.max_kb` | `64` | extci | Log tail size (KB) |
| `external_ci.logs.tail_lines` | `200` | extci | Log tail lines |
| `external_ci.max_bytes` | `2000000` | extci | Largest answer (bytes) |
| `external_ci.refresh_seconds` | `600` | extci | Seconds between reads |
| `external_ci.sources` (secure) | `[]` | extci | Sources |
| `external_ci.timeout_s` | `15` | extci | Time limit of a read (seconds) |
| `extra_reader.any_folder` (secure) | `false` | quota | Accept the token file from any folder |
| `extra_reader.enabled` (secure) | `false` | quota | Read also with a second account |
| `extra_reader.file` (secure) | `""` | quota | File with the token of the second account |
| `finops.by_change` | `false` | advanced | Cost of the CI by kind of change |
| `finops.co2` | `false` | advanced | Estimate the carbon of the CI minutes |
| `finops.co2_grams_per_kwh` | `400` | advanced | Grams of CO2 per kWh of the grid (for the carbon estimate) |
| `finops.co2_watts` | `40` | advanced | Watts of a runner (for the carbon estimate) |
| `finops.jobs_per_cycle` | `0` | advanced | Jobs read per cycle for their system |
| `fleet.cctray` (secure) | `false` | fleetapi | CCTray feed (read only) |
| `fleet.disabled` | `[]` | fleetapi | Repositories and groups switched off |
| `fleet.fork_behind` | `false` | general | Show how far a fork is behind its original |
| `fleet.fork_behind_per_call` | `5` | general | Forks read per round for the column behind the original |
| `fleet.group_by` | `"ecosystem"` | general | Group the fleet by |
| `fleet.labels` | `[]` | general | Labels by repository name |
| `fleet.meta_columns` | `[]` | general | Metadata columns of the repositories |
| `fleet.meta_per_call` | `20` | general | Files read per round for the metadata columns |
| `fleet.meta_ttl_hours` | `6` | general | Hours before a metadata value is read again |
| `fleet.page_size` | `50` | general | Repositories per page |
| `fleet.roles` | `["release=*release*|*publish*", "nightly=*nightly*|*schedule*", "benchmark=*bench*", "docs=*doc*|*pages*", "build=*build*|*firmware*|*package*", "test=*test*|*ci*|*check*"]` | fleetapi | Columns by role of workflow |
| `fleet.saved_filters` | `[]` | general | Saved filters |
| `fleet.security_api` (secure) | `false` | fleetapi | API of secret and code scanning alerts |
| `fleet.show_all_active` | `true` | general | Every run that is going |
| `fleet.sort` | `"risk"` | general | Order inside a group |
| `follow.annotations` (secure) | `false` | follow | Show the annotations of finished jobs |
| `follow.dependencies` | `true` | follow | Show what each job waits for |
| `follow.enabled` (secure) | `false` | follow | Follow the runs in progress |
| `follow.interval_s` | `8` | follow | Seconds between readings |
| `follow.max_calls_per_hour` | `600` | follow | Charged requests per hour, at most |
| `follow.max_runs` | `5` | follow | Runs followed at once |
| `follow.quota_floor` | `1000` | follow | Stop when this many requests are left |
| `follow.step_logs` (secure) | `false` | follow | Offer the log of each step of a finished job |
| `follow.wake_on_webhook` | `false` | follow | Read at once on a webhook event |
| `github_actions.allowed` (secure) | `["rerun_failed", "cancel"]` | advanced | Actions that can be planned |
| `github_actions.comment_on_target` (secure) | `false` | advanced | Comment on the issue or pull request |
| `github_actions.enabled` (secure) | `false` | advanced | Allow actions on GitHub |
| `github_actions.merge_method` (secure) | `"squash"` | advanced | Merge method |
| `github_actions.operator` | `""` | advanced | Name of the operator |
| `github_actions.preflight` (secure) | `true` | advanced | Check the permission before planning |
| `github_actions.require_reason` (secure) | `true` | advanced | A reason and an operator for every action |
| `github_actions.writer_lock` (secure) | `true` | advanced | Only one monitor writes |
| `github_app.app_id` (secure) | `""` | quota | App number (app_id) |
| `github_app.enabled` (secure) | `false` | quota | Read with a GitHub App |
| `github_app.installation_id` (secure) | `""` | quota | Installation number (optional) |
| `github_app.key_path` (secure) | `""` | quota | Path of the private key |
| `github_app.openssl_path` (secure) | `-` | quota | Path of the program openssl |
| `github_app.share_reads` (secure) | `false` | quota | Let tools take a read-only token of the App |
| `github_owner` | `""` | general | GitHub account |
| `github_status.enabled` (secure) | `false` | polling | Show the state of GitHub |
| `github_status.interval_seconds` | `300` | polling | Seconds between reads of the state |
| `github_status.mark_reds` | `true` | polling | Mark the reds of an incident |
| `github_status.quiet_notices` | `false` | polling | Hold the notices of an incident |
| `github_token.enabled` (secure) | `false` | advanced | Keep a GitHub token in the monitor |
| `github_token.store` (secure) | `"auto"` | advanced | Where the token is kept |
| `heartbeat.enabled` (secure) | `false` | outputs | Send the outside heartbeat |
| `heartbeat.fail_suffix` | `""` | outputs | Address ending for a failure |
| `heartbeat.interval_seconds` | `300` | outputs | Seconds between pings |
| `heartbeat.send_state` | `true` | outputs | Send the version and the state in the ping |
| `heartbeat.url_env` (secure) | `"MONITOR_HEARTBEAT_URL"` | outputs | Variable with the address to ping |
| `hot_hours` | `3` | polling | A repository is hot for |
| `issues_refresh_seconds` | `180` | polling | Refresh of issues |
| `kiosk.enabled` | `false` | general | Kiosk profile |
| `kiosk.font_scale_percent` | `150` | general | Type size of the kiosk |
| `kiosk.high_contrast` | `false` | general | High contrast in the kiosk |
| `kiosk.rotate_seconds` | `30` | general | Seconds between tabs in the kiosk |
| `kiosk.rotate_views` | `false` | general | Turn through the tabs of a preset |
| `kiosk.safe_margin_percent` | `0` | general | Safe margin of the kiosk |
| `kiosk.scale_with_window` | `false` | general | Kiosk type grows with the window |
| `language` | `""` | general | Language of the tools |
| `lessons.allow_write` (secure) | `false` | ai | Allow writing lessons |
| `lessons.blocked_egress` | `false` | ai | Tell refused destinations apart |
| `lessons.brief_max_bytes` | `3000` | ai | Size of ai/LESSONS.md |
| `lessons.enabled` | `true` | ai | Keep the book of failures |
| `lessons.max_entries` | `5000` | ai | Most lines in the book |
| `lessons.oidc_exchange` | `false` | ai | Tell refused identity exchanges apart |
| `lessons.recurring_from` | `2` | ai | A kind of failure repeats from |
| `lessons.retention_days` | `180` | ai | Keep failures for |
| `limits.memory_mb` | `512` | polling | Memory the held runs may take |
| `limits.warn_percent` | `80` | polling | Warn at this share of a limit |
| `lint.actions.allowed` | `-` | lint | Allowed actions |
| `lint.actions.forbidden` | `-` | lint | Forbidden actions |
| `lint.actions_table.enabled` (secure) | `-` | lint | Your table of retired actions |
| `lint.allowed_binaries` | `-` | lint | Binaries that are allowed in a repository |
| `lint.allowed_registries` | `-` | lint | Image registries that are allowed |
| `lint.anonymous_public` (secure) | `-` | lint | Read public repositories without any credential |
| `lint.api.max_calls_per_tick` | `-` | lint | API calls per cycle for workflow files |
| `lint.api.max_files_per_repo` | `-` | lint | Workflow files read per repository |
| `lint.api.refresh_seconds` | `-` | lint | Read a repository again after |
| `lint.branches.enabled` | `-` | lint | Also read the other branches |
| `lint.branches.max` | `-` | lint | Branches to read |
| `lint.cloud_trust_owners` | `-` | lint | Owners you trust in jobs with a cloud identity |
| `lint.compromised_actions` | `-` | lint | Compromised actions of your own list |
| `lint.enabled` | `-` | lint | Linter on |
| `lint.evaluate.enabled` | `-` | lint | Evaluate expressions and matrices |
| `lint.exposure.enabled` | `-` | lint | Say who can start each workflow |
| `lint.ignore` | `-` | lint | Ignored findings |
| `lint.immutable_release_ok` | `-` | lint | A tag of an immutable release counts as pinned |
| `lint.in_report` | `-` | lint | Warn in the report |
| `lint.ledger_file` | `-` | lint | File that remembers the commits of tags and branches |
| `lint.local_actions.enabled` | `-` | lint | Also lint your composite actions |
| `lint.lock_max_age_days` | `-` | lint | Days a workflow lockfile may be old |
| `lint.maintenance.inactive` | `-` | lint | Also report actions without activity |
| `lint.maintenance.inactive_years` | `-` | lint | Years without activity |
| `lint.maintenance.max_calls_per_tick` | `-` | lint | Reads of actions per scan |
| `lint.maintenance.refresh_seconds` | `-` | lint | Ask about an action again after |
| `lint.moving_tags` | `-` | lint | Tags that move |
| `lint.online.cooldown_days` | `-` | lint | Days a new action version should wait |
| `lint.online.max_calls` | `-` | lint | Calls per run of the rules that ask GitHub |
| `lint.own_owners` | `-` | lint | Accounts whose actions are your own |
| `lint.phone_home_actions` | `-` | lint | Actions of your own that call home |
| `lint.phone_home_allowed` | `-` | lint | Actions whose destination you accept |
| `lint.phone_home_mirrors` | `-` | lint | Copies of actions whose tags move |
| `lint.policy.enabled` (secure) | `-` | lint | Policy file of the linter |
| `lint.refresh_seconds` | `-` | lint | Scan every |
| `lint.rules.action_metadata.enabled` | `-` | lint | lint.rules.action_metadata.enabled |
| `lint.rules.action_metadata.severity` | `-` | lint | lint.rules.action_metadata.severity |
| `lint.rules.actionlint.enabled` | `-` | lint | lint.rules.actionlint.enabled |
| `lint.rules.actionlint.severity` | `-` | lint | lint.rules.actionlint.severity |
| `lint.rules.adhoc_install.enabled` | `-` | lint | lint.rules.adhoc_install.enabled |
| `lint.rules.adhoc_install.severity` | `-` | lint | lint.rules.adhoc_install.severity |
| `lint.rules.advisory_action.enabled` | `-` | lint | lint.rules.advisory_action.enabled |
| `lint.rules.advisory_action.severity` | `-` | lint | lint.rules.advisory_action.severity |
| `lint.rules.agent_surface.enabled` | `-` | lint | lint.rules.agent_surface.enabled |
| `lint.rules.agent_surface.severity` | `-` | lint | lint.rules.agent_surface.severity |
| `lint.rules.app_key_in_pr.enabled` | `-` | lint | lint.rules.app_key_in_pr.enabled |
| `lint.rules.app_key_in_pr.severity` | `-` | lint | lint.rules.app_key_in_pr.severity |
| `lint.rules.archived_action.enabled` | `-` | lint | lint.rules.archived_action.enabled |
| `lint.rules.artifact_retention.enabled` | `-` | lint | lint.rules.artifact_retention.enabled |
| `lint.rules.artifact_retention.severity` | `-` | lint | lint.rules.artifact_retention.severity |
| `lint.rules.attack_path.enabled` | `-` | lint | lint.rules.attack_path.enabled |
| `lint.rules.attack_path.severity` | `-` | lint | lint.rules.attack_path.severity |
| `lint.rules.bot_automerge.enabled` | `-` | lint | lint.rules.bot_automerge.enabled |
| `lint.rules.bot_automerge.severity` | `-` | lint | lint.rules.bot_automerge.severity |
| `lint.rules.bot_condition.enabled` | `-` | lint | lint.rules.bot_condition.enabled |
| `lint.rules.bot_condition.severity` | `-` | lint | lint.rules.bot_condition.severity |
| `lint.rules.broad_trigger.enabled` | `-` | lint | lint.rules.broad_trigger.enabled |
| `lint.rules.broad_trigger.severity` | `-` | lint | lint.rules.broad_trigger.severity |
| `lint.rules.build_of_fork_code.enabled` | `-` | lint | lint.rules.build_of_fork_code.enabled |
| `lint.rules.build_of_fork_code.severity` | `-` | lint | lint.rules.build_of_fork_code.severity |
| `lint.rules.cache_poisoning.enabled` | `-` | lint | lint.rules.cache_poisoning.enabled |
| `lint.rules.cache_poisoning.severity` | `-` | lint | lint.rules.cache_poisoning.severity |
| `lint.rules.cache_write_privileged.enabled` | `-` | lint | lint.rules.cache_write_privileged.enabled |
| `lint.rules.cache_write_privileged.severity` | `-` | lint | lint.rules.cache_write_privileged.severity |
| `lint.rules.checkout_credentials.enabled` | `-` | lint | lint.rules.checkout_credentials.enabled |
| `lint.rules.checkout_credentials.severity` | `-` | lint | lint.rules.checkout_credentials.severity |
| `lint.rules.composite_action.enabled` | `-` | lint | lint.rules.composite_action.enabled |
| `lint.rules.composite_action.severity` | `-` | lint | lint.rules.composite_action.severity |
| `lint.rules.compromised_action.enabled` | `-` | lint | lint.rules.compromised_action.enabled |
| `lint.rules.compromised_action.severity` | `-` | lint | lint.rules.compromised_action.severity |
| `lint.rules.container_input_name.enabled` | `-` | lint | lint.rules.container_input_name.enabled |
| `lint.rules.container_input_name.severity` | `-` | lint | lint.rules.container_input_name.severity |
| `lint.rules.context_dump.enabled` | `-` | lint | lint.rules.context_dump.enabled |
| `lint.rules.context_dump.severity` | `-` | lint | lint.rules.context_dump.severity |
| `lint.rules.context_unavailable.enabled` | `-` | lint | lint.rules.context_unavailable.enabled |
| `lint.rules.context_unavailable.severity` | `-` | lint | lint.rules.context_unavailable.severity |
| `lint.rules.custom.enabled` | `-` | lint | lint.rules.custom.enabled |
| `lint.rules.custom.severity` | `-` | lint | lint.rules.custom.severity |
| `lint.rules.debug_access.enabled` | `-` | lint | lint.rules.debug_access.enabled |
| `lint.rules.debug_access.severity` | `-` | lint | lint.rules.debug_access.severity |
| `lint.rules.dependabot_cooldown.enabled` | `-` | lint | lint.rules.dependabot_cooldown.enabled |
| `lint.rules.dependabot_cooldown.severity` | `-` | lint | lint.rules.dependabot_cooldown.severity |
| `lint.rules.dependabot_exec.enabled` | `-` | lint | lint.rules.dependabot_exec.enabled |
| `lint.rules.dependabot_exec.severity` | `-` | lint | lint.rules.dependabot_exec.severity |
| `lint.rules.deprecated_runner_syntax.enabled` | `-` | lint | lint.rules.deprecated_runner_syntax.enabled |
| `lint.rules.deprecated_runner_syntax.severity` | `-` | lint | lint.rules.deprecated_runner_syntax.severity |
| `lint.rules.duplicate_step_id.enabled` | `-` | lint | lint.rules.duplicate_step_id.enabled |
| `lint.rules.duplicate_step_id.severity` | `-` | lint | lint.rules.duplicate_step_id.severity |
| `lint.rules.dynamic_vars.enabled` | `-` | lint | lint.rules.dynamic_vars.enabled |
| `lint.rules.dynamic_vars.severity` | `-` | lint | lint.rules.dynamic_vars.severity |
| `lint.rules.env_file_write.enabled` | `-` | lint | lint.rules.env_file_write.enabled |
| `lint.rules.env_file_write.severity` | `-` | lint | lint.rules.env_file_write.severity |
| `lint.rules.escalation_pair.enabled` | `-` | lint | lint.rules.escalation_pair.enabled |
| `lint.rules.escalation_pair.severity` | `-` | lint | lint.rules.escalation_pair.severity |
| `lint.rules.evil_merge.enabled` | `-` | lint | lint.rules.evil_merge.enabled |
| `lint.rules.evil_merge.severity` | `-` | lint | lint.rules.evil_merge.severity |
| `lint.rules.executed_sha.enabled` | `-` | lint | lint.rules.executed_sha.enabled |
| `lint.rules.executed_sha.severity` | `-` | lint | lint.rules.executed_sha.severity |
| `lint.rules.false_green.enabled` | `-` | lint | lint.rules.false_green.enabled |
| `lint.rules.false_green.severity` | `-` | lint | lint.rules.false_green.severity |
| `lint.rules.forbidden_action.enabled` | `-` | lint | lint.rules.forbidden_action.enabled |
| `lint.rules.forbidden_action.severity` | `-` | lint | lint.rules.forbidden_action.severity |
| `lint.rules.fork_artifact.enabled` | `-` | lint | lint.rules.fork_artifact.enabled |
| `lint.rules.fork_artifact.severity` | `-` | lint | lint.rules.fork_artifact.severity |
| `lint.rules.fork_code_with_secrets.enabled` | `-` | lint | lint.rules.fork_code_with_secrets.enabled |
| `lint.rules.fork_code_with_secrets.severity` | `-` | lint | lint.rules.fork_code_with_secrets.severity |
| `lint.rules.fresh_action.enabled` | `-` | lint | lint.rules.fresh_action.enabled |
| `lint.rules.fresh_action.severity` | `-` | lint | lint.rules.fresh_action.severity |
| `lint.rules.github_app_scope.enabled` | `-` | lint | lint.rules.github_app_scope.enabled |
| `lint.rules.github_app_scope.severity` | `-` | lint | lint.rules.github_app_scope.severity |
| `lint.rules.hidden_unicode.enabled` | `-` | lint | lint.rules.hidden_unicode.enabled |
| `lint.rules.hidden_unicode.severity` | `-` | lint | lint.rules.hidden_unicode.severity |
| `lint.rules.image_index_digest.enabled` | `-` | lint | lint.rules.image_index_digest.enabled |
| `lint.rules.image_index_digest.severity` | `-` | lint | lint.rules.image_index_digest.severity |
| `lint.rules.image_registry.enabled` | `-` | lint | lint.rules.image_registry.enabled |
| `lint.rules.image_registry.severity` | `-` | lint | lint.rules.image_registry.severity |
| `lint.rules.image_stale_digest.enabled` | `-` | lint | lint.rules.image_stale_digest.enabled |
| `lint.rules.image_stale_digest.severity` | `-` | lint | lint.rules.image_stale_digest.severity |
| `lint.rules.impostor_commit.enabled` | `-` | lint | lint.rules.impostor_commit.enabled |
| `lint.rules.impostor_commit.severity` | `-` | lint | lint.rules.impostor_commit.severity |
| `lint.rules.injection.enabled` | `-` | lint | lint.rules.injection.enabled |
| `lint.rules.injection.severity` | `-` | lint | lint.rules.injection.severity |
| `lint.rules.input_injection.enabled` | `-` | lint | lint.rules.input_injection.enabled |
| `lint.rules.input_injection.severity` | `-` | lint | lint.rules.input_injection.severity |
| `lint.rules.invalid_cron.enabled` | `-` | lint | lint.rules.invalid_cron.enabled |
| `lint.rules.invalid_cron.severity` | `-` | lint | lint.rules.invalid_cron.severity |
| `lint.rules.invalid_glob.enabled` | `-` | lint | lint.rules.invalid_glob.enabled |
| `lint.rules.invalid_glob.severity` | `-` | lint | lint.rules.invalid_glob.severity |
| `lint.rules.invalid_matrix.enabled` | `-` | lint | lint.rules.invalid_matrix.enabled |
| `lint.rules.invalid_matrix.severity` | `-` | lint | lint.rules.invalid_matrix.severity |
| `lint.rules.lockfile_integrity.enabled` | `-` | lint | lint.rules.lockfile_integrity.enabled |
| `lint.rules.lockfile_integrity.severity` | `-` | lint | lint.rules.lockfile_integrity.severity |
| `lint.rules.masked_failure.enabled` | `-` | lint | lint.rules.masked_failure.enabled |
| `lint.rules.masked_failure.severity` | `-` | lint | lint.rules.masked_failure.severity |
| `lint.rules.missing_action.enabled` | `-` | lint | lint.rules.missing_action.enabled |
| `lint.rules.missing_action.severity` | `-` | lint | lint.rules.missing_action.severity |
| `lint.rules.moving_pr_ref.enabled` | `-` | lint | lint.rules.moving_pr_ref.enabled |
| `lint.rules.moving_pr_ref.severity` | `-` | lint | lint.rules.moving_pr_ref.severity |
| `lint.rules.moving_tag.enabled` | `-` | lint | lint.rules.moving_tag.enabled |
| `lint.rules.moving_tag.severity` | `-` | lint | lint.rules.moving_tag.severity |
| `lint.rules.mutable_ref_moved.enabled` | `-` | lint | lint.rules.mutable_ref_moved.enabled |
| `lint.rules.mutable_ref_moved.severity` | `-` | lint | lint.rules.mutable_ref_moved.severity |
| `lint.rules.mutable_remote_code.enabled` | `-` | lint | lint.rules.mutable_remote_code.enabled |
| `lint.rules.mutable_remote_code.severity` | `-` | lint | lint.rules.mutable_remote_code.severity |
| `lint.rules.no_actions_updates.enabled` | `-` | lint | lint.rules.no_actions_updates.enabled |
| `lint.rules.no_actions_updates.severity` | `-` | lint | lint.rules.no_actions_updates.severity |
| `lint.rules.no_concurrency.enabled` | `-` | lint | lint.rules.no_concurrency.enabled |
| `lint.rules.no_concurrency.severity` | `-` | lint | lint.rules.no_concurrency.severity |
| `lint.rules.no_timeout.enabled` | `-` | lint | lint.rules.no_timeout.enabled |
| `lint.rules.no_timeout.severity` | `-` | lint | lint.rules.no_timeout.severity |
| `lint.rules.obfuscated_code.enabled` | `-` | lint | lint.rules.obfuscated_code.enabled |
| `lint.rules.obfuscated_code.severity` | `-` | lint | lint.rules.obfuscated_code.severity |
| `lint.rules.oidc_exchange.enabled` | `-` | lint | lint.rules.oidc_exchange.enabled |
| `lint.rules.oidc_exchange.severity` | `-` | lint | lint.rules.oidc_exchange.severity |
| `lint.rules.oidc_identity.enabled` | `-` | lint | lint.rules.oidc_identity.enabled |
| `lint.rules.oidc_identity.severity` | `-` | lint | lint.rules.oidc_identity.severity |
| `lint.rules.oidc_subject.enabled` | `-` | lint | lint.rules.oidc_subject.enabled |
| `lint.rules.oidc_subject.severity` | `-` | lint | lint.rules.oidc_subject.severity |
| `lint.rules.oidc_untrusted_action.enabled` | `-` | lint | lint.rules.oidc_untrusted_action.enabled |
| `lint.rules.oidc_untrusted_action.severity` | `-` | lint | lint.rules.oidc_untrusted_action.severity |
| `lint.rules.outdated_action.enabled` | `-` | lint | lint.rules.outdated_action.enabled |
| `lint.rules.outdated_action.severity` | `-` | lint | lint.rules.outdated_action.severity |
| `lint.rules.own_action_main.enabled` | `-` | lint | lint.rules.own_action_main.enabled |
| `lint.rules.own_action_main.severity` | `-` | lint | lint.rules.own_action_main.severity |
| `lint.rules.package_cooldown.enabled` | `-` | lint | lint.rules.package_cooldown.enabled |
| `lint.rules.package_cooldown.severity` | `-` | lint | lint.rules.package_cooldown.severity |
| `lint.rules.package_lifecycle.enabled` | `-` | lint | lint.rules.package_lifecycle.enabled |
| `lint.rules.package_lifecycle.severity` | `-` | lint | lint.rules.package_lifecycle.severity |
| `lint.rules.package_registry.enabled` | `-` | lint | lint.rules.package_registry.enabled |
| `lint.rules.package_registry.severity` | `-` | lint | lint.rules.package_registry.severity |
| `lint.rules.permissions.enabled` | `-` | lint | lint.rules.permissions.enabled |
| `lint.rules.permissions.severity` | `-` | lint | lint.rules.permissions.severity |
| `lint.rules.permissions_top.enabled` | `-` | lint | lint.rules.permissions_top.enabled |
| `lint.rules.permissions_top.severity` | `-` | lint | lint.rules.permissions_top.severity |
| `lint.rules.phone_home_action.enabled` | `-` | lint | lint.rules.phone_home_action.enabled |
| `lint.rules.phone_home_action.severity` | `-` | lint | lint.rules.phone_home_action.severity |
| `lint.rules.pipe_to_shell.enabled` | `-` | lint | lint.rules.pipe_to_shell.enabled |
| `lint.rules.pipe_to_shell.severity` | `-` | lint | lint.rules.pipe_to_shell.severity |
| `lint.rules.pr_target.enabled` | `-` | lint | lint.rules.pr_target.enabled |
| `lint.rules.pr_target.severity` | `-` | lint | lint.rules.pr_target.severity |
| `lint.rules.privilege_escalation.enabled` | `-` | lint | lint.rules.privilege_escalation.enabled |
| `lint.rules.privilege_escalation.severity` | `-` | lint | lint.rules.privilege_escalation.severity |
| `lint.rules.publish_job.enabled` | `-` | lint | lint.rules.publish_job.enabled |
| `lint.rules.publish_job.severity` | `-` | lint | lint.rules.publish_job.severity |
| `lint.rules.ref_version_mismatch.enabled` | `-` | lint | lint.rules.ref_version_mismatch.enabled |
| `lint.rules.ref_version_mismatch.severity` | `-` | lint | lint.rules.ref_version_mismatch.severity |
| `lint.rules.repo_jacking.enabled` | `-` | lint | lint.rules.repo_jacking.enabled |
| `lint.rules.repo_jacking.severity` | `-` | lint | lint.rules.repo_jacking.severity |
| `lint.rules.reusable_call.enabled` | `-` | lint | lint.rules.reusable_call.enabled |
| `lint.rules.reusable_call.severity` | `-` | lint | lint.rules.reusable_call.severity |
| `lint.rules.secret_build_arg.enabled` | `-` | lint | lint.rules.secret_build_arg.enabled |
| `lint.rules.secret_build_arg.severity` | `-` | lint | lint.rules.secret_build_arg.severity |
| `lint.rules.secret_egress.enabled` | `-` | lint | lint.rules.secret_egress.enabled |
| `lint.rules.secret_egress.severity` | `-` | lint | lint.rules.secret_egress.severity |
| `lint.rules.secret_in_command.enabled` | `-` | lint | lint.rules.secret_in_command.enabled |
| `lint.rules.secret_in_command.severity` | `-` | lint | lint.rules.secret_in_command.severity |
| `lint.rules.secrets_in_clear.enabled` | `-` | lint | lint.rules.secrets_in_clear.enabled |
| `lint.rules.secrets_in_clear.severity` | `-` | lint | lint.rules.secrets_in_clear.severity |
| `lint.rules.secrets_inherit.enabled` | `-` | lint | lint.rules.secrets_inherit.enabled |
| `lint.rules.secrets_inherit.severity` | `-` | lint | lint.rules.secrets_inherit.severity |
| `lint.rules.self_hosted_fork.enabled` | `-` | lint | lint.rules.self_hosted_fork.enabled |
| `lint.rules.self_hosted_fork.severity` | `-` | lint | lint.rules.self_hosted_fork.severity |
| `lint.rules.self_repository.enabled` | `-` | lint | lint.rules.self_repository.enabled |
| `lint.rules.self_repository.severity` | `-` | lint | lint.rules.self_repository.severity |
| `lint.rules.sha_without_version.enabled` | `-` | lint | lint.rules.sha_without_version.enabled |
| `lint.rules.sha_without_version.severity` | `-` | lint | lint.rules.sha_without_version.severity |
| `lint.rules.shellcheck.enabled` | `-` | lint | lint.rules.shellcheck.enabled |
| `lint.rules.shellcheck.severity` | `-` | lint | lint.rules.shellcheck.severity |
| `lint.rules.static_cloud_key.enabled` | `-` | lint | lint.rules.static_cloud_key.enabled |
| `lint.rules.static_cloud_key.severity` | `-` | lint | lint.rules.static_cloud_key.severity |
| `lint.rules.static_publish_credential.enabled` | `-` | lint | lint.rules.static_publish_credential.enabled |
| `lint.rules.static_publish_credential.severity` | `-` | lint | lint.rules.static_publish_credential.severity |
| `lint.rules.sts_policy.enabled` | `-` | lint | lint.rules.sts_policy.enabled |
| `lint.rules.sts_policy.severity` | `-` | lint | lint.rules.sts_policy.severity |
| `lint.rules.tag_pin.enabled` | `-` | lint | lint.rules.tag_pin.enabled |
| `lint.rules.tag_pin.severity` | `-` | lint | lint.rules.tag_pin.severity |
| `lint.rules.tainted_output.enabled` | `-` | lint | lint.rules.tainted_output.enabled |
| `lint.rules.tainted_output.severity` | `-` | lint | lint.rules.tainted_output.severity |
| `lint.rules.typosquat_action.enabled` | `-` | lint | lint.rules.typosquat_action.enabled |
| `lint.rules.typosquat_action.severity` | `-` | lint | lint.rules.typosquat_action.severity |
| `lint.rules.undeclared_reference.enabled` | `-` | lint | lint.rules.undeclared_reference.enabled |
| `lint.rules.undeclared_reference.severity` | `-` | lint | lint.rules.undeclared_reference.severity |
| `lint.rules.unknown_function.enabled` | `-` | lint | lint.rules.unknown_function.enabled |
| `lint.rules.unknown_function.severity` | `-` | lint | lint.rules.unknown_function.severity |
| `lint.rules.unknown_key.enabled` | `-` | lint | lint.rules.unknown_key.enabled |
| `lint.rules.unknown_key.severity` | `-` | lint | lint.rules.unknown_key.severity |
| `lint.rules.unknown_needs.enabled` | `-` | lint | lint.rules.unknown_needs.enabled |
| `lint.rules.unknown_needs.severity` | `-` | lint | lint.rules.unknown_needs.severity |
| `lint.rules.unknown_step_ref.enabled` | `-` | lint | lint.rules.unknown_step_ref.enabled |
| `lint.rules.unknown_step_ref.severity` | `-` | lint | lint.rules.unknown_step_ref.severity |
| `lint.rules.unknown_with.enabled` | `-` | lint | lint.rules.unknown_with.enabled |
| `lint.rules.unknown_with.severity` | `-` | lint | lint.rules.unknown_with.severity |
| `lint.rules.unlocked_install.enabled` | `-` | lint | lint.rules.unlocked_install.enabled |
| `lint.rules.unlocked_install.severity` | `-` | lint | lint.rules.unlocked_install.severity |
| `lint.rules.unmasked_secret.enabled` | `-` | lint | lint.rules.unmasked_secret.enabled |
| `lint.rules.unmasked_secret.severity` | `-` | lint | lint.rules.unmasked_secret.severity |
| `lint.rules.unnamed_definition.enabled` | `-` | lint | lint.rules.unnamed_definition.enabled |
| `lint.rules.unnamed_definition.severity` | `-` | lint | lint.rules.unnamed_definition.severity |
| `lint.rules.unpinned_image.enabled` | `-` | lint | lint.rules.unpinned_image.enabled |
| `lint.rules.unpinned_image.severity` | `-` | lint | lint.rules.unpinned_image.severity |
| `lint.rules.unpinned_uses.enabled` | `-` | lint | lint.rules.unpinned_uses.enabled |
| `lint.rules.unpinned_uses.severity` | `-` | lint | lint.rules.unpinned_uses.severity |
| `lint.rules.unreachable_job.enabled` | `-` | lint | lint.rules.unreachable_job.enabled |
| `lint.rules.unreachable_job.severity` | `-` | lint | lint.rules.unreachable_job.severity |
| `lint.rules.unresolved_action.enabled` | `-` | lint | lint.rules.unresolved_action.enabled |
| `lint.rules.unresolved_action.severity` | `-` | lint | lint.rules.unresolved_action.severity |
| `lint.rules.unsafe_pr_checkout.enabled` | `-` | lint | lint.rules.unsafe_pr_checkout.enabled |
| `lint.rules.unsafe_pr_checkout.severity` | `-` | lint | lint.rules.unsafe_pr_checkout.severity |
| `lint.rules.unsigned_release.enabled` | `-` | lint | lint.rules.unsigned_release.enabled |
| `lint.rules.unsigned_release.severity` | `-` | lint | lint.rules.unsigned_release.severity |
| `lint.rules.versioned_binary.enabled` | `-` | lint | lint.rules.versioned_binary.enabled |
| `lint.rules.versioned_binary.severity` | `-` | lint | lint.rules.versioned_binary.severity |
| `lint.rules.with_injection.enabled` | `-` | lint | lint.rules.with_injection.enabled |
| `lint.rules.with_injection.severity` | `-` | lint | lint.rules.with_injection.severity |
| `lint.rules.workflow_lockfile.enabled` | `-` | lint | lint.rules.workflow_lockfile.enabled |
| `lint.rules.workflow_lockfile.severity` | `-` | lint | lint.rules.workflow_lockfile.severity |
| `lint.rules.workflow_owners.enabled` | `-` | lint | lint.rules.workflow_owners.enabled |
| `lint.rules.workflow_owners.severity` | `-` | lint | lint.rules.workflow_owners.severity |
| `lint.rules.write_unused.enabled` | `-` | lint | lint.rules.write_unused.enabled |
| `lint.rules.write_unused.severity` | `-` | lint | lint.rules.write_unused.severity |
| `lint.rules.zizmor.enabled` | `-` | lint | lint.rules.zizmor.enabled |
| `lint.rules.zizmor.severity` | `-` | lint | lint.rules.zizmor.severity |
| `lint.scripts.enabled` (secure) | `-` | lint | Also read the scripts |
| `lint.simulate.enabled` | `-` | lint | Simulate the if: of outsiders |
| `lint.source` | `-` | lint | Where the workflow files are read |
| `lint.sparse.max_repos_per_tick` | `-` | lint | Sparse clones per cycle |
| `lint.sparse.refresh_seconds` | `-` | lint | Refresh a sparse clone after |
| `lint.strict_config.enabled` (secure) | `-` | lint | Strict check of the linter settings |
| `lint.tag_required` | `-` | lint | Actions that must be named by tag |
| `lint.unpinned_own` | `-` | lint | Own actions that are not pinned |
| `listen.allowed_hosts` (secure) | `[]` | advanced | Names the page may be opened with |
| `listen.allowed_networks` (secure) | `[]` | advanced | Addresses allowed to reach the monitor |
| `listen.host` (secure) | `"127.0.0.1"` | advanced | Address to listen on |
| `listen.local_port` (secure) | `0` | advanced | Local-only port for this computer |
| `listen.max_failed_attempts` (secure) | `10` | advanced | Wrong access tokens allowed |
| `listen.network` (secure) | `false` | advanced | Listen beyond this computer |
| `listen.noindex` (secure) | `true` | advanced | Keep search engines out |
| `listen.proxy_public_host` (secure) | `""` | advanced | Public name of the HTTPS proxy (without a port) |
| `listen.query_access` (secure) | `false` | advanced | Accept the access token in the address (deprecated) |
| `listen.script_policy` (secure) | `false` | advanced | Strict script policy on the main page |
| `listen.secure_cookie` (secure) | `false` | advanced | Mark the access cookie as Secure |
| `listen.tls_cert_file` (secure) | `""` | advanced | Certificate file for HTTPS (PEM) |
| `listen.tls_key_file` (secure) | `""` | advanced | Private key file for HTTPS (PEM) |
| `listen.token_env` (secure) | `"MONITOR_ACCESS_TOKEN"` | advanced | Environment variable with the access token |
| `listen.trusted_proxies` (secure) | `[]` | advanced | Addresses of the proxy when it is not on this computer |
| `listen.trusted_proxy` (secure) | `false` | advanced | Trust the reverse proxy in front |
| `listen.visitor_connections` (secure) | `64` | advanced | Open requests per visitor behind the proxy |
| `live.sse.enabled` (secure) | `false` | webhook | Stream of live events |
| `live.sse.max_clients` | `3` | webhook | Live streams at once |
| `live.sse.max_seconds` | `3600` | webhook | Longest live stream |
| `logs.failed_step.enabled` (secure) | `false` | ai | Show the log of the failed step |
| `logs.failed_step.lines` | `12` | ai | Lines of the failed step |
| `logs.failed_step.max_bytes` | `2000` | ai | Size of the failed step text |
| `logs.failed_step.max_per_minute` | `10` | ai | Lookups of a failed step per minute |
| `max_workers` | `8` | polling | Parallel requests |
| `mcp.prompts` | `true` | ai | MCP server: guided prompts |
| `mcp.write_tools` (secure) | `false` | ai | MCP server: allow actions on GitHub |
| `min_rate_remaining` | `1500` | polling | Pause below this allowance |
| `mirror.enabled` (secure) | `false` | advanced | Keep a local copy of artifacts |
| `mirror.folder` | `""` | advanced | Folder of the copies |
| `mirror.keep_days` | `14` | advanced | Days to keep |
| `mirror.max_mb` | `500` | advanced | Size ceiling |
| `mirror.max_per_cycle` | `3` | advanced | Artifacts per cycle |
| `mode` | `"full"` | general | Mode |
| `modes.auto_low` | `-` | quota | Low mode by itself |
| `modes.auto_low_enter` | `-` | quota | Calls left to enter Low |
| `modes.auto_low_exit` | `-` | quota | Calls left to leave Low |
| `modes.default_minutes` | `60` | quota | Minutes of a temporary mode |
| `modes.fast.cold_refresh_seconds` | `-` | quota | Fast: seconds between readings of the rest |
| `modes.fast.hot_hours` | `-` | quota | Fast: hours a repository stays hot |
| `modes.fast.refresh_seconds` | `-` | quota | Fast: seconds between readings of hot repositories |
| `modes.fast.runs_per_repo` | `-` | quota | Fast: runs read per repository |
| `modes.idle_minutes` | `0` | quota | Minutes without viewers before going cold |
| `modes.low.cold_refresh_seconds` | `-` | quota | Low: seconds between readings of the rest |
| `modes.low.hot_hours` | `-` | quota | Low: hours a repository stays hot |
| `modes.low.refresh_seconds` | `-` | quota | Low: seconds between readings of hot repositories |
| `modes.low.runs_per_repo` | `-` | quota | Low: runs read per repository |
| `modes.start` | `"normal"` | quota | Mode at start |
| `modes.turbo.cold_refresh_seconds` | `-` | quota | Turbo: seconds between readings of the rest |
| `modes.turbo.hot_hours` | `-` | quota | Turbo: hours a repository stays hot |
| `modes.turbo.refresh_seconds` | `-` | quota | Turbo: seconds between readings of hot repositories |
| `modes.turbo.runs_per_repo` | `-` | quota | Turbo: runs read per repository |
| `network.etag` | `true` | quota | Conditional reads (ETag) |
| `network.graphql_batch` | `20` | quota | Repositories per GraphQL batch |
| `network.graphql_checks` | `true` | quota | Read quiet repositories through GraphQL (own allowance) |
| `network.use_proxy` (secure) | `false` | notify | Use the proxy of the environment for notifications |
| `notify.allow_private_targets` (secure) | `-` | notify | Allow private destinations |
| `notify.channels.apprise.enabled` (secure) | `-` | notify | notify.channels.apprise.enabled |
| `notify.channels.apprise.urls_env` | `-` | notify | notify.channels.apprise.urls_env |
| `notify.channels.discord.enabled` | `-` | notify | notify.channels.discord.enabled |
| `notify.channels.discord.url_env` | `-` | notify | notify.channels.discord.url_env |
| `notify.channels.email.enabled` (secure) | `-` | notify | notify.channels.email.enabled |
| `notify.channels.email.host` (secure) | `-` | notify | notify.channels.email.host |
| `notify.channels.email.port` (secure) | `-` | notify | notify.channels.email.port |
| `notify.channels.email.sender` (secure) | `-` | notify | notify.channels.email.sender |
| `notify.channels.http_local.enabled` | `-` | notify | notify.channels.http_local.enabled |
| `notify.channels.http_local.url` | `-` | notify | notify.channels.http_local.url |
| `notify.channels.matrix.enabled` | `-` | notify | notify.channels.matrix.enabled |
| `notify.channels.matrix.homeserver` | `-` | notify | notify.channels.matrix.homeserver |
| `notify.channels.matrix.room` | `-` | notify | notify.channels.matrix.room |
| `notify.channels.matrix.token_env` | `-` | notify | notify.channels.matrix.token_env |
| `notify.channels.mqtt.enabled` | `-` | notify | notify.channels.mqtt.enabled |
| `notify.channels.mqtt.host` | `-` | notify | notify.channels.mqtt.host |
| `notify.channels.mqtt.port` | `-` | notify | notify.channels.mqtt.port |
| `notify.channels.mqtt.topic` | `-` | notify | notify.channels.mqtt.topic |
| `notify.channels.ntfy.enabled` (secure) | `-` | notify | notify.channels.ntfy.enabled |
| `notify.channels.ntfy.server` (secure) | `-` | notify | notify.channels.ntfy.server |
| `notify.channels.slack.enabled` | `-` | notify | notify.channels.slack.enabled |
| `notify.channels.slack.url_env` | `-` | notify | notify.channels.slack.url_env |
| `notify.channels.teams.enabled` (secure) | `-` | notify | notify.channels.teams.enabled |
| `notify.channels.telegram.chat_id` | `-` | notify | notify.channels.telegram.chat_id |
| `notify.channels.telegram.enabled` | `-` | notify | notify.channels.telegram.enabled |
| `notify.channels.telegram.token_env` | `-` | notify | notify.channels.telegram.token_env |
| `notify.dedupe_hours` | `-` | notify | Hours a notification is remembered |
| `notify.dedupe_ledger` | `-` | notify | Do not repeat a notification |
| `notify.digest.max_items` | `-` | notify | Alerts kept for a digest |
| `notify.enabled` (secure) | `-` | notify | Notifications on |
| `notify.events` | `-` | notify | Events that notify |
| `notify.max_event_age_hours` | `-` | notify | Do not notify events older than (hours, 0 = off) |
| `notify.max_per_hour` | `-` | notify | Messages per hour |
| `notify.users.enabled` (secure) | `-` | notify | Notifications for each user |
| `notify.users.max_per_hour` | `-` | notify | Messages per user per hour |
| `open_browser` | `true` | basic | Open the browser at start |
| `ops.backup.compress_level` | `-` | paths | Compression level |
| `ops.backup.dir` | `-` | paths | Folder of the copies |
| `ops.backup.enabled` (secure) | `-` | paths | Make a backup on a schedule |
| `ops.backup.encrypt` (secure) | `-` | paths | Seal the copies with a key |
| `ops.backup.include_config` (secure) | `-` | paths | Include the settings (without secrets) |
| `ops.backup.interval_hours` | `-` | paths | Make a copy every |
| `ops.backup.keep` | `-` | paths | Copies to keep |
| `ops.backup.key_env` (secure) | `-` | paths | Variable that holds the key |
| `ops.doctor.backup_max_age_days` | `-` | paths | Warn when the last copy is older than |
| `ops.doctor.min_free_mb` | `-` | paths | Warn when the free disk is below |
| `ops.doctor.sqlite_check` | `-` | paths | Integrity check of SQLite |
| `ops.doctor.sqlite_timeout_s` | `-` | paths | Time limit of that check |
| `ops.doctor.strict_exit` | `-` | paths | Warnings make the doctor exit 3 |
| `ops.doctor.webhook_min_length` | `-` | paths | Shortest webhook secret accepted |
| `ops.purge.enabled` (secure) | `-` | paths | Allow "purge now" |
| `ops.purge.require_backup_hours` (secure) | `-` | paths | Require a good copy newer than |
| `ops.verify_release.fetch` (secure) | `false` | basic | Let the release check download the release |
| `organizations.discover` | `false` | advanced | List the organisations of the login |
| `otlp.cicd_conventions` | `false` | advanced | Names and attributes of the CI/CD conventions |
| `otlp.enabled` (secure) | `false` | advanced | Export OpenTelemetry (OTLP) |
| `otlp.endpoint` (secure) | `""` | advanced | OTLP collector address |
| `otlp.interval_seconds` | `60` | advanced | Seconds between exports |
| `otlp.job_spans` | `false` | advanced | One span per job |
| `outputs.dashboard.enabled` (secure) | `-` | outputs | Document for the status dashboard |
| `outputs.json.enabled` (secure) | `-` | outputs | Grafana JSON source |
| `outputs.prometheus.enabled` (secure) | `-` | outputs | Prometheus: /metrics |
| `outputs.prometheus.histogram_max_series` | `-` | outputs | Prometheus: most series per histogram |
| `outputs.prometheus.histograms` | `-` | outputs | Prometheus: histograms of jobs |
| `outputs.prometheus.per_repo` | `-` | outputs | Prometheus: series per repository |
| `outputs.prometheus.per_runner` | `-` | outputs | Prometheus: figures of each self-hosted runner |
| `pagination.collab_pages` | `3` | polling | Pages of issues and pull requests per repository |
| `pagination.cursor_pages` | `3` | polling | Pages followed by cursor (alerts) |
| `pagination.job_pages` | `2` | polling | Pages of jobs per run |
| `pagination.workflow_pages` | `3` | polling | Pages of workflows per repository |
| `pairing.allow_actions` (secure) | `false` | general | Paired phones may act |
| `pairing.code_minutes` | `5` | general | Minutes a pairing code lasts |
| `pairing.device_days` | `90` | general | Days a paired device keeps its access |
| `pairing.enabled` (secure) | `false` | general | Pair phones with a QR code |
| `pairing.max_devices` | `10` | general | Most paired devices |
| `plugins.alert_title_max` | `120` | plugins | Longest title of a plugin alert |
| `plugins.breaker.failures` | `3` | plugins | Failures before a plugin is paused |
| `plugins.enabled` (secure) | `false` | plugins | Run plugins |
| `plugins.entry_points` (secure) | `false` | plugins | Find plugin packages installed with pip |
| `plugins.official.discussions.days` | `7` | plugins | Days without an answer |
| `plugins.official.discussions.enabled` | `false` | plugins | Official plugin: unanswered discussions |
| `plugins.official.packages.enabled` | `false` | plugins | Official plugin: package retention |
| `plugins.official.packages.max_versions` | `50` | plugins | Versions kept at most |
| `plugins.official.packages.types` | `["container"]` | plugins | Package types |
| `plugins.official_timeout_s` | `300` | plugins | Time limit of an official plugin (seconds) |
| `plugins.reverify_on_start` (secure) | `true` | plugins | Check installed plugins at start |
| `plugins.third_party.enabled` (secure) | `false` | plugins | Run plugins of other people |
| `plugins.worker.max_output_kb` (secure) | `256` | plugins | Largest answer of a plugin (KB) |
| `plugins.worker.memory_mb` (secure) | `256` | plugins | Memory ceiling of a plugin (MB) |
| `plugins.worker.platforms_ok` (secure) | `["linux", "windows", "darwin"]` | plugins | Systems where plugins of others may run |
| `plugins.worker.timeout_s` (secure) | `20` | plugins | Time limit of a plugin (seconds) |
| `ports.complete` | `8765` | general | Port of the complete edition |
| `ports.lite` | `8766` | general | Port of the lite edition |
| `posture.alerts` | `true` | posture | Alerts for the findings |
| `posture.audit_log` | `false` | posture | Read the organization audit log |
| `posture.deploy_max_days` | `365` | posture | Age limit of deploy keys |
| `posture.enabled` (secure) | `false` | posture | Check the posture |
| `posture.ignore_owner_admin` | `true` | posture | Own administrator is not a way around |
| `posture.org_checks` | `true` | posture | Check the organization |
| `posture.profile` | `"basic"` | posture | Profile |
| `posture.refresh_hours` | `24` | posture | Hours between reads |
| `posture.release_branches` | `["release/*", "release-*", "hotfix/*"]` | posture | Release branches |
| `posture.release_stale_days` | `0` | posture | Days after which an unprotected release branch is old |
| `posture.release_window` | `""` | posture | Hours for releases |
| `posture.releases` | `true` | posture | Watch published releases |
| `posture.repos_per_cycle` | `3` | posture | Repositories per cycle |
| `posture.review_sample` | `0` | posture | Merged changes looked at |
| `posture.runner_runs` | `0` | posture | Runs looked at for hardening |
| `posture.skip` | `[]` | posture | Checks not asked for |
| `posture.stored_max_days` | `365` | posture | Age limit of stored secrets |
| `posture.types` | `[]` | posture | Kinds of project |
| `posture.upstream` | `false` | posture | Look at the original of forks |
| `productivity.enabled` | `-` | analytics | Time saved (estimate) |
| `productivity.saving_percent` | `-` | analytics | Assumed saving when nothing was timed |
| `productivity.team_hours_per_week` | `-` | analytics | Hours worked in a week (team) |
| `productivity.triage_minutes_after` | `-` | analytics | Minutes to find the cause with the monitor |
| `productivity.triage_minutes_before` | `-` | analytics | Minutes to find the cause without the monitor |
| `productivity.watch_minutes_after` | `-` | analytics | Minutes each time with the monitor (watching) |
| `productivity.watch_minutes_before` | `-` | analytics | Minutes each time without the monitor (watching) |
| `productivity.watch_times_per_week` | `-` | analytics | Times a week you looked at CI by hand |
| `productivity.window_days` | `-` | analytics | Days of failures counted |
| `profiles_file` | `-` | paths | Batch profiles file |
| `pwa.enabled` | `false` | general | Installable app (PWA) |
| `pwa.refresh_on_return` | `true` | general | Refresh when the app returns |
| `quota.alert_percent` | `90` | basic | Alert at this share of the included minutes |
| `quota.billing_api` (secure) | `false` | basic | Read the real usage from the billing report of GitHub |
| `quota.chip` | `true` | basic | Header chip shows the tightest bucket |
| `quota.default_runner` | `"linux"` | basic | System assumed for the minute estimate |
| `quota.failover` | `false` | quota | When an allowance runs out, read with another source |
| `quota.failover_max_age_minutes` | `60` | quota | Oldest copy that may be shown |
| `quota.warn_percent` | `75` | basic | Warn at this share of the included minutes |
| `readpool.prefer.discovery` | `-` | quota | readpool.prefer.discovery |
| `readpool.prefer.history` | `-` | quota | readpool.prefer.history |
| `readpool.prefer.issues` | `-` | quota | readpool.prefer.issues |
| `readpool.prefer.other` | `-` | quota | readpool.prefer.other |
| `readpool.prefer.runs` | `-` | quota | readpool.prefer.runs |
| `readpool.prefer.security` | `-` | quota | readpool.prefer.security |
| `readpool.reserve.app` | `-` | quota | readpool.reserve.app |
| `readpool.reserve.extra` | `-` | quota | readpool.reserve.extra |
| `readpool.reserve.user` | `-` | quota | readpool.reserve.user |
| `refresh.share_by_workflow` | `false` | polling | Share one read of a workflow between callers |
| `refresh.share_seconds` | `20` | polling | Seconds a shared read stays valid |
| `refresh_seconds` | `120` | polling | Refresh of hot repositories |
| `report_export.json` | `false` | outputs | JSON marked |
| `report_export.limits` | `true` | outputs | Limits of the analysis in the reports |
| `report_export.name` | `"monitor-{tab}-{date}"` | outputs | Suggested file name |
| `report_export.paper` | `"a4"` | outputs | Paper of the PDF |
| `report_export.pdf` | `true` | outputs | PDF marked |
| `report_export.pdf_path` | `"auto"` | outputs | Way of making the PDF |
| `report_export.txt` | `true` | outputs | TXT marked |
| `report_history_days` | `30` | general | Days of report history kept |
| `report_schedule.cron` | `-` | sentinel | Schedule (cron) |
| `report_schedule.enabled` | `-` | sentinel | Reports on |
| `report_schedule.formats` | `-` | sentinel | Formats |
| `report_schedule.keep` | `-` | sentinel | Reports kept |
| `report_schedule.top` | `-` | sentinel | Rows in each list |
| `reports.max_calls_per_cycle` | `4` | sentinel | Most calls of the optional reports in a cycle |
| `reports.queue.enabled` (secure) | `false` | sentinel | Report on the wait for a runner |
| `reports.release_view.enabled` | `false` | sentinel | Show which releases are ready or blocked |
| `reports.supply_chain.enabled` (secure) | `false` | sentinel | Report on the supply chain of releases |
| `reports.workflow_hygiene.enabled` (secure) | `false` | sentinel | Report on workflow files |
| `repos` | `"all"` | general | Repositories |
| `retention.ai_log_days` (secure) | `0` | compliance | Days of the record of prompts |
| `retention.analytics_days` | `-` | paths | Keep analytics history for |
| `retention.audit_days` (secure) | `0` | compliance | Days of the log of actions |
| `retention.backups_days` (secure) | `0` | compliance | Days of the copies |
| `retention.enabled` (secure) | `-` | paths | Purge old events and analytics |
| `retention.events_days` | `-` | paths | Keep events for |
| `retention.events_max_kb` | `-` | paths | Largest size of the feed file |
| `retention.interval_hours` | `-` | paths | Purge every |
| `retention.legal_hold` (secure) | `false` | compliance | Legal hold |
| `retention.mode` (secure) | `-` | paths | What to do with old events |
| `retention.reports_days` (secure) | `0` | compliance | Days of the report files |
| `retention.warn_events_mb` | `-` | paths | Warn when the events are bigger than |
| `runners.enabled` | `false` | advanced | Watch self-hosted runners |
| `runners.group_by` | `"none"` | advanced | Group the runners by |
| `runners.model.alert_level` | `"warning"` | advanced | Level of those alerts |
| `runners.model.alerts` | `true` | advanced | Alerts of the runner model |
| `runners.model.enabled` | `false` | advanced | Model the runners |
| `runners.model.jobs_per_cycle` | `10` | advanced | Runs whose jobs are read per cycle |
| `runners.model.large_labels` | `[]` | advanced | Labels of your larger runners |
| `runners.model.observed_reads_per_cycle` | `0` | advanced | Workflow files read to see what the self-hosted runners really run |
| `runners.model.queue_warn_minutes` | `20` | advanced | Minutes a job may wait for a self-hosted runner |
| `runners.model.runaway_ignore_events` | `["pull_request", "pull_request_target"]` | advanced | Events that do not count as runaway |
| `runners.model.runaway_runs_per_hour` | `20` | advanced | Runs per hour of a workflow that fires itself |
| `runners.model.self_labels` | `[]` | advanced | Extra labels of self-hosted runners |
| `runners.model.thirdparty_labels` | `["blacksmith", "buildjet", "namespace-profile", "depot", "warpbuild", "ubicloud", "runs-on", "actuated", "cirrus-runners", "codspeed"]` | advanced | Labels of paid third-party runners |
| `runners.model.thirdparty_usd_per_minute` | `0.0` | advanced | Price of a third-party minute |
| `runners.scope` | `"owner"` | advanced | Where to look |
| `runs_per_repo` | `20` | polling | Runs read per hot repository |
| `sampling.active_probe` | `false` | polling | Look at the runs still going |
| `sampling.api_budget_per_hour` | `0` | polling | Request budget per hour |
| `sampling.default_branch_probe` | `false` | polling | Second look at the default branch |
| `sampling.min_coverage_minutes` | `30` | polling | Low coverage below |
| `savings.feeds.enabled` (secure) | `false` | quota | Ask a free source first |
| `savings.feeds.max_age_minutes` | `240` | quota | Full read at least every (free sources) |
| `savings.feeds.method` | `"atom"` | quota | Which free source |
| `savings.webhook_first` | `false` | quota | Webhook first |
| `savings.webhook_full_minutes` | `360` | quota | Full read at least every |
| `savings.webhook_live_per_repo` | `false` | quota | Webhook alive for each repository |
| `savings.webhook_window_minutes` | `60` | quota | The webhook counts as alive for |
| `score.alert.drop_points` | `-` | sentinel | Drop that raises the alert |
| `score.alert.enabled` | `-` | sentinel | Alert on a drop |
| `score.alert.notify_external` (secure) | `-` | sentinel | Notify outside the panel |
| `score.calibrating_hours` | `-` | sentinel | Calibration time |
| `score.enabled` | `-` | sentinel | Score on |
| `score.grades.A` | `-` | sentinel | Least score for A |
| `score.grades.B` | `-` | sentinel | Least score for B |
| `score.grades.C` | `-` | sentinel | Least score for C |
| `score.grades.D` | `-` | sentinel | Least score for D |
| `score.limits.collaboration.bad` | `-` | sentinel | Collaboration: value for 0 |
| `score.limits.collaboration.good` | `-` | sentinel | Collaboration: value for 100 |
| `score.limits.recovery.bad` | `-` | sentinel | Recovery: value for 0 |
| `score.limits.recovery.good` | `-` | sentinel | Recovery: value for 100 |
| `score.limits.reliability.bad` | `-` | sentinel | Reliability: value for 0 |
| `score.limits.reliability.good` | `-` | sentinel | Reliability: value for 100 |
| `score.limits.security.bad` | `-` | sentinel | Security: value for 0 |
| `score.limits.security.good` | `-` | sentinel | Security: value for 100 |
| `score.limits.speed.bad` | `-` | sentinel | Speed: value for 0 |
| `score.limits.speed.good` | `-` | sentinel | Speed: value for 100 |
| `score.min_coverage` | `-` | sentinel | Least coverage for a score |
| `score.min_runs` | `-` | sentinel | Least finished runs |
| `score.source` | `-` | sentinel | Runs the score reads |
| `score.trend_flat` | `-` | sentinel | Flat trend below |
| `score.weights.collaboration` | `-` | sentinel | Weight: collaboration |
| `score.weights.recovery` | `-` | sentinel | Weight: recovery |
| `score.weights.reliability` | `-` | sentinel | Weight: reliability |
| `score.weights.security` | `-` | sentinel | Weight: security |
| `score.weights.speed` | `-` | sentinel | Weight: speed |
| `score.window_days` | `-` | sentinel | Score window |
| `screens.alert_hold_seconds` | `30` | general | Seconds on the screen of a new red |
| `screens.blink` | `true` | general | Blink failures |
| `screens.blink_calm_minutes` | `30` | general | Minutes until a failure stops blinking |
| `screens.burn_in_protection` | `true` | general | Protect against screen burn-in |
| `screens.default_density` | `"normal"` | general | Density of the wall screens |
| `screens.default_theme` | `"inherit"` | general | Theme of the wall screens |
| `screens.enabled` | `false` | general | Wall screens |
| `screens.glance_seconds` | `3` | general | Seconds of the glance |
| `screens.group_map` | `true` | general | Group map on the overview screen |
| `screens.hide_healthy` | `false` | general | Hide what is healthy |
| `screens.idle_dim_minutes` | `0` | general | Minutes until a quiet screen rests |
| `screens.life` | `true` | general | Life on the wall screens |
| `screens.logo_corner` | `"top-right"` | general | Corner of the logo |
| `screens.logo_fleet` | `false` | general | Logo on the screen: Fleet |
| `screens.logo_max_height` | `64` | general | Largest height of the logo |
| `screens.logo_max_width` | `160` | general | Largest width of the logo |
| `screens.logo_now` | `false` | general | Logo on the screen: Right now |
| `screens.logo_overview` | `true` | general | Logo on the screen: Overview |
| `screens.logo_sentinels` | `false` | general | Logo on the screen: Sentinels |
| `screens.menu` | `true` | general | Screens menu in the top bar |
| `screens.menu_max_windows` | `4` | general | Most windows of a multi-monitor set |
| `screens.menu_rotate_seconds` | `20` | general | Seconds per screen in the turning presets |
| `screens.menu_target` | `"new"` | general | Where the Screens menu opens a screen |
| `screens.menu_tv_scale` | `1.5` | general | Size of the TV preset |
| `screens.min_font_px` | `12` | general | Smallest letter of the screens |
| `screens.mode` | `"three"` | general | Wall screens mode |
| `screens.night_dim` | `false` | general | Dim at night |
| `screens.night_dim_from_hour` | `22` | general | Dim from (hour) |
| `screens.night_dim_to_hour` | `7` | general | Dim until (hour) |
| `screens.refresh_seconds` | `10` | general | Seconds between updates of a wall screen |
| `screens.rotate_every_seconds` | `20` | general | Seconds per screen when they rotate |
| `screens.rotate_seconds` | `0` | general | Seconds between wall screens |
| `screens.safe_margin_percent` | `0` | general | Safe margin of the screens |
| `screens.show_repo_names` (secure) | `"public"` | general | Repository names on wall screens |
| `screens.sound` | `false` | general | Sound on wall screens |
| `screens.sound_voices` | `""` | general | Sounds of the wall screens |
| `screens.sound_volume` | `0` | general | Volume of the wall screens |
| `screens.theme_fleet` | `"inherit"` | general | Theme of the screen: Fleet |
| `screens.theme_now` | `"inherit"` | general | Theme of the screen: Right now |
| `screens.theme_overview` | `"inherit"` | general | Theme of the screen: Overview |
| `screens.theme_sentinels` | `"inherit"` | general | Theme of the screen: Sentinels |
| `screens.transition` | `"fade"` | general | Change between screens |
| `screens.version_check_seconds` | `300` | general | Look for a new version every |
| `secrets.backend` (secure) | `"local"` | plugins | Read the token from |
| `secrets.bitwarden.item` (secure) | `""` | plugins | Bitwarden: id of the secret |
| `secrets.cloud.ref` (secure) | `""` | plugins | Cloud: name of the secret |
| `secrets.reload_on_rotate` (secure) | `true` | plugins | Read the token again now and then |
| `secrets.reload_seconds` (secure) | `900` | plugins | Seconds between two reads of the token |
| `secrets.sops.field` (secure) | `"token"` | plugins | SOPS: name of the value |
| `secrets.sops.file` (secure) | `""` | plugins | SOPS: encrypted file |
| `secrets.vault.addr` (secure) | `""` | plugins | Vault: address |
| `secrets.vault.field` (secure) | `"token"` | plugins | Vault: name of the value |
| `secrets.vault.path` (secure) | `""` | plugins | Vault: path of the secret |
| `secrets.vault.token_env` (secure) | `"VAULT_TOKEN"` | plugins | Vault: environment variable of its token |
| `security.egress_allow` (secure) | `[]` | compliance | Allowed hosts |
| `security.egress_policy` (secure) | `"default"` | compliance | Network policy (outgoing) |
| `security.read_only_strict` (secure) | `false` | compliance | Strict read-only mode |
| `selfwatch.enabled` | `true` | paths | The monitor watches itself |
| `selfwatch.interval_seconds` | `60` | paths | Seconds between two readings |
| `selfwatch.repeated_failure_after` | `100` | paths | Warn after the same failure |
| `selfwatch.rss_warn_mb` | `1024` | paths | Warn when its memory is above |
| `selfwatch.swallowed_warns` | `false` | paths | Failures swallowed on purpose make the monitor degraded |
| `selfwatch.threads_warn` | `400` | paths | Warn when it runs more threads than |
| `sentinel.a2_full_sample_unknown` | `-` | sentinel | Unknown when sample is full |
| `sentinel.a2_resolve_batch_min` | `-` | sentinel | A2 lookups in one request from |
| `sentinel.a2_resolve_batch_pages` | `-` | sentinel | A2 pages per repository |
| `sentinel.a2_resolve_max_calls_per_tick` | `-` | sentinel | A2 lookups per cycle |
| `sentinel.a2_resolve_ttl_seconds` | `-` | sentinel | A2 answers kept |
| `sentinel.alerts_cold_seconds` | `-` | sentinel | Alerts of cold repositories |
| `sentinel.alerts_hot_seconds` | `-` | sentinel | Alerts of hot repositories |
| `sentinel.audit_files.reconciliation` | `-` | sentinel | Reconciliation files |
| `sentinel.audit_files.rounds` | `-` | sentinel | Rounds files |
| `sentinel.audit_files.rounds_extra` | `-` | sentinel | Extra rounds files |
| `sentinel.bots_apart` | `-` | sentinel | Count bots apart from people |
| `sentinel.budget_per_hour` | `-` | sentinel | API calls per hour |
| `sentinel.candidate_days` | `-` | sentinel | Days of a release candidate |
| `sentinel.candidate_min_entries` | `-` | sentinel | Entries to be a candidate |
| `sentinel.ci_red_audit_copy` | `-` | paths | Copy ci_red.json to the audit folder |
| `sentinel.ci_red_file` | `-` | paths | File for ci_red.json |
| `sentinel.deadline_s` | `-` | sentinel | Time ceiling per reading pass |
| `sentinel.dependency_bots` | `-` | sentinel | Accounts that update dependencies |
| `sentinel.enabled` | `true` | sentinel | Sentinel on |
| `sentinel.hot_hours` | `-` | sentinel | Hot period |
| `sentinel.hygiene.community_fallback` | `-` | sentinel | Count the community profile and the .github repository |
| `sentinel.hygiene.exclude` | `-` | sentinel | Repositories or checks left out |
| `sentinel.hygiene.ruleset_mode` | `-` | sentinel | Branch protection check |
| `sentinel.hygiene.ruleset_names` | `-` | sentinel | Ruleset names |
| `sentinel.hygiene.skip` | `-` | sentinel | Hygiene checks to leave out |
| `sentinel.hygiene_flawed_seconds` | `-` | sentinel | Read again a repository with a finding after |
| `sentinel.hygiene_seconds` | `-` | sentinel | Hygiene checks |
| `sentinel.max_calls_per_tick` | `-` | sentinel | API calls per cycle |
| `sentinel.min_rate_remaining` | `-` | sentinel | Sentinel pauses below |
| `sentinel.minutes_budget` | `-` | sentinel | Ceiling per ecosystem |
| `sentinel.minutes_budget_period` | `-` | sentinel | Period |
| `sentinel.pending_sign_hours` | `-` | sentinel | Pending signature after |
| `sentinel.readiness.enabled` | `-` | readiness | Readiness on |
| `sentinel.readiness.health.weights.alert` | `-` | readiness | sentinel.readiness.health.weights.alert |
| `sentinel.readiness.health.weights.high_alert` | `-` | readiness | sentinel.readiness.health.weights.high_alert |
| `sentinel.readiness.health.weights.hygiene` | `-` | readiness | sentinel.readiness.health.weights.hygiene |
| `sentinel.readiness.health.weights.red` | `-` | readiness | sentinel.readiness.health.weights.red |
| `sentinel.readiness.health.weights.secret` | `-` | readiness | sentinel.readiness.health.weights.secret |
| `sentinel.readiness.health.weights.stale_pr` | `-` | readiness | sentinel.readiness.health.weights.stale_pr |
| `sentinel.readiness.health.weights.stuck` | `-` | readiness | sentinel.readiness.health.weights.stuck |
| `sentinel.readiness.health.weights.unsigned` | `-` | readiness | sentinel.readiness.health.weights.unsigned |
| `sentinel.readiness.min_coverage` | `-` | readiness | Least coverage for a score |
| `sentinel.readiness.pins.max_depth` | `-` | readiness | Search depth |
| `sentinel.readiness.pins.refresh_seconds` | `-` | readiness | Pins reading |
| `sentinel.readiness.pins.sources` | `-` | readiness | Pin sources |
| `sentinel.readiness.warn_below` | `-` | readiness | Warn below this score |
| `sentinel.recheck_min_seconds` | `-` | sentinel | Least time between two readings of the same repository |
| `sentinel.recheck_on_change` | `-` | sentinel | Read again at once after a push |
| `sentinel.refresh_seconds` | `-` | sentinel | Sentinel cycle |
| `sentinel.require_verified_signature` (secure) | `-` | sentinel | Verified signature |
| `sentinel.required_files` | `-` | sentinel | Required files |
| `sentinel.schedule_countdown_after_days` | `-` | sentinel | Countdown of scheduled workflows after (days without a push) |
| `sentinel.skip_candidate_prefixes` | `-` | sentinel | Prefixes without release |
| `sentinel.stale_pr_days` | `-` | sentinel | A PR is stale after |
| `sentinel.surface.budget_share` | `-` | surface | Share of the budget for A10 |
| `sentinel.surface.checks.artifacts.enabled` | `-` | surface | sentinel.surface.checks.artifacts.enabled |
| `sentinel.surface.checks.artifacts.max_mb` | `-` | surface | sentinel.surface.checks.artifacts.max_mb |
| `sentinel.surface.checks.artifacts.retention_days` | `-` | surface | sentinel.surface.checks.artifacts.retention_days |
| `sentinel.surface.checks.attestation.enabled` | `-` | surface | sentinel.surface.checks.attestation.enabled |
| `sentinel.surface.checks.attestation.max_per_tick` | `-` | surface | sentinel.surface.checks.attestation.max_per_tick |
| `sentinel.surface.checks.broad_permissions.enabled` | `-` | surface | sentinel.surface.checks.broad_permissions.enabled |
| `sentinel.surface.checks.commit_state.enabled` | `-` | surface | sentinel.surface.checks.commit_state.enabled |
| `sentinel.surface.checks.commit_state.include_other_apps` | `-` | surface | Count the checks of other apps |
| `sentinel.surface.checks.commit_state.include_pr_heads` | `-` | surface | Read the open pull requests |
| `sentinel.surface.checks.commit_state.include_statuses` | `-` | surface | Count the commit statuses |
| `sentinel.surface.checks.commit_state.pr_heads_max` | `-` | surface | Pull requests to look at |
| `sentinel.surface.checks.coverage.enabled` | `-` | surface | sentinel.surface.checks.coverage.enabled |
| `sentinel.surface.checks.dead_schedule.days` | `-` | surface | sentinel.surface.checks.dead_schedule.days |
| `sentinel.surface.checks.dead_schedule.enabled` | `-` | surface | sentinel.surface.checks.dead_schedule.enabled |
| `sentinel.surface.checks.dependabot_priority.enabled` | `-` | surface | sentinel.surface.checks.dependabot_priority.enabled |
| `sentinel.surface.checks.drafts.days` | `-` | surface | sentinel.surface.checks.drafts.days |
| `sentinel.surface.checks.drafts.enabled` | `-` | surface | sentinel.surface.checks.drafts.enabled |
| `sentinel.surface.checks.issue_close.enabled` | `-` | surface | sentinel.surface.checks.issue_close.enabled |
| `sentinel.surface.checks.matrix_os.enabled` | `-` | surface | sentinel.surface.checks.matrix_os.enabled |
| `sentinel.surface.checks.matrix_os.max_per_tick` | `-` | surface | sentinel.surface.checks.matrix_os.max_per_tick |
| `sentinel.surface.checks.maturity.enabled` | `-` | surface | sentinel.surface.checks.maturity.enabled |
| `sentinel.surface.checks.merge_queue.enabled` | `-` | surface | sentinel.surface.checks.merge_queue.enabled |
| `sentinel.surface.checks.milestones.enabled` | `-` | surface | sentinel.surface.checks.milestones.enabled |
| `sentinel.surface.checks.packages.enabled` | `-` | surface | sentinel.surface.checks.packages.enabled |
| `sentinel.surface.checks.parity.enabled` | `-` | surface | sentinel.surface.checks.parity.enabled |
| `sentinel.surface.checks.pr_human.days` | `-` | surface | sentinel.surface.checks.pr_human.days |
| `sentinel.surface.checks.pr_human.enabled` | `-` | surface | sentinel.surface.checks.pr_human.enabled |
| `sentinel.surface.checks.pr_target.enabled` | `-` | surface | sentinel.surface.checks.pr_target.enabled |
| `sentinel.surface.checks.pr_workflow_touch.enabled` | `-` | surface | sentinel.surface.checks.pr_workflow_touch.enabled |
| `sentinel.surface.checks.release_assets.allow_empty` | `-` | surface | Allow releases without files |
| `sentinel.surface.checks.release_assets.enabled` | `-` | surface | sentinel.surface.checks.release_assets.enabled |
| `sentinel.surface.checks.release_assets.recent_days` | `-` | surface | sentinel.surface.checks.release_assets.recent_days |
| `sentinel.surface.checks.release_assets.require_sha256` | `-` | surface | Require a checksum file |
| `sentinel.surface.checks.release_assets.require_signature` | `-` | surface | Require a signature file |
| `sentinel.surface.checks.required_checks.enabled` | `-` | surface | sentinel.surface.checks.required_checks.enabled |
| `sentinel.surface.checks.secret_resolved.enabled` | `-` | surface | sentinel.surface.checks.secret_resolved.enabled |
| `sentinel.surface.checks.security_aged.days` | `-` | surface | sentinel.surface.checks.security_aged.days |
| `sentinel.surface.checks.security_aged.enabled` | `-` | surface | sentinel.surface.checks.security_aged.enabled |
| `sentinel.surface.checks.stuck_concurrency.enabled` | `-` | surface | sentinel.surface.checks.stuck_concurrency.enabled |
| `sentinel.surface.checks.stuck_concurrency.minutes` | `-` | surface | sentinel.surface.checks.stuck_concurrency.minutes |
| `sentinel.surface.checks.tag_vs_version.enabled` | `-` | surface | sentinel.surface.checks.tag_vs_version.enabled |
| `sentinel.surface.checks.tag_vs_version.prefixes` | `-` | surface | Prefixes of the tags |
| `sentinel.surface.checks.tag_vs_version.prerelease_ok` | `-` | surface | Betas of the same version are the same version |
| `sentinel.surface.checks.unpinned_uses.enabled` | `-` | surface | sentinel.surface.checks.unpinned_uses.enabled |
| `sentinel.surface.checks.workflows_disabled.enabled` | `-` | surface | sentinel.surface.checks.workflows_disabled.enabled |
| `sentinel.surface.enabled` | `-` | surface | Surface checks on |
| `sentinel.surface.local_seconds` | `-` | surface | Surface read of the clones |
| `sentinel.surface.max_repos_per_tick` | `-` | surface | Repositories per surface cycle |
| `sentinel.surface.min_rate_factor` | `-` | surface | Allowance factor to start A10 |
| `sentinel.surface.refresh_seconds` | `-` | surface | Surface read of GitHub |
| `sentinel.trend_green_pct` | `-` | sentinel | Line of green workflows |
| `sentinel.trend_health` | `-` | sentinel | Line of the health |
| `sentinel.trend_quota_pct` | `-` | sentinel | Line of the API quota used |
| `sentinel.trend_workflow_marks` | `-` | sentinel | Mark the days a workflow file changed |
| `sentinel.trend_workflow_marks_days` | `-` | sentinel | Days back to look for workflow changes |
| `sentinel.trend_workflow_marks_hours` | `-` | sentinel | Hours before a repository is asked again for workflow changes |
| `sentinel.trend_workflow_marks_per_tick` | `-` | sentinel | Repositories asked per round for workflow changes |
| `sentinel.workers` | `-` | sentinel | Sentinel parallel requests |
| `sentinels.collab.deadline_s` | `-` | sentinel | Time ceiling per round |
| `sentinels.collab.enabled` | `-` | sentinel | Collab sentinel on |
| `sentinels.collab.max_repos_per_tick` | `-` | sentinel | Repositories per round |
| `sentinels.collab.min_rate_remaining` | `-` | sentinel | Collab allowance floor |
| `sentinels.collab.refresh_seconds` | `-` | sentinel | Collab cycle |
| `sentinels.collab.repos` | `-` | sentinel | Collab repositories |
| `sentinels.collab.rules.external_days` | `-` | sentinel | Days before a person from outside is chased |
| `sentinels.collab.rules.ignore_labels` | `-` | sentinel | Ignored labels |
| `sentinels.collab.rules.issue_critical_labels` | `-` | sentinel | Critical labels |
| `sentinels.collab.rules.issue_stale_days` | `-` | sentinel | Days without activity (issue) |
| `sentinels.collab.rules.pr_conflict_days` | `-` | sentinel | Days with conflicts |
| `sentinels.collab.rules.pr_draft_max_days` | `-` | sentinel | Days of a draft |
| `sentinels.collab.rules.pr_review_pending_days` | `-` | sentinel | Days waiting for review |
| `sentinels.collab.rules.team_members` | `-` | sentinel | People who are part of the team |
| `sentinels.collab.rules.watch_external_comments` | `-` | sentinel | Watch outsiders |
| `sentinels.collab.search_api` | `-` | sentinel | Read issues and pull requests with the Search API |
| `sentinels.delivery.changelog_paths` | `-` | sentinel | CHANGELOG files |
| `sentinels.delivery.deadline_s` | `-` | sentinel | Time ceiling per round |
| `sentinels.delivery.enabled` | `-` | sentinel | Delivery sentinel on |
| `sentinels.delivery.expected_assets` | `-` | sentinel | Expected release files |
| `sentinels.delivery.max_calls_per_tick` | `-` | sentinel | Calls per round |
| `sentinels.delivery.max_repos_per_tick` | `-` | sentinel | Repositories per round |
| `sentinels.delivery.min_rate_remaining` | `-` | sentinel | Allowance kept free |
| `sentinels.delivery.refresh_seconds` | `-` | sentinel | Delivery cycle |
| `sentinels.delivery.repos` | `-` | sentinel | Repositories watched for delivery |
| `sentinels.delivery.signals.assets_missing.enabled` | `-` | sentinel | Release without its files |
| `sentinels.delivery.signals.assets_missing.level` | `-` | sentinel | Release without its files: level |
| `sentinels.delivery.signals.ecosystem_drift.enabled` | `-` | sentinel | Behind a shared contract |
| `sentinels.delivery.signals.ecosystem_drift.level` | `-` | sentinel | Behind a shared contract: level |
| `sentinels.delivery.signals.release_without_notes.enabled` | `-` | sentinel | Release without notes |
| `sentinels.delivery.signals.release_without_notes.level` | `-` | sentinel | Release without notes: level |
| `sentinels.delivery.signals.tag_without_release.enabled` | `-` | sentinel | Tag without a release |
| `sentinels.delivery.signals.tag_without_release.level` | `-` | sentinel | Tag without a release: level |
| `sentinels.delivery.signals.unreleased_pending.enabled` | `-` | sentinel | Unreleased entries waiting |
| `sentinels.delivery.signals.unreleased_pending.level` | `-` | sentinel | Unreleased entries waiting: level |
| `sentinels.delivery.signals.version_mismatch.enabled` | `-` | sentinel | Versions that disagree |
| `sentinels.delivery.signals.version_mismatch.level` | `-` | sentinel | Versions that disagree: level |
| `sentinels.delivery.unreleased_days` | `-` | sentinel | Days before unreleased entries count |
| `sentinels.delivery.unreleased_min_entries` | `-` | sentinel | Least entries under Unreleased |
| `sentinels.delivery.version_files` | `-` | sentinel | Version files |
| `sentinels.security.deadline_s` | `-` | sentinel | Time ceiling per round |
| `sentinels.security.enabled` | `-` | sentinel | Security sentinel on |
| `sentinels.security.max_repos_per_tick` | `-` | sentinel | Repositories per round |
| `sentinels.security.min_rate_remaining` | `-` | sentinel | Allowance kept free |
| `sentinels.security.open_alert_calls_per_hour` | `-` | sentinel | Reads of open alerts per hour |
| `sentinels.security.open_alert_recheck_seconds` | `-` | sentinel | Read open alerts again after |
| `sentinels.security.penalty.branch` | `-` | sentinel | Penalty: unprotected branch |
| `sentinels.security.penalty.codeowners` | `-` | sentinel | Penalty: missing CODEOWNERS |
| `sentinels.security.penalty.critical` | `-` | sentinel | Penalty: critical alert |
| `sentinels.security.penalty.high` | `-` | sentinel | Penalty: high alert |
| `sentinels.security.penalty.low` | `-` | sentinel | Penalty: low alert |
| `sentinels.security.penalty.medium` | `-` | sentinel | Penalty: medium alert |
| `sentinels.security.penalty.runs_deleted` | `-` | sentinel | Penalty: deleted runs |
| `sentinels.security.penalty.workflow` | `-` | sentinel | Penalty: workflows with write permission |
| `sentinels.security.plan_na` | `-` | sentinel | Count what the plan lacks as N/A |
| `sentinels.security.refresh_seconds` | `-` | sentinel | Security cycle |
| `sentinels.security.repos` | `-` | sentinel | Repositories watched for security |
| `sentinels.security.signals.branch.enabled` | `-` | sentinel | Branch protection |
| `sentinels.security.signals.branch.require` | `-` | sentinel | Rules the branch must have |
| `sentinels.security.signals.code_scanning.by_tool` | `-` | sentinel | Code scanning by tool |
| `sentinels.security.signals.code_scanning.enabled` | `-` | sentinel | Code scanning alerts |
| `sentinels.security.signals.code_scanning.min_severity` | `-` | sentinel | Code scanning: least severity |
| `sentinels.security.signals.codeowners.enabled` | `-` | sentinel | CODEOWNERS file |
| `sentinels.security.signals.dependabot.enabled` | `-` | sentinel | Dependabot alerts |
| `sentinels.security.signals.dependabot.min_severity` | `-` | sentinel | Dependabot: least severity |
| `sentinels.security.signals.runs_deleted.check_window_days` | `-` | sentinel | Days a run is watched |
| `sentinels.security.signals.runs_deleted.enabled` | `-` | sentinel | Runs deleted after being seen |
| `sentinels.security.signals.runs_deleted.max_checks` | `-` | sentinel | Requests per repository |
| `sentinels.security.signals.secret.enabled` | `-` | sentinel | Secret scanning alerts |
| `sentinels.security.signals.workflow.enabled` | `-` | sentinel | Workflow permissions |
| `sentinels.supply.deadline_s` | `-` | sentinel | Time ceiling per round |
| `sentinels.supply.enabled` | `-` | sentinel | Supply chain sentinel on |
| `sentinels.supply.ignore` | `-` | sentinel | Workflow findings to ignore |
| `sentinels.supply.ignore_uses` | `-` | sentinel | Actions that cannot be judged |
| `sentinels.supply.incremental` | `-` | sentinel | Lint only what changed |
| `sentinels.supply.max_calls_per_tick` | `-` | sentinel | Calls per round |
| `sentinels.supply.max_files_per_repo` | `-` | sentinel | Workflow files per repository |
| `sentinels.supply.max_repos_per_tick` | `-` | sentinel | Repositories per round |
| `sentinels.supply.min_rate_remaining` | `-` | sentinel | Allowance kept free |
| `sentinels.supply.refresh_seconds` | `-` | sentinel | Supply chain cycle |
| `sentinels.supply.repos` | `-` | sentinel | Repositories watched for supply chain |
| `sentinels.supply.signals.mutable_ref.enabled` | `-` | sentinel | Actions on a moving branch |
| `sentinels.supply.signals.mutable_ref.level` | `-` | sentinel | Actions on a moving branch: level |
| `sentinels.supply.signals.permissions_missing.enabled` | `-` | sentinel | Workflow without permissions |
| `sentinels.supply.signals.permissions_missing.level` | `-` | sentinel | Workflow without permissions: level |
| `sentinels.supply.signals.permissions_wide.enabled` | `-` | sentinel | Workflow with write-all |
| `sentinels.supply.signals.permissions_wide.level` | `-` | sentinel | Workflow with write-all: level |
| `sentinels.supply.signals.pr_target_checkout.enabled` | `-` | sentinel | pull_request_target with checkout |
| `sentinels.supply.signals.pr_target_checkout.level` | `-` | sentinel | pull_request_target with checkout: level |
| `sentinels.supply.signals.unpinned.enabled` | `-` | sentinel | Actions not pinned to a commit |
| `sentinels.supply.signals.unpinned.level` | `-` | sentinel | Actions not pinned to a commit: level |
| `session_guard` (secure) | `true` | basic | One-use token for changes |
| `show_unclassified` | `true` | general | Show unclassified repositories |
| `siem.queue_max` | `500` | outputs | Events waiting for a SIEM |
| `signed_dir` | `""` | paths | Folder of signature records |
| `sound.ambient` | `false` | general | Background ambience |
| `sound.ambient_volume` | `10` | general | Ambience volume |
| `sound.cooldown_seconds` | `30` | general | Seconds between two sounds |
| `sound.enabled` | `true` | general | Sound alerts |
| `sound.on_connection_lost` | `true` | general | Sound when the connection drops |
| `sound.on_info` | `true` | general | Sound for a notice |
| `sound.on_lesson` | `true` | general | Sound for a new lesson |
| `sound.on_live_recovered` | `true` | general | Sound when the live view comes back |
| `sound.on_new_red` | `true` | general | Sound for a new red |
| `sound.on_report` | `true` | general | Sound for a new report |
| `sound.on_resolved` | `true` | general | Sound when it is solved |
| `sound.on_score_drop` | `true` | general | Sound when the score drops |
| `sound.on_sentinel` | `true` | general | Sound for a security or serious alert |
| `sound.on_stuck` | `true` | general | Sound for a stuck build or queue |
| `sound.on_warning` | `true` | general | Sound for a warning |
| `sound.quiet_enabled` | `false` | general | Quiet hours |
| `sound.quiet_from_hour` | `22` | general | Quiet from |
| `sound.quiet_to_hour` | `7` | general | Quiet until |
| `sound.server_beep` (secure) | `false` | general | Beep of this computer (page closed) |
| `sound.theme` | `"classic"` | general | Theme of the sounds |
| `sound.tick` | `false` | general | Clock tick |
| `sound.tick_seconds` | `1` | general | Seconds between ticks |
| `sound.voices` | `""` | general | Sound of each kind of event |
| `sound.volume` | `40` | general | Volume of the page |
| `sources.multi_owner` (secure) | `false` | extci | Accounts of more than one owner |
| `startup.resume_max_age_hours` | `12` | basic | Show the last picture after a restart (hours) |
| `stuck_minutes` | `120` | polling | A build is stuck after |
| `targets_file` | `-` | paths | Build targets file |
| `teamwork.auto_rerun` (secure) | `false` | teamwork | Re-run once by itself after an infrastructure failure |
| `teamwork.bot_authors` | `["dependabot[bot]", "renovate[bot]"]` | teamwork | Bot accounts of dependency updates |
| `teamwork.bot_branches` | `["dependabot/*", "renovate/*"]` | teamwork | Branch patterns of dependency updates |
| `teamwork.bot_labels` | `["dependencies"]` | teamwork | Labels of dependency updates |
| `teamwork.cancel_policy` (secure) | `[]` | teamwork | Runs that should not run (repository:workflow:branch) |
| `teamwork.dismiss_allowed` (secure) | `[]` | teamwork | People allowed to dismiss alerts |
| `teamwork.dismiss_days` | `30` | teamwork | Days a red run stays set aside |
| `teamwork.dismissed_alerts` | `false` | teamwork | Watch dismissed security alerts |
| `teamwork.enabled` (secure) | `false` | teamwork | Collaboration views and actions |
| `teamwork.forks_help` | `false` | teamwork | Facts about authors of fork runs |
| `teamwork.hide_workflows` | `["Dependabot Updates"]` | teamwork | Workflows hidden from these views |
| `teamwork.inactive_workflows` | `false` | teamwork | Find workflows switched off for inactivity |
| `teamwork.keep_alive_days` | `0` | teamwork | Quiet days before proposing to keep a schedule alive |
| `teamwork.queued_hours` | `6` | teamwork | Hours queued before proposing to cancel |
| `teamwork.refresh_hours` | `6` | teamwork | Hours between reads of a repository |
| `teamwork.repos_per_cycle` | `3` | teamwork | Repositories read per cycle |
| `teamwork.runner_hooks` (secure) | `false` | teamwork | Accept events of self-hosted runner hooks |
| `teamwork.stuck_hours` | `6` | teamwork | Hours running before proposing a forced cancel |
| `tools_dir` | `-` | paths | Folder of the local signing tools |
| `traffic.enabled` (secure) | `false` | traffic | Keep a history of downloads and traffic |
| `traffic.keep_days` | `400` | traffic | Days to keep |
| `traffic.repos` | `[]` | traffic | Repositories to follow |
| `traffic.repos_per_cycle` | `2` | traffic | Repositories per cycle |
| `traffic.views_clones` | `true` | traffic | Visits and clones too |
| `tui.refresh_seconds` | `-` | console | Refresh |
| `tui.theme` | `-` | console | Colours |
| `ui.about_org_logo` | `false` | general | Organization logo in About |
| `ui.alerts_sort` | `"server"` | general | Order of the alerts |
| `ui.compact` | `"auto"` | general | Compact view |
| `ui.copy_report.enabled` | `true` | ai | Copy the report of a repository |
| `ui.now_sort` | `"ecosystem"` | general | Order of the runs happening now |
| `ui.orientation` | `"auto"` | general | Orientation of the page |
| `ui.palette` | `true` | general | Palette and shortcuts |
| `ui.remember_folds` | `true` | general | Remember folded sections |
| `ui.rotate_seconds` | `0` | general | Seconds between tabs of a screen |
| `ui.screen1_orientation` | `"auto"` | general | Orientation of screen 1 |
| `ui.screen1_tabs` | `""` | general | Tabs of screen 1 |
| `ui.screen2_orientation` | `"auto"` | general | Orientation of screen 2 |
| `ui.screen2_tabs` | `""` | general | Tabs of screen 2 |
| `ui.screen3_orientation` | `"auto"` | general | Orientation of screen 3 |
| `ui.screen3_tabs` | `""` | general | Tabs of screen 3 |
| `ui.theme` | `"auto"` | general | Colour theme |
| `updates.check` | `true` | basic | Tell me when a newer version is published |
| `updates.notify_window` | `true` | basic | Window that announces a new version |
| `updates.systemd_helper` | `false` | basic | Update from the page under a systemd user service |
| `upstream.enabled` | `false` | advanced | Follow the original repository of each fork |
| `upstream.forks_per_request` | `8` | advanced | Forks per request |
| `upstream.news_days` | `7` | advanced | Days a new release counts as news |
| `upstream.notify` | `false` | advanced | Tell me when the original is red or has a new release |
| `upstream.refresh_hours` | `12` | advanced | Hours between two readings of a fork |
| `upstream.repos` | `[]` | advanced | Forks to follow |
| `upstream.requests_per_hour` | `6` | advanced | Requests an hour |
| `watchdog_max_abandoned` | `8` | polling | Most calls to GitHub left hanging |
| `watchdog_minutes` | `10` | polling | Restart a stuck refresh after |
| `webhook.clock_skew_s` | `300` | webhook | Clock skew allowed |
| `webhook.enabled` (secure) | `false` | webhook | Receiver on |
| `webhook.live_events_keep` | `-` | webhook | Events kept |
| `webhook.max_bad_per_minute` | `120` | webhook | Requests with a bad signature per address |
| `webhook.max_body_kb` | `1024` | webhook | Largest body accepted |
| `webhook.max_per_minute` | `30` | webhook | Events accepted per repository |
| `webhook.max_verified_per_minute` | `120` | webhook | Requests with a good signature per address |
| `webhook.persist_deliveries` | `true` | webhook | Remember deliveries after a restart |
| `webhook.queue_max` | `500` | webhook | Events waiting to be applied |
| `webhook.record_events` | `-` | webhook | Keep events |
| `webhook.redeliver.enabled` (secure) | `false` | webhook | Ask GitHub to send again what never arrived |
| `webhook.redeliver.hooks` (secure) | `[]` | webhook | Webhooks to look at |
| `webhook.redeliver.interval_minutes` | `60` | webhook | Minutes between looks |
| `webhook.redeliver.max_age_hours` | `24` | webhook | Oldest delivery to ask for (hours) |
| `webhook.redeliver.max_per_run` | `20` | webhook | Most deliveries asked for per look |
| `webhook.reject_stale` | `true` | webhook | Refuse old events |
| `webhook.replay_seconds` | `3600` | webhook | Delivery ids remembered |
| `webhook.secret_env` (secure) | `"MONITOR_WEBHOOK_SECRET"` | webhook | Environment variable with the shared secret |
| `webhook.signing_state` | `-` | webhook | Shared secret |
| `webhook.stale_after_h` | `6` | webhook | Hours before a run left open counts as lost |
| `webhook.transport` (secure) | `"http"` | webhook | How GitHub reaches the receiver |
| `webhook.ws_cleanup` (secure) | `false` | webhook | Delete the temporary hooks a crash left |
| `webhook.ws_max_targets` | `10` | webhook | Most forwarders at once |
| `webhook.ws_targets` (secure) | `[]` | webhook | Repositories or organizations to forward |
| `workspace_root` | `""` | paths | Folder with your clones |
| `workspaces.active` | `""` | paths | Workspace in use |
| `workspaces.list` | `[]` | paths | Workspaces (name=folder) |
