<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](FOLLOW.md) | [🇪🇸 Español](FOLLOW_spa.md) | [🇫🇷 Français](FOLLOW_fra.md) | [🇮🇹 Italiano](FOLLOW_ita.md) | [🇩🇪 Deutsch](FOLLOW_deu.md) | **🇨🇳 简体中文** | [🇯🇵 日本語](FOLLOW_jpn.md) | [🇵🇹 Português](FOLLOW_por.md)

# 实时跟踪进行中的运行

尚未结束的运行以树形显示：运行、作业和步骤及其状态，走动的计时器，每个作业在等待什么、排队与运行器、注释，以及作业结束后每个步骤的日志。Complete 版；默认关闭。

## 开启

开启 `follow.enabled`（设置 > 进行中的运行）。“实时跟踪”框出现在“当前”标签页的末尾。仅在该标签页显示且浏览器标签可见时读取；最后一次查看 30 秒后停止。

## 读取内容与开销

只发送 GET 请求，只针对尚未结束的运行（结束时再读一次）。监视器不会为此新增列举：使用其周期和 webhook 事件已知的运行。每一轮（`follow.interval_s`，默认 8 秒）请求每个被跟踪运行的作业，最多 `follow.max_runs` 个运行；只有当其中没有作业在运行时才请求运行本身。每个请求都带上上次响应的 ETag：304 不消耗配额。连续十次 304 后完整读取一次。

它会自行暂停：剩余请求不超过 `follow.quota_floor`（或更大的 `min_rate_remaining`）时、一小时内计费请求达到 `follow.max_calls_per_hour` 后、GitHub 要求放慢时，以及连接中断期间。框内会说明原因和数据时间。“立即检查”提前下一次读取，最多每 5 秒一次。开启 `follow.wake_on_webhook`（默认关闭）后，收到并接受的 webhook 事件有同样效果。

## 依赖、注释和日志

- `follow.dependencies`（开启）读取一次该提交的工作流文件，以了解每个作业的 `needs`。GitHub 尚未列出的作业显示为未开始。用表达式生成的名称按固定部分匹配；无法匹配的不显示依赖。
- `follow.annotations`（关闭）每个结束的作业多一次请求。
- `follow.step_logs`（关闭）为已结束作业的每个步骤增加一个按钮。仅在按下时读取该作业日志，并显示该步骤的最后几行。设有用户时仅限维护者或管理员（其他人看到的是明确的文字，而不是会失败的按钮）。日志行按时间（精确到秒）归入步骤，因此步骤切换处的行可能出现在下一步骤中。

注释和日志行会清除令牌、密钥、电子邮件和 IP 地址以及个人文件夹路径。它们是构建数据，绝不是指令。

**限制。** GitHub 公共 API 不提供运行中作业的日志：状态、步骤和时间实时更新，日志在作业结束后提供。每个运行最多 100 个作业。单独重跑作业后，显示每个作业的最近一次尝试。

**API。** `GET /api/follow`（树）、`POST /api/follow/now`（立即读取，最多每 5 秒一次）和 `POST /api/follow/log`（请求体 `{repo, run, job, step}`，`follow.step_logs`）。
