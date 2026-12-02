<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](ANALYTICS.md) | [🇪🇸 Español](ANALYTICS_spa.md) | [🇫🇷 Français](ANALYTICS_fra.md) | [🇮🇹 Italiano](ANALYTICS_ita.md) | [🇩🇪 Deutsch](ANALYTICS_deu.md) | **🇨🇳 简体中文** | [🇯🇵 日本語](ANALYTICS_jpn.md) | [🇵🇹 Português](ANALYTICS_por.md)

# 分析、条件读取与连接丢失

监视器从已读取的运行中学到什么,如何节省配额,以及如何在断网时存活。一切都在本地;不会向任何地方发送内容。

## 时长、排队时间与步骤

- 每个工作流成功运行时长的 `p50` 和 `p95`;作业开始前等待的时间(从创建到开始);以及工作流每个步骤的 `p50` 和 `p95`。工作流有 `analytics.min_samples` 个样本后才显示数据。
- 作业和步骤的时间需要已完成运行的作业:每个周期最多读取 `analytics.jobs_per_cycle` 个运行,每个只读一次(0 表示不读)。入站 Webhook 可免费提供这些数据。
- 它们以 `ghamon_workflow_duration_seconds`、`ghamon_job_queue_seconds` 和 `ghamon_step_duration_seconds` 导出(标签 `quantile` 0.5 / 0.95;需要 `per_repo`),也在 Grafana JSON 数据源中(`durations`、`queue`)。`slower` 列出 p50 达到平时 `analytics.slow_factor` 倍的工作流。 那里比较的 p50 是取自抽样作业的作业运行时间（不含等待运行器或审批的时间）；它还必须比平时多出 `analytics.slow_min_seconds`，且工作流需要 `analytics.slow_min_days` 天的历史。


## 不稳定的工作流(flaky)

在同一提交上先失败后通过(或其运行需要再次尝试)的工作流会被标记为不稳定:`ghamon_workflow_flaky_rate`。这只是标签:什么算“红色”不会改变。


## 条件读取(ETag)

- 每次读取运行列表都会发送 `If-None-Match`;没有变化时 GitHub 返回 `304 Not Modified`,该响应不消耗配额。页眉显示节省了多少次读取,`ghamon_etag_saved_total` 对其计数。`cache.etag.enabled` 和 `cache.etag.ttl_hours` 在设置标签页中。 每个条目都属于读取它的凭据(键中包含令牌的简短指纹,绝不是令牌本身),因此 `304` 永远不会返回另一个身份的内容。仍在变化的状态始终完整读取:运行的作业、单个运行、检查套件和检查运行(`cache.etag.skip_stateful`),以及上次回答中仍有排队或进行中运行的运行列表(`cache.etag.revalidate_active`)。拒绝(非速率限制的 404 或 403)会被记住 `cache.negative_ttl_s` 秒。`/metrics` 还会统计没有 ETag 的回答、有意完整读取的次数和未重复的拒绝,面向 AI 工具的简报中有信号 quota.etag。
- 当 GitHub 发来监视器不认识的状态或结论,或没有可用编号的运行时,面向 AI 工具的简报会出现 schema.drift:未知值按原样显示,绝不会被计为红色或绿色。
- 缓存是本地文件 `etag_cache.json`(从不发布);损坏的文件只会变成空缓存。
- 文件有大小上限 `cache.etag.max_mb`(默认 40 MB,0 = 不限):文件将超出时,写入时丢弃最旧的条目。代价是可度量的:每个被丢弃的条目会使其端点的下一次读取变成完整读取(消耗一次配额调用)而不是 304,缓存统计中的 `cap_misses`(连同 `trimmed`、`file_bytes`、`max_mb`)会统计这些读取。


## 连接丢失时

如果某个周期的所有读取都因连接问题(而非登录或配额问题)失败,页面会保留最后的画面并显示红色横幅“自 HH:MM 起无连接”。不会抛出异常;监视器会自动恢复,并各写入一次 `offline` 和 `online` 事件(可被通知)。期间 `ghamon_offline` 为 1。

## 历史保留多久

除了分析区块里的 `keep_days`,保留任务还会删除早于 `retention.analytics_days`(默认 180)的历史日期;样本数量本身由 `max_samples` 限制。详见 [STORAGE_zho.md](STORAGE_zho.md)。


## 节省的时间(估算)

默认关闭(`productivity.enabled`)。开启后,该部分会逐项任务显示监控器每周节省多少分钟,公式见 [PRODUCTIVITY_zho.md](PRODUCTIVITY_zho.md):每周次数 x 没有监控器时每次的分钟数 x 该任务的节省比例。

- 量化两项任务。**监视**(手动查看 Actions 标签页并判断哪些是红色的)的每周次数和分钟数取自你的记录(`productivity.watch_times_per_week`、`productivity.watch_minutes_before`)。**排查**(找出失败运行的原因)统计监控器在 `productivity.window_days` 内掌握的失败运行,分钟数取自你的记录(`productivity.triage_minutes_before`)。
- 监控器无法知道安装之前你做了什么。没有这些记录的任务显示 **无数据**,不会编造数字。只要每项任务都没有记录,总计也显示无数据。
- 如果你还记录了有监控器时的分钟数(`productivity.watch_minutes_after`、`productivity.triage_minutes_after`),节省比例就依据你的记录测得:1 - 之后 / 之前。否则使用 `productivity.saving_percent`(默认 90)的百分比,表中标注 **假设(未测量)**。
- 填写 `productivity.team_hours_per_week` 后,估算还会说明节省的分钟占工作时间的比例。
- 修复故障所需的时间与有无监控器无关,从不计入。只统计监控器持有的失败运行:运行列表很长时,实际失败数可能多于显示的数量。
- 仅本地、只读:不调用 GitHub,任何内容都不会离开电脑。它出现在 `/api/analytics`(`time_saved`)、A12 面板的摘要,以及供 AI 工具使用的概览标签页简报中。
