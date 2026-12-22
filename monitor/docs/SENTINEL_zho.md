<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](SENTINEL.md) | [🇪🇸 Español](SENTINEL_spa.md) | [🇫🇷 Français](SENTINEL_fra.md) | [🇮🇹 Italiano](SENTINEL_ita.md) | [🇩🇪 Deutsch](SENTINEL_deu.md) | **🇨🇳 简体中文** | [🇯🇵 日本語](SENTINEL_jpn.md) | [🇵🇹 Português](SENTINEL_por.md)

# 哨兵及其检查 A1-A13

**哨兵**是完整版的后半部分。*监视器*显示此刻什么在运行、什么失败了；*哨兵*每隔几分钟检查整个账户，回答另一个问题：**什么需要人来处理**。它只读取 GitHub（从不写入），在本机保存一份简短的历史，并把发现的内容整理成十三项编号检查，即 **A1 至 A13**，每项一个信号灯。

**精简版不包含它。** `MONITOR_LITE_GITHUB_ACTIONS`（端口 8766）没有哨兵：该模块甚至不会被导入，相关接口返回 404。完整版（`MONITOR_GITHUB_ACTIONS`，端口 8765）会自动启动它；可用 `sentinel.enabled`（设置 > 哨兵）关闭。两个版本对“main 上为红”（A2）使用同一条规则，所以数字一致。

**每日趋势**（地址 `#sentinel-trend`）有自己的菜单入口：每个信号（代码扫描、Dependabot、密钥、拉取请求、红色、候选）一条小曲线及其最新值。哨兵的摘要只保留它自己的面板和一个打开它的按钮。

开启 `sentinel.trend_workflow_marks`(默认关闭)后,每日趋势的图表还会用方块标记某个仓库的 `.github/workflows` 文件有提交改动的日期,使时长或失败数的突变旁边就有解释。每个仓库花费一次请求(`commits?path=.github/workflows`):每轮 `sentinel.trend_workflow_marks_per_tick` 个仓库,同一仓库在 `sentinel.trend_workflow_marks_hours` 小时后才会再查,回溯 `sentinel.trend_workflow_marks_days` 天。只标记每日历史中已有的日期,监视器关闭的日期不会被凭空生成,标记位于 `GET /api/sentinel` 的 `a3.trend.workflows` 中。

**协作**、**安全**、**交付**和**供应链**面板为每个信号显示一张卡片(分别为 6、6、6 和 5 张),每张都有计数、列表、按仓库筛选和一行帮助;交付和供应链还增加按代码分类的表格以及按仓库和级别的筛选。**每日趋势**显示 25 个数据系列,全部来自哨兵已保存的历史(不调用 GitHub):每张卡片给出当前值、较昨天和 7 天前的变化以及一条小曲线;点击卡片可放大查看,可选择 7、30 或 60 天,与第二个系列对比,在图例中开关线条,在提示中读取某一天的值(也可用方向键),查看阈值以及更新和事件标记,并将该范围下载为 CSV 或 JSON。系列出现之前保存的日期显示为空缺,而不是零。 另外七个系列来自周期已经读取的信息 (运行的平均时长和 p95、队列平均等待时间、不稳定的工作流、制品大小、中危和低危警报)；用量最大的各仓库的 Actions 分钟数按天绘制；发布版本的日子会有标记；图表中的基准线是设置项 (`sentinel.trend_green_pct`、`sentinel.trend_health`、`sentinel.trend_quota_pct`)。可选择折线或柱状，可将图表复制为图片；该标签页的简报 (`strend`) 在信号 `trend.daily` 中包含全部系列。

**昨天与今天**（地址 `#sentinel-yesterday`）也有了自己的菜单项，因此哨兵报告占满整个页面：自上次保存的报告以来新出现的、已解决的和仍然存在的内容，针对红色工作流和待签名项。

## 如何启动及其开销

它随完整版监视器启动，在同一进程的独立线程中运行，拥有自己的 GitHub 调用预算（`sentinel.budget_per_hour`，默认 600，以及 `sentinel.max_calls_per_tick`）。当 GitHub 剩余配额低于 `sentinel.min_rate_remaining` 时它停止请求，页面会显示因配额而暂停。它做的任何事都不会写入 GitHub。

## 它写入的文件（位于监视器的文件夹中，从不公开）

| 文件 | 内容 |
|---|---|
| `ci_red.json` | 架构 2：每个仓库中为红的工作流，以及发布等待签名的小时数。供其他工具使用的稳定约定，见 `CI_RED_SCHEMA_zho.md` 和 `CI_RED_BRIDGE_zho.md`。位置：`sentinel.ci_red_file`。 |
| `sentinel_history.json` | 每日合计（警报、红、候选），用于趋势和“自昨天以来新增”。 |
| `sentinel_cache.json` | 慢速读取的最近结果，重启后不必全部重新请求。 |
| `events_monitor.jsonl`, `events_state.json` | 事件流（什么变红、什么被修复），每个事件带稳定的 `code`。 |
| `SENTINEL_REPORT_*.txt` | 每日报告，若存在审计文件夹则保存其中。 |

## 如何解读

每项检查有五个级别之一：**ok**（无需处理）、**info**（值得了解）、**warn**（尽快查看）、**bad**（立即处理）和 **unknown**（尚无法检查：**unknown 绝不会显示为绿色**）。标签页顶部的报告用几行做总结；详情按检查展开。在监视器中被过滤掉的仓库不会被检查。

每个指示灯除了颜色还有形状(ok 为对勾,warn 为感叹号,bad 为叉号,info 为 *i*,unknown 为问号),因此级别从不只依赖颜色。将鼠标悬停在指示灯上,或用键盘移动到它,即可用文字读到它的级别以及变化之前的状态。指示灯按其级别的节奏缓慢呼吸,发生变化的指示灯会播放一次简短的过渡,而当系统要求减少动态效果时,一切都不会移动。

## 各项检查

| 检查 | 检查内容与确切规则 | 配置位置 | 级别与处理方式 |
|---|---|---|---|
| **A1** | **构建。** 运行中或排队时间超过限制的 run 视为*卡住*。同时列出带标签 `build-failed` 或 `build-stuck` 的未关闭 issue。事件为 `dynamic`（Dependabot 内部）的 run 会被忽略。 每一行都会说明等待原因（运行器、批准、运行器离线或长时间构建）；`ci.stuck.*` 可学习每个工作流的上限，或按工作流或运行器标签固定上限。 在队列中超过 `ci.stuck.ghost_days` 天（默认 7，仅首次尝试，开关为 `ci.stuck.ghost_enabled`）的运行是*幽灵队列*：GitHub 永远不会启动它，所以它不算排队、不算卡住，也不触发警报；它被单独计数并列出（`a1.ghosts`），并为每个仓库给出一条信息通知（`ci.ghost_queue`）。 超过时限仍在排队、没有任何作业、且同一分支上同一工作流已有更晚成功运行的运行是*幽灵运行*：它已被 GitHub 丢失（GitHub 甚至可能拒绝取消或删除它）。在同一开关下，它会立即单独列出，无需等待数天（`a1.ghosts` 中的 `phantom`），且只给出一条提示；有作业、没有更晚成功运行或无法读取作业的运行仍视为卡住。等待没有任何运行器携带的标签(不是 GitHub 托管的、不是通用的、也不在列出的任何运行器上)的运行被称为 `no_runner`:永远没有人能接手它。它需要 `ci.stuck.no_runner_check`(默认关闭)和 `runners.enabled`;更大的运行器或其他组织的运行器不在该列表中,会被错误指名,因此由你自己决定是否开启。 | `stuck_minutes` | 有卡住或未关闭 issue 时为 **bad**。打开该 run，取消或重跑；修复后关闭 issue。 对于 GitHub 已丢失、既不能取消也不能删除的排队运行（没有任何作业），其警报上会有 **搁置** 按钮：警报在 `teamwork.dismiss_days` 天内关闭，该运行列在数字下方并带有 **恢复**，GitHub 上不做任何改动。 |
| **A2** | **红色 CI。** 对每个工作流文件，取其在**默认分支**上**最后一次已完成**的 run：失败（`failure`、`timed_out`、`startup_failure`）即为红。`cancelled`、`skipped`、`neutral`、`stale` 的 run、进行中的 run 以及其他分支的 run 不代表任何结论，也不会掩盖更早的红。 只有 `push`、`schedule`、`workflow_dispatch`、`merge_group`、`workflow_run` 和 `repository_dispatch` 的 run 起决定作用（`ci.red_events`）：拉取请求、评论和 issue 永远不会，分支同样叫 `main` 的复刻仓库的拉取请求也不会（`ci.count_fork_runs`）。等待批准的 run（`action_required`，或被环境扣留的 job）是 *等待批准*，既不是红色也不在队列中。`ci.inactive_days` 天未运行的工作流是 *不活跃*，而不是永远红色。合并队列中的失败显示为 `(合并队列)`；`ci.extra_branches` 添加维护分支，`ci.automation_counts` 决定分诊和机器人工作流是否计入。*连续*=连续为红的次数。当仓库的 run 列表与所要求的样本一样长时，某个工作流可能被挤到之外：哨兵会向 GitHub 询问每个这类工作流的最后一次 run。链式工作流(`workflow_run`、`repository_dispatch`)仅在默认分支上且不来自 fork 时才起决定作用。 开启 `ci.group.reusable` 后，调用同一可复用工作流的红色工作流会显示为一个共同原因并只通知一次；开启 `ci.failed_jobs` 后，红色运行会按平台分组说明哪些作业失败。 GitHub 为自身创建的工作流（以 `dynamic/` 开头的路径：Dependabot 更新、依赖关系图、默认的 CodeQL、Copilot 的审查和代理）没有文件：它们永远不是红色 CI，也不会变成*不活跃*；失败的 Dependabot 更新会单独列为警告，其余列为信息（`a2.services`）。 无人处理的红色会*过期*：当失败的运行早于 `ci.red_age_days` 天（默认 30，开关为 `ci.red_ages`），并且没有任何更新的决定性事件的运行时，该工作流显示为不活跃，而不是红色。 设置 `ci.stale_result_hours`(0 = 关闭)后,最后结果比这个小时数更旧的工作流会在表格中标为*过时*(在 `/api/data` 的工作流列表中为 `stale_result`):仅供参考,既不是红色也不是绿色,从不计入评分,仓库读取失败时也不标记。 | `runs_per_repo`, `cold_runs_per_repo`, `sentinel.a2_full_sample_unknown`, `sentinel.a2_resolve_max_calls_per_tick`, `sentinel.a2_resolve_ttl_seconds`, `ci.stale_result_hours` | 有工作流为红时为 **bad**；仓库没有 run 数据或某个工作流无法解析时为 **unknown**（绝不为绿）。修复工作流或重跑；精简版显示相同数字，但因为要猜测默认分支而标为近似值。。 失败的 Dependabot 更新还会为每个仓库生成一条独立的中等严重度警报(`ci.dependabot_failed`,开关 `ci.dependabot_alerts`,默认开启);失败的 Copilot 工作流可以成为一条通知(`ci.copilot_activity`,开关 `ci.copilot_alerts`,默认关闭)。两者都可以像其他警报一样静音 |
| **A2** | **红色 CI。** 对每个工作流文件，取其在**默认分支**上**最后一次已完成**的 run：失败（`failure`、`timed_out`、`startup_failure`）即为红。`cancelled`、`skipped`、`neutral`、`stale` 的 run、进行中的 run 以及其他分支的 run 不代表任何结论，也不会掩盖更早的红。 只有 `push`、`schedule`、`workflow_dispatch`、`merge_group`、`workflow_run` 和 `repository_dispatch` 的 run 起决定作用（`ci.red_events`）：拉取请求、评论和 issue 永远不会，分支同样叫 `main` 的复刻仓库的拉取请求也不会（`ci.count_fork_runs`）。等待批准的 run（`action_required`，或被环境扣留的 job）是 *等待批准*，既不是红色也不在队列中。`ci.inactive_days` 天未运行的工作流是 *不活跃*，而不是永远红色。合并队列中的失败显示为 `(合并队列)`；`ci.extra_branches` 添加维护分支，`ci.automation_counts` 决定分诊和机器人工作流是否计入。*连续*=连续为红的次数。当仓库的 run 列表与所要求的样本一样长时，某个工作流可能被挤到之外：哨兵会向 GitHub 询问每个这类工作流的最后一次 run。链式工作流(`workflow_run`、`repository_dispatch`)仅在默认分支上且不来自 fork 时才起决定作用。 开启 `ci.group.reusable` 后，调用同一可复用工作流的红色工作流会显示为一个共同原因并只通知一次；开启 `ci.failed_jobs` 后，红色运行会按平台分组说明哪些作业失败。 GitHub 为自身创建的工作流（以 `dynamic/` 开头的路径：Dependabot 更新、依赖关系图、默认的 CodeQL、Copilot 的审查和代理）没有文件：它们永远不是红色 CI，也不会变成*不活跃*；失败的 Dependabot 更新会单独列为警告，其余列为信息（`a2.services`）。 无人处理的红色会*过期*：当失败的运行早于 `ci.red_age_days` 天（默认 30，开关为 `ci.red_ages`），并且没有任何更新的决定性事件的运行时，该工作流显示为不活跃，而不是红色。 开启 `ci.reusable_out_of_rankings`(默认关闭)后,文件里只有 `workflow_call` 的工作流的旧运行会从红色列表以及耗时和不稳定工作流排行中移出,哨兵会说明排除了多少个工作流(`a2.reusable_out`);它需要哨兵已经读取的工作流文件。开启 `ci.orphan_workflows`(默认关闭)后,GitHub 仍然列出、但文件已不在默认分支的工作流会作为信息列出,绝不显示为红色(`a2.orphans`):卫生读取本来就会生成的列表与这些工作流文件比对,没有这些文件的仓库计为无法评估。 | `runs_per_repo`, `cold_runs_per_repo`, `sentinel.a2_full_sample_unknown`, `sentinel.a2_resolve_max_calls_per_tick`, `sentinel.a2_resolve_ttl_seconds`, `ci.reusable_out_of_rankings`, `ci.orphan_workflows` | 有工作流为红时为 **bad**；仓库没有 run 数据或某个工作流无法解析时为 **unknown**（绝不为绿）。修复工作流或重跑；精简版显示相同数字，但因为要猜测默认分支而标为近似值。。 失败的 Dependabot 更新还会为每个仓库生成一条独立的中等严重度警报(`ci.dependabot_failed`,开关 `ci.dependabot_alerts`,默认开启);失败的 Copilot 工作流可以成为一条通知(`ci.copilot_activity`,开关 `ci.copilot_alerts`,默认关闭)。两者都可以像其他警报一样静音 |
| **A3** | **安全警报。** 每个仓库未关闭的 CodeQL、Dependabot 和密钥扫描警报及其严重程度，以及自历史上一日以来新增的数量。 | `sentinel.alerts_hot_seconds`, `sentinel.alerts_cold_seconds` | 任何密钥警报或 critical/high 警报为 **bad**；其他为 **warn**；加载中为 **unknown**。先轮换泄露的密钥，再更新或忽略其余。 |
| **A4** | **Dependabot 拉取请求。** Dependabot 未合并的 PR 及其存在时间、*大版本*跳跃和合并冲突；他人的 PR 只计数。Renovate 与 Dependabot 同等对待（`sentinel.dependency_bots`）。 | `sentinel.stale_pr_days` (7), `sentinel.dependency_bots`, `sentinel.bots_apart` | 有大版本跳跃或冲突时为 **warn**；仅有 PR 时为 **info**。合并绿色的；对冲突的变基或关闭。 |
| **A5** | **发布。** (a) *候选*：CHANGELOG 的 `[Unreleased]` 下至少有 `candidate_min_entries` 条，且上一次发布早于 `candidate_days`（或没有发布）。(b) 发布工作流的*绿色构建*比上一次发布更新。(c) *等待签名*：超过 `pending_sign_hours` 仍未签名和发布的绿色构建；只有能用该生态系统的公钥验证通过的签名才算数。条目数按远程默认分支统计（克隆的 `origin/main`，不执行 fetch），而不是克隆当前所在的分支；只能读取工作树时，该行会注明。嵌套的列表行也计入。 | `sentinel.candidate_days` (2), `sentinel.candidate_min_entries` (1), `sentinel.skip_candidate_prefixes`, `sentinel.pending_sign_hours` (24), `sentinel.require_verified_signature` | 有候选或待签名时为 **warn**；有未发布的绿色构建时为 **info**。切出发布或为构建签名。 |
| **A6** | **卫生。** 每个仓库：规则集 `protect-main` 为 ACTIVE、标签 `dependencies` 存在、必需文件存在（默认 README、LICENSE、CHANGELOG、SECURITY）、要求按 SHA 固定、`allowed_actions` 为 `selected`，且没有被 GitHub 停用的定时工作流。规则集名称是设置项（`sentinel.hygiene.ruleset_names`，可用模式）；在 `effective` 模式下，只要 GitHub 报告默认分支有规则或保护即视为已保护，不论规则集叫什么；其他名称的许可证文件（LICENSE-MIT、COPYING）也算，还可以计入社区档案和账户的 `.github` 仓库。令牌无法得知的内容（无管理员权限）显示为“无法评估”：既不是绿色也不是警告。 在 `effective` 模式下会合并三个公开的回答（规则集的规则、`protected` 和分支的经典 `protection`）：只有经典保护的仓库也算受保护，规则列表为空本身并不意味着“没有保护”；A6 的每一行说明是什么保护了分支（`ruleset`、`classic`、`both`、`none`），GitHub 没有回答时则不显示。 `sentinel.hygiene.ruleset_mode` 的默认值是 `effective`；改为 `name` 即恢复要求特定名称规则集的旧规则。 只有当 fork 有自有 CI 时才在这里（以及工作流 lint 和评分中）被评判，也就是在最近 `ci.fork_own_ci_days` 天内有自己的推送、拉取请求、手动或合并队列运行（开关为 `ci.forks_need_own_ci`）；复制来的定时任务不算。其他 fork 会单独列出（`a6.forks_idle`），不予评判。 启用 `upstream.enabled`(默认关闭)后,还会跟踪每个 fork 的原始仓库:其检查状态和最新发布;启用 `upstream.notify` 后会给出信息通知 `ci.upstream_red` 和 `ci.upstream_release`。 对于带有计划工作流且最后一次推送早于 `sentinel.schedule_countdown_after_days` 天(默认 45)的公开仓库,面板会增加一行信息,显示 GitHub 停用计划任务(60 天没有推送之后)之前还剩几天;它只使用哨兵已经读取的最后一次推送日期,日期未知时会显示*无法评估*,并且绝不会是红色。 | `sentinel.required_files`, `sentinel.hygiene_seconds`, `sentinel.hygiene.ruleset_mode`, `sentinel.hygiene.ruleset_names`, `sentinel.hygiene.skip`, `sentinel.hygiene.community_fallback`, `upstream.enabled`, `upstream.notify`, `sentinel.schedule_countdown_after_days` | 任一仓库有问题时为 **warn**；仍有未检查的为 **info**。每个问题都会指出修复方法。 已关闭 Actions 的仓库不会按固定、允许的操作或工作流来评判。 `sentinel.hygiene.exclude`（默认为空）可排除仓库：名称模式（`*-CI`）或单词 `private`、`public`，从所有检查中排除；加上 `=file+label` 则只排除部分检查。 |
| **A7** | **用量。** 每个仓库和生态系统最近 24 小时与 7 天的 Actions 分钟数、剩余的 API 配额，以及每个生态系统的*预算*：低于上限 80% 为 **ok**，达到 80% 为 **warn**，达到 100% 为 **over**。带 ≥ 的数值是最小值：运行列表已满且未回溯到窗口起点的仓库，实际运行次数多于显示的数量。 | `sentinel.min_rate_remaining` (800), `sentinel.minutes_budget`, `sentinel.minutes_budget_period` (7d) | 配额低于限制或预算达到 80% 时为 **warn**。降低刷新频率或精简过长的工作流。 |
| **A8** | **轮次。** 读取审计文件夹中的审计和轮次文件（`sentinel.audit_files` 的匹配模式）并显示其状态。没有审计文件夹则为空。 | `sentinel.audit_files.*`, `audit_dir` | 仅 **info**。无需处理。 |
| **A9** | **路线图。** 各生态系统的 GitHub Projects 看板是否*有活力*：最近 8 天内已对账，且不早于其定义。需要 `gh` 的 `read:project` 权限；没有时标签页仅按定义工作，并说明缺什么。定义从远程默认分支读取；无法读取播种工作流的运行记录时（配额、网络），该标签页显示错误，而不会说它从未运行。 | (fixed: 8 days) | 看板过期或从未对账为 **warn**；未配置为 **unknown**。 |
| **A10** | **Actions 与发布的表面。** 对克隆仓库进行的二十五项只读检查和少量冷调用，列在下表中。每项都有开关，必要时还有阈值。 | `sentinel.surface.*` | 按检查项，见下文。配额不足时暂停（报告会说明）。 |
| **A11** | **发布就绪度、生态系统健康度与固定版本。** 每个仓库的就绪度（条目、CI、版本、构建、签名、下一步）；每个生态系统 0-100 的健康分，按权重扣除红、卡住、密钥、高危警报、警报、陈旧 PR、未签名构建和卫生的扣分；以及落后的依赖固定版本。只有当 `min_coverage` 比例的仓库有数据时才显示分数。 完全没有工作流的仓库（克隆中没有工作流文件且没有运行）不适用：它不会拉低覆盖率，并单独列出；低于最低值的组会显示“数据不足”，并说明有数据的仓库数量以及缺少数据的仓库。 | `sentinel.readiness.*` (`warn_below` 70, `min_coverage` 0.5) | 分数低于 `warn_below` 为 **warn**；有落后仓库为 **info**；数据不足为 **unknown**。 |
| **A12** | **分析。** 每个工作流、其作业排队时间和每个步骤的 p50 / p95；比平时变慢的工作流（`analytics.slow_factor`）；*不稳定（flaky）*的工作流（失败后在同一提交上通过）。只是标签，绝不改变什么算红。 时间按 run 的最新一次尝试计算：重新运行绝不使用第一次尝试（不会出现数天的排队或数百天的时长；未知的等待留空），批准后的重试不算 flaky（`ci.rerun_timing` 还会向 GitHub 查询已完成的重新运行的实际时长）。 开启 `productivity.enabled` 后,还会根据本人的记录逐项任务显示节省时间的估算(没有记录则为 `no_data`)。 | `analytics.*`, `productivity.*` | 没有自己的信号灯。先看变慢的和 flaky 的。 |
| **A13** | **工作流 linter。** 对本地克隆的静态规则(将 `lint.source` 设为 `auto` 或 `sparse` 时,也检查没有克隆的仓库,文件从 GitHub 读取:每个周期在预算内只用少量调用,SHA 未变的文件不会再次读取;读不到或无法检查的内容会显示为*无法评估*并给出原因,例如 SSO 未授权、缺少权限范围或没有克隆)：`unpinned_uses`、`permissions`、`secrets_in_clear`、`injection`、`pr_target`。每个发现都有级别（信息/警告/错误）；注释 `# monitor-lint: ignore 规则 原因` 或 `lint.ignore` 可将其静音。 | `lint.*` | 取最严重发现的颜色。先修复错误；页面可按级别过滤。 |

## A10 的各项检查

它们都是给人的只读建议；监视器从不关闭 issue、合并拉取请求或发布版本。用 `sentinel.surface.checks.<名称>.enabled` 关闭其中一项。

| 检查 | 查找内容 | 默认 |
|---|---|---|
| `workflows_disabled` | 被手动禁用的 workflow | on |
| `dead_schedule` | 没有运行记录的定时任务 | on · days=14 |
| `unpinned_uses` | 未用 SHA 固定的 uses: | on |
| `broad_permissions` | 权限过宽（write-all） | on |
| `pr_target` | 检出 PR 代码的 pull_request_target | on |
| `stuck_concurrency` | 并发卡住（同一 workflow 有多个排队运行） | on · minutes=60 |
| `matrix_os` | 仅在矩阵中的一个系统上失败 | on · max_per_tick=4 |
| `artifacts` | 构建产物（artifact）开销 | on · max_mb=500, retention_days=30 |
| `required_checks` | 为红色或缺失的必需检查 | on |
| `commit_state` | 最新提交的状态:所有应用的所有检查和状态 | off · include_other_apps, include_statuses, include_pr_heads (`sentinel.surface.checks.commit_state.include_pr_heads`), pr_heads_max |
| `release_assets` | 已发布但不完整的 release | on · recent_days=30, required, require_sha256, require_signature, allow_empty（允许没有文件的发布） 某个工作流在 `required` 中为空列表（`site-build.yml` 和 `pages.yml` 的默认值）表示不要求任何文件；每个仓库只得出一个结论，依据其所有工作流的要求。`required` 中的 `repo:NAME` 键指定该仓库的发布包含哪些文件，不受其工作流要求的影响（空列表表示没有文件）。 |
| `tag_vs_version` | 标签与清单版本对比 | on · prefixes (`sentinel.surface.checks.tag_vs_version.prefixes`), prerelease_ok |
| `tag_vs_version` | 发布标签与清单/CHANGELOG 版本对比 | on |
| `packages` | GitHub Packages | on |
| `drafts` | 被遗忘的草稿与预发布 | on · days=14 |
| `security_aged` | 按存续时间排列的严重/高危告警（仓库排名） | on · days=30 |
| `coverage` | 安全覆盖情况（CodeQL / Dependabot） | on |
| `secret_resolved` | 密钥扫描：未处理与已解决 | on |
| `dependabot_priority` | 按优先级排序的 Dependabot | on |
| `issue_close` | 可以关闭的 issue（仅为建议） | on |
| `milestones` | 各生态系统已过期的里程碑 | on |
| `pr_human` | 长期未处理的人工 PR | on · days=7 |
| `pr_workflow_touch` | 修改 workflow 或 CODEOWNERS 的 PR（优先） | on |
| `merge_queue` | 合并队列：已批准且 CI 为绿色 | on |
| `maturity` | 清单中的成熟度与证据对比 | on |
| `parity` | 8 种语言 README 一致性被破坏 | on |
| `attestation` | 构建证明 | on · max_per_tick=3 |

表面检查读取什么：克隆按它所知道的远程默认分支来判断（从不按工作区的分支或文件判断）；如果产生某项必需检查的工作流在每个拉取请求上运行、但并非在该分支的每次推送上运行，最新提交上不会把它报告为缺失；超过一千项的工件列表以 `+` 标示。

## 所有配置在哪里

上面的每个阈值都是设置页中**哨兵**、**表面检查（A10）**、**就绪度（A11）**、**文件夹与文件**、**分析**和**工作流 linter** 标签页的设置项，也是 `actions_monitor.json` 的键。带范围的完整列表见 `SETTINGS_zho.md`。帮助面板和 `--help-topics sentinel` 可离线显示本页。

## 哨兵不会隐瞒的事

一轮不会因为一个坏元素而放弃整个账户:每个仓库、文件、条目和阶段都在各自的保护中读取,失败会连同原因记录下来(状态的 `errors`),其他部分继续。没能读到的会被**保留而不是关闭**:现在读不到的仓库的已知告警会留下(标为未读),而不是算作已修复;该仓库按名称列为“未检查”(状态的 `unchecked`,`read_report.py` 的“尚未检查”一行),绝不算作零告警。离开范围的仓库连同其告警和错误一起移除。CI 哨兵的读取(代码扫描和密钥的告警、每个仓库的设置)也有时间上限 `sentinel.deadline_s`(30 秒;0 = 无):超过后不再开始新的仓库,没轮到的留到下一个周期并被点名。运行器列表会点出它没有读取的仓库(`/api/runners` 的 `unchecked`)。一个契约测试对注册表中的每个哨兵执行相同的检查。

## 第二个哨兵与警报列表

除了这个哨兵（CI），完整版还有 **Collab 哨兵**，它按自己的周期关注未关闭的 Issue 和拉取请求，从不向 GitHub 写入：[COLLAB_zho.md](COLLAB_zho.md)。**警报**标签页把两者的警报汇总成一个列表，可按来源和级别筛选，并提供会自行结束的本地静音（`alerts.mute_hours`）；`GET /api/alerts` 提供同一个列表。

## 左侧菜单：分组与哨兵

菜单有五个带标题的分组（可折叠，监视器会记住）：“监控”（现在、警报、图表）、“哨兵”（概览、CI 哨兵、协作哨兵、安全哨兵）、“团队”（团队健康、舰队、仓库）、“报告与学习”（报告、定时报告、经验教训、历史）和“系统”（设置）。每个条目都有自己的地址：`#team-health`、`#fleet`、`#team-reports`、`#reports`、`#lessons`、`#sentinel`、`#sentinel-ci`、`#sentinel-collab` 和 `#sentinel-security`（也可用相同词语的 `?view=`）。旧地址（`#team`、`#sent`、`#alerts/reports`、`#team/fleet` 等）仍会打开正确的面板。

三个哨兵可以开启或关闭（`sentinel.enabled`、`sentinels.collab.enabled`、`sentinels.security.enabled`）。哨兵的菜单项仅在其开启时出现，三个都关闭时“哨兵”分组也会消失；页面在下一次刷新时跟随状态。已关闭哨兵的地址仍会打开其面板，面板说明它已关闭，并带有一个打开其设置开关的按钮。A1 至 A13 面板属于 CI 哨兵；每个条目的徽标只统计它自己哨兵的警报。

您在 A1 至 A13 各栏目中折叠或展开的内容会保持原样：页面在每次刷新时重新绘制，但会按名称记住每一个栏目（`ui.remember_folds` 默认开启，也会把选择保存在浏览器中）。

## A5 的签名队列

一次运行只有同时满足以下条件才会进入签名队列：(a) 不是试运行（dry run；“Prepare the draft”步骤已执行），(b) 有等待中的发布草稿，或仓库没有任何已发布的发布版本，(c) 该版本尚未带签名发布。监视器每六小时检查队列中的每次运行一次（该运行的作业和其仓库的发布：两次读取，每个周期最多三次运行，受同一额度闸门限制）。离开队列的条目会列在下方，显示为“已检查：vX 已发布”或“试运行”；尚未被查看的行会保留并标记为未检查。
## 关于仓库的备注

这些都是监视器的备注:它们只读取,绝不写入 GitHub,默认关闭或为空。

- **是什么触发了红色。** 每个红色都带有一个类别:`pr`(拉取请求)、`main`(推送)、`nightly`(定时)、`manual`(人或外部调用)、`queue`(合并队列)、`chained`(另一个工作流)或 `other`。警报标签页以标签显示它并可按它筛选(「触发方式」)。哪些事件算作红色仍由 `ci.red_events` 决定,被关注的维护分支仍由 `ci.extra_branches` 添加。
- **预期红色**(`expected_red.enabled`)。在警报标签页或命令面板中,把某个工作流(或用 `*` 代表一个仓库)标记为有意的红色,并写明原因、负责人和天数(不超过 `expected_red.max_days`)。标记有效期间,它的红色单独列出、不计数、不报警;到期后红色恢复,并产生一条警报说明标记已到期,直到你移除或重新标记。
- **按用户统计的异常克隆**(`audit_feed.clone_alert.enabled`)。从组织的审计日志读取 `git.clone`(只有部分套餐提供;你的套餐没有时,响应会给出 `available: false`)。在 `window_hours` 内克隆的不同仓库数超过 `threshold` 的用户会在警报中被点名;机器人按名称模式和以 `[bot]` 结尾被排除。
- **元数据列**(`fleet.meta_columns`)。`{"name", "path", "regex"}` 的 JSON 列表,最多五个。表达式在第一条匹配行上的第一个分组(或整个匹配)就是该列的值;只查看文件的前 8 KB。
- **落后于原仓库的复刻**(`fleet.fork_behind`,默认关闭;`fleet.fork_behind_per_call`,默认 5)。仓库表为复刻增加一列,显示原仓库比该复刻多出的提交数(复刻的默认分支与其原仓库的默认分支比较)。每个复刻需要两次读取(复刻本身和比较),每轮最多读取 `fleet.fork_behind_per_call` 个复刻,两轮之间至少相隔 30 秒,答案保留 `fleet.meta_ttl_hours` 小时。无法读取的复刻(没有权限、原仓库已删除、分支缺失)既不标绿也不标红:该列显示“无法评估”。只会查询哨兵已知是复刻的仓库。`GET /api/meta-columns` 以 `fork_behind` 返回答案。
- **团队外部人员**(`sentinels.collab.rules.watch_external_comments`、`external_days`、`team_members`)。团队外部人员的议题或拉取请求在 `external_days` 天后仍无人回复或处理,就会产生代码为 `collab.issue.external` 的警报。

| 路由 | 作用 |
|---|---|
| `GET /api/expected-red` | 各标记及其状态(`active` 或 `expired`) |
| `POST /api/expected-red` | `{"action": "add", "repo", "workflow", "reason", "owner", "days"}` 或 `{"action": "remove", "id"}`(维护者,需页面的一次性令牌;记入操作日志) |
| `GET /api/clone-anomalies` | 根据审计日志,超过阈值的用户(维护者) |
| `GET /api/meta-columns` | 各列以及每个仓库目前找到的值 |
