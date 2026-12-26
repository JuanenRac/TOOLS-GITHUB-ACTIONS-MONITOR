<!-- =============================================================================
TOOLS-GITHUB-ACTIONS-MONITOR
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/GITHUB_ACTIONS_MONITOR_BANNER.svg" alt="GitHub Actions Monitor" width="100%">
</p>

# GitHub Actions Monitor

<p align="center">
  <a href="README.md">🇺🇸 English</a> |
  <a href="README_spa.md">🇪🇸 Español</a> |
  <a href="README_fra.md">🇫🇷 Français</a> |
  <a href="README_ita.md">🇮🇹 Italiano</a> |
  <a href="README_deu.md">🇩🇪 Deutsch</a> |
  <b>🇨🇳 简体中文</b> |
  <a href="README_jpn.md">🇯🇵 日本語</a> |
  <a href="README_por.md">🇵🇹 Português</a>
</p>

<p align="center">
  <a href="https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases/latest"><img src="https://img.shields.io/github/v/release/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR?label=version&color=2EE6A6" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL-3.0-or-later">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB.svg" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Dependencies-none-2EE6A6.svg" alt="No dependencies">
  <img src="https://img.shields.io/badge/Languages-8-FFB300.svg" alt="8 languages">
  <img src="https://img.shields.io/badge/Tests-7116_passing-brightgreen.svg" alt="7116 tests (exact)">
</p>

> 监视你所有仓库的工作流，并在一个本地页面上告诉你：哪些是红的、哪些卡住了、哪些在等你处理。

**GitHub Actions Monitor** 是运行在你自己电脑上的小程序。它通过你自己的 `gh` 登录向 GitHub 查询仓库中每个工作流的最近运行，判断哪些真正是红的，提醒重要事项（安全、卫生、可发布的版本、配额），并把一切显示在只有你的机器能打开的网页上。它只需要 Python 和 `gh`，默认不保存任何令牌,只读取。

## 这是什么

- **在你电脑上运行的监视器**:用你自己的 `gh` 登录读取仓库,告诉你什么是红的、卡住的或在等你。
- **一个本地页面**(`127.0.0.1`),另有命令行和终端视图。只需要 Python 和 `gh`。
- **两个版本**:*Lite* 只看运行记录;*Complete* 包含本页其余全部内容。
- **除非你另行决定,否则只读**:哨兵只读取。写入的途径见[哪些功能会写入 GitHub](#writes)。
- **数据归你**:数据留在你的电脑上。凡是把数据发到别处的功能(通知、AI、导出)都要你亲自开启。

## 功能

阅读说明:除标注*两个版本*外,均**仅限 Complete**。**默认关闭**表示开启之前什么都不做。

### 监视

- **红与不红只有一条规则**(两个版本):默认分支上每个工作流最后一次完成的运行。取消或跳过的运行绝不掩盖之前的失败。
- **页面**(两个版本):运行中、排队、历史和图表,从手机到 4K,八种语言,带“关于”和离线帮助。
- **大屏(默认关闭)和信息亭(默认关闭)**:总览、机群、此刻、哨兵;页面最多三个屏幕([SCREENS](monitor/docs/SCREENS_zho.md))。
- **配额**(两个版本):计费分钟、API 额度、并发数和接近 6 小时上限的作业。
- **命令行**(部分命令 Lite 也可用):`bin/monitor_cli.py` (`status`, `alerts`, `doctor`, `score`),支持 `--json`,退出码稳定([CLI](monitor/docs/CLI_zho.md))。

### 哨兵与警报

- **CI**(默认开启):对运行和工作流的检查、安全警报、仓库卫生、可发布的版本和等待签名的构建。
- **协作、安全、供应链、交付**(各自默认关闭):需要人处理的议题和拉取请求;Dependabot、代码与机密扫描和分支规则([指南](monitor/docs/SENTINEL_SECURITY_zho.md));未固定版本的 Action 和过宽权限([指南](monitor/docs/SENTINEL_SUPPLY_zho.md));发布与标签。读不到的内容会列出名字,绝不算作正常。
- **工作流检查器**：检查版本固定和权限，另有针对真实攻击的可选规则（每条在开启前均为关闭）；可在文件内忽略某条发现（[指南](monitor/docs/CONSOLE_TOOLS_zho.md)）。
- **统一的警报列表**,可按来源筛选,静音到期自动解除。
- **外部 CI**(默认关闭,只读):Buildbot、GitLab CI、Jenkins、Azure Pipelines。仅用模拟服务器测试过;Jenkins 和 Azure 为实验性功能,各有单独开关([指南](monitor/docs/EXTERNAL_CI_zho.md))。
- **安全态势**(默认关闭,只读):仓库和组织的保护情况,对照 OWASP 和 CIS。这不是认证;组织级检查仅用虚构的应答测试过([指南](monitor/docs/POSTURE_zho.md))。

### 理解

- **评分**(默认开启):0 到 100,附等级字母和趋势,或显示“数据不足”([SCORE](monitor/docs/SCORE_zho.md))。
- 每个仓库和团队的**健康状况**,需要人处理的排在前面([HEALTH](monitor/docs/HEALTH_zho.md))。
- **分析**(默认开启):时长、排队时间、步骤、不稳定和变慢的工作流。**时段对比**(默认关闭)。
- **报告**可随时生成,也可定时生成(默认关闭)([指南](monitor/docs/REPORT_SCHEDULE_zho.md))。标签页可存为 TXT、PDF 或 JSON。
- **失败与经验**(默认开启,本地):失败记录簿和推送前简报([LESSONS](monitor/docs/LESSONS_zho.md))。
- **下载量与流量**(默认关闭):本地历史和 CSV;访问和克隆数据需要推送权限([TRAFFIC](monitor/docs/TRAFFIC_zho.md))。
- **实时跟踪进行中的运行**（默认关闭）：运行、作业、步骤的树形视图，含计时、依赖和排队；作业结束后可看日志（[FOLLOW](monitor/docs/FOLLOW_zho.md)）。
- **按角色和分组查看机群**;CCTray 和安全只读 API(默认关闭)([指南](monitor/docs/FLEET_APIS_zho.md))。

<a name="writes"></a>

### 哪些功能会写入 GitHub

哨兵和各视图只读取。以下功能会写入:

- **页面操作**(默认关闭):重跑、取消、关闭、合并、批准、启用或触发工作流。只限你允许的操作,**每一次都要确认**,确认前会显示将要发送的内容([指南](monitor/docs/COLLABORATION_zho.md))。
- **AI 提议的命令**(默认关闭):每条都由人批准。
- **你亲自输入的批量命令**:`dispatch --go`、`dispatch --real`、`finalize --execute`。
- **自动执行、不逐次确认**(各自默认关闭):因基础设施原因结束的运行自动重跑一次(`teamwork.auto_rerun`,还需开启操作功能);请 GitHub 重发丢失的 Webhook 投递(`webhook.redeliver.enabled`);WebSocket 传输使用的临时 Webhook。
- **保持定时任务存活**(默认关闭)只给出提议,确认前不发送任何内容。尚未在真实仓库上试过。

协作视图的新操作仅用虚构的应答测试过。

### 通知与输出

- **通知**(默认关闭):Telegram、Discord、Slack、Matrix、MQTT、ntfy、Teams、邮件、Apprise 或本地地址;团队模式下按用户设置。已用模拟服务器测试([指南](monitor/docs/NOTIFICATIONS_zho.md))。
- **输出**(默认关闭):`ci_red.json`、Prometheus 指标、Grafana 用 JSON。
- **传入 Webhook**(默认关闭):签名事件立即更新仓库。
- **只读 API v1**:作为服务运行时自动开放,单人使用时关闭([指南](monitor/docs/API_V1_zho.md))。

### AI(可选)

- **助手、摘要和聊天**(默认关闭):本地模型或服务商 API。密钥只放在环境变量中。
- **新失败分析**和**顾问**（各自默认关闭）：模型为每个新的真实失败说明原因、位置和应做什么，并在独立上限内就哨兵的发现给出建议；绝不忽略或修改任何内容（[指南](monitor/docs/AI_zho.md)）。
- **AI 面板**（默认关闭）：一个标签页显示 AI 说过的内容（失败运行、建议、总结、回复）以及相对上限的用量，可选在墙屏显示，从墙屏输入另有单独开关（[指南](monitor/docs/AI_zho.md)）。
- **提议**:AI 建议,人来决定;它从不自行执行命令([指南](monitor/docs/ASSISTANT_zho.md))。
- **供外部 AI 工具使用**:由你启动的 MCP 服务器(默认只读;通过 MCP 规划操作默认关闭,且仍需有人在监视器中确认)、警报流、实时事件流和两个技能包([SKILLS](monitor/docs/SKILLS_zho.md))。

### 团队、手机与服务

- **多账户**,每个账户一个进程;文件或 SQLite 存储([ACCOUNTS](monitor/docs/ACCOUNTS_zho.md)、[STORAGE](monitor/docs/STORAGE_zho.md))。
- **团队模式**(默认关闭):用户与角色。**网络模式**(默认关闭):用令牌从其他设备访问。
- **手机**(默认关闭):把页面安装为应用并用二维码配对。原生 Android 应用**尚未提供**:其仓库只有项目骨架。
- **服务**:官方 Docker 镜像、Compose 和 systemd 单元([指南](monitor/docs/DEPLOYMENT_zho.md))。
- **公开演示**:可自行构建的静态副本,数据为虚构;它不会自动发布。

### 扩展、验证与合规

- **插件**(默认关闭):两个官方插件,以及他人签名的插件。签名不等于沙箱,在 Windows 和 macOS 上插件仍可访问网络([指南](monitor/docs/PLUGINS_zho.md))。
- **机密**(默认关闭):GitHub 令牌存入系统钥匙串,或从 Vault、SOPS、Bitwarden 或云端机密库读取。仅用模拟服务器和开发模式的 Vault 测试过。
- **合规**(默认关闭):严格只读模式(拒绝一切对 GitHub 的写入)、网络策略、报告、保留期限、法律保全、可签名或导出的操作日志。日志本身默认开启。这不是认证([指南](monitor/docs/COMPLIANCE_zho.md))。
- **签名发布**:从 2.2.0 起更新器会校验签名。已安装的 2.1.x 在第一次升级时不会校验([UPDATE](monitor/docs/UPDATE_zho.md))。
- **新版本提示**(默认开启):绝不自行安装。

## 能节省什么

使用监视器代替手动检查 Actions 可以节省时间。这是**估算,而非实测**:监视 CI 和分诊失败所花时间的约 **85-95 %**,因此对于使用大量仓库的团队,整体生产力约提高 **15-25 %**。该估算假设:没有监视器时,有人要打开每个仓库的 Actions 标签页查看哪些是红色,并逐个阅读失败日志来查找原因;每周都会出现失败;监视和分诊约占工作时间的六分之一到三分之一(只有在这一假设下两个数字才一致)。仓库很少,或者目前没有人手动检查时,节省会小得多。

| 任务 | 没有监视器 | 使用监视器 | 估算节省 |
| --- | --- | --- | --- |
| 监视每个仓库的每个工作流 | 反复打开每个仓库的 Actions 标签页 | 一个页面和一份自动更新的警报列表 | 85-95 % |
| 判断什么才是真正的红色 | 凭肉眼比较运行(已取消和已跳过的运行会掩盖失败) | 一条规则:默认分支上每个工作流最后一次完成的运行 | 85-95 % |
| 查找失败运行的原因 | 依次打开运行、作业和日志 | 警报已指明工作流和失败,并附上对应的经验教训 | 85-95 % |
| 及时得知失败 | 事后才发现,或等别人告知 | 警报、通知以及面向 AI 工具的摘要 | 85-95 % |
| 不重复已知错误、安全、卫生和可发布版本 | 依赖记忆和人工审查 | 经验教训库和哨兵 | 未量化 |

方法、假设以及如何在自己的使用中测量: [`monitor/docs/PRODUCTIVITY_zho.md`](monitor/docs/PRODUCTIVITY_zho.md).

## 概览

| | |
|---|---|
| **版本** | **2.2.7** · [所有发布](https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases) |
| **需要** | Python 3.11+ 和 GitHub CLI（`gh auth login`）；不需要其他东西(终端视图使用可选的 `rich` 包) |
| **打开** | 仅在 `127.0.0.1` 上的页面，支持八种语言 |
| **写入 GitHub** | 哨兵从不写入;页面操作、AI 命令和批量命令需要你确认;另有少数自动功能,全部默认关闭([清单](#writes)) |
| **导出** | `ci_red.json`、Prometheus 指标和 Grafana 用 JSON（开启前全部关闭） |

<!-- glance:begin -->

**今日实测** (v2.2.7)

| | |
|---|---|
| **成熟度** | functional |
| **测试** | 7116 个测试,精确,由测试运行器统计(`python -m unittest discover -s monitor/tests`) |
| **设置** | 1366 个设置,均有帮助 |
| **语言** | 8 种(英语、西班牙语、德语、法语、意大利语、日语、中文和葡萄牙语) |
| **CI 测试平台** | ubuntu, windows,Python 3.11, 3.13 |

## 项目状态

每一行是本仓库的一个部分,指示灯表示它今天的进度:测试和 CI 能证明的、以及真正运行过的,而不是计划中的。

🟢 已完成并验证 · 🟡 可用,有已知限制 · 🟠 部分完成或尚未验证 · 🔴 未完成或不能用

| 范围 | 状态 | 含义 |
|---|---|---|
| 监视器与页面 | 🟢 | 每天在真实账户上运行;测试在 CI 的 Ubuntu 和 Windows 上运行。 |
| 哨兵(A1..A13) | 🟢 | 每天在真实账户上运行;其级别和行用固定数据测试。 |
| 通知 | 🟡 | 已针对模拟服务器测试;并非每个渠道都在真实服务上试过。 |
| AI 工具连接与 MCP | 🟡 | 信息流、状态、事件流、钩子和 MCP 工具已用真实服务器和模拟客户端测试;尚无独立用户使用过。 |
| Lite 版 | 🟡 | 已在 CI 中测试,与完整版共用通道和设置;迄今实际使用较少。 |
| GitHub App、中央面板和节省模式 | 🟠 | 新功能:已用模拟服务器和文件测试;尚未长时间对真实服务运行。 |
| 每个账户的评分 | 🟡 | 已用合成数据序列、测试数据和模拟服务器验证；尚未在真实账户上连续观察数周。 |
| Docker 镜像与服务模式 | 🟡 | 镜像在 CI 中构建并验证（非 root、只读、登录被撤销）；作为长期运行服务的时间还不长。 |
| 团队模式与多账户 | 🟡 | 已用真实进程和模拟用户验证；真实团队尚未长期使用。 |
| 存储（文件与 SQLite） | 🟡 | 已用两种存储及其间的迁移验证；已使用数月的数据库尚未经历过升级。 |
| Linux 和 macOS | 🟠 | Linux 仅在 CI 中测试;macOS 暂不在 CI 中测试;日常使用在 Windows 上。 |

<!-- glance:end -->

## 架构

<p align="center"><img src="images/architecture.svg" alt="架构" width="640"></p>

## 从这里开始：选哪个版本？

| 如果你想... | 启动 | 端口 |
|---|---|---|
| 只看什么在运行、什么失败了（**从这里开始**） | `MONITOR_LITE_GITHUB_ACTIONS` | 8766 |
| 让整个账户被替你监视：警报、发布、签名、就绪度、分析 | `MONITOR_GITHUB_ACTIONS`（含[哨兵](monitor/docs/SENTINEL_zho.md)） | 8765 |

控制台窗口的标题和第一行会说明正在运行哪一个。还拿不准？`python bin/actions_monitor.py --demo` 用虚构数据打开页面，`--doctor` 检查你的安装。[你的前五分钟](monitor/docs/FIRST_STEPS_zho.md)

## 快速开始

1. 安装 Python 3.11 或更新版本和 [GitHub CLI](https://cli.github.com/)，然后运行 `gh auth login`。
2. 下载本仓库（或最新发布的 zip），打开 `monitor` 文件夹。
3. 启动：Windows 运行 `MONITOR_GITHUB_ACTIONS.bat`，Linux 运行 `./MONITOR_GITHUB_ACTIONS.sh`，macOS 双击 `MONITOR_GITHUB_ACTIONS.command`，或在任何系统运行 `python bin/actions_monitor.py`。
4. 打开它打印的地址（`http://127.0.0.1:<端口>`）。首次启动时会根据示例创建 `actions_monitor.json`。
5. 打开 **设置**，填写你的 GitHub 账号、生态系统（按名称前缀分组的仓库）和其他内容。

> 从 1.5.0 之前的版本更新？ [`monitor/docs/MIGRATING_zho.md`](monitor/docs/MIGRATING_zho.md)

## lite 版

同一软件包里的第二个、更简单的产品:显示正在运行和失败内容的页面,没有哨兵。适合只想看自己运行情况的人。

|  | 完整版 | lite 版 |
|---|---|---|
| 启动 | `MONITOR_GITHUB_ACTIONS`(`.bat` / `.sh` / `.command`) | `MONITOR_LITE_GITHUB_ACTIONS`(同样三个) |
| 端口 | 8765 | 8766 |
| 标签页 | 现在、哨兵、图表、仓库、历史、设置 | 现在、图表、仓库、历史、简短设置 |
| 页眉 | 所有磁贴、就绪、签名 | 运行中、排队、24 小时的失败与成功、计算分钟、issue、main 上的红色、仓库、配额、连接 |
| 哨兵(警报、发布、签名队列、就绪、检查器) | 有 | 无:甚至不会被导入 |
| 分析、通知、Webhook、AI、Prometheus / Grafana 输出 | 有;分析默认开启,其余需你开启 | 无:这些路径返回 404 |
| 配置 | `actions_monitor.json` | `actions_monitor_lite.json`(首次启动时创建;其中哨兵为关闭) |
| 状态文件 | `etag_cache.json`、`analytics_history.json` 等 | 同名文件加后缀 `_lite` |

[`monitor/docs/LITE_zho.md`](monitor/docs/LITE_zho.md)

## 截图

### 页面

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_now_light.png"><img src="docs/screenshots/web_now_dark.png" alt="当前" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_menu_groups_light.png"><img src="docs/screenshots/web_menu_groups_dark.png" alt="分组菜单：监视、哨兵、团队、报告与学习" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_palette_light.png"><img src="docs/screenshots/web_palette_dark.png" alt="Ctrl+K 面板：可搜索任意标签页、仓库或操作的搜索框" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_update_notice_light.png"><img src="docs/screenshots/web_update_notice_dark.png" alt="提示新版本的窗口" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_ci_light.png"><img src="docs/screenshots/web_sentinel_ci_dark.png" alt="哨兵：CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_external_ci_light.png"><img src="docs/screenshots/web_external_ci_dark.png" alt="外部 CI 源:各自的状态以及无法读取的原因" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_collab_light.png"><img src="docs/screenshots/web_sentinel_collab_dark.png" alt="哨兵：协作" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_delivery_light.png"><img src="docs/screenshots/web_sentinel_delivery_dark.png" alt="交付哨兵：已构建但尚未交付的内容" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_supply_light.png"><img src="docs/screenshots/web_sentinel_supply_dark.png" alt="供应链哨兵：未固定的 Action 和过宽的权限" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_security_light.png"><img src="docs/screenshots/web_sentinel_security_dark.png" alt="带有发现项的安全哨兵" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_posture_light.png"><img src="docs/screenshots/web_posture_dark.png" alt="仓库和组织相对于 OWASP 与 CIS 的安全态势报告" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compliance_light.png"><img src="docs/screenshots/web_compliance_dark.png" alt="本安装的合规报告:每一行标明已检查或仅声明" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_collaboration_light.png"><img src="docs/screenshots/web_collaboration_dark.png" alt="协作视图：等待人处理的事项以及可以采取的操作" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_roles_groups_light.png"><img src="docs/screenshots/web_roles_groups_dark.png" alt="按工作流角色和分组查看机群" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_traffic_light.png"><img src="docs/screenshots/web_traffic_dark.png" alt="下载与流量：每个仓库三十天的下载、访问和克隆" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_follow_light.png"><img src="docs/screenshots/web_follow_dark.png" alt="实时视图：正在运行的工作流运行，按作业和步骤逐项显示，并带有计时器" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_screen_group.png" alt="单个分组的大屏" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_proposals_light.png"><img src="docs/screenshots/web_proposals_dark.png" alt="由人来决定的 AI 建议" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_assistant_chat_light.png"><img src="docs/screenshots/web_assistant_chat_dark.png" alt="与 AI 聊天：只读工具及其读取的来源" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_extensions_light.png"><img src="docs/screenshots/web_extensions_dark.png" alt="扩展：运行什么、拥有哪些权限、哪些部分被隔离" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_trend_light.png"><img src="docs/screenshots/web_sentinel_trend_dark.png" alt="每日趋势：每项数据一条线" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_fleet_light.png"><img src="docs/screenshots/web_fleet_dark.png" alt="车队：所有仓库一览" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_reports_light.png"><img src="docs/screenshots/web_reports_dark.png" alt="报告" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_report_dialog_light.png"><img src="docs/screenshots/web_report_dialog_dark.png" alt="保存标签页的报告：TXT、PDF 或 JSON，使用浏览器的“另存为”窗口" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_theme_midnight.png" alt="整个页面使用另一个主题（Midnight）" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_1080p.png" alt="墙面屏幕：总览" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_now_1080p.png" alt="墙面屏幕：此刻" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_sentinels_1080p.png" alt="墙面屏幕：哨兵" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_rotate.png" alt="在三个屏幕之间自动轮换的墙面屏幕" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_midnight.png" alt="带有组织标志和独立主题的墙面屏幕" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_alerts_light.png"><img src="docs/screenshots/web_alerts_dark.png" alt="警报：所有哨兵合在一个列表，带本地静音" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_light.png"><img src="docs/screenshots/web_sentinel_dark.png" alt="哨兵" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_queue_light.png"><img src="docs/screenshots/web_sentinel_queue_dark.png" alt="签名队列（最紧急的在前）" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_analytics_light.png"><img src="docs/screenshots/web_sentinel_analytics_dark.png" alt="A12 · 分析:时长、排队时间、步骤与不稳定的工作流" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_saved_light.png"><img src="docs/screenshots/web_sentinel_saved_dark.png" alt="节省的时间：按任务估算的每周分钟数，位于 CI 哨兵的分析中" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_charts_light.png"><img src="docs/screenshots/web_charts_dark.png" alt="图表" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compare_light.png"><img src="docs/screenshots/web_compare_dark.png" alt="比较时间段：本时间段与上一时间段" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_repositories_light.png"><img src="docs/screenshots/web_repositories_dark.png" alt="仓库" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_team_light.png"><img src="docs/screenshots/web_team_dark.png" alt="团队：仓库健康状况排名" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_history_light.png"><img src="docs/screenshots/web_history_dark.png" alt="历史" width="92%"></picture></p>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_about_light.png"><img src="docs/screenshots/web_about_dark.png" alt="关于" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_updater.png" alt="更新器：所有已发布的版本，可切换到其中任何一个" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_updates_light.png"><img src="docs/screenshots/web_updates_dark.png" alt="系统菜单中的更新：已安装和可用的版本" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_help_light.png"><img src="docs/screenshots/web_help_dark.png" alt="帮助，可搜索且可离线使用" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_basic_light.png"><img src="docs/screenshots/web_settings_basic_dark.png" alt="设置 · 基本：套餐、配额与发现" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_now_light.png"><img src="docs/screenshots/web_network_now_dark.png" alt="网络模式:持久的红色横幅" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_notices_light.png"><img src="docs/screenshots/web_network_notices_dark.png" alt="底部栏：最重要的提示和显示全部提示的窗口" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_settings_light.png"><img src="docs/screenshots/web_network_settings_dark.png" alt="设置 · 网络模式的警告和 HTTPS 代理名称" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_all_light.png"><img src="docs/screenshots/web_accounts_all_dark.png" alt="所有账户：每个账户一张卡片" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_one_light.png"><img src="docs/screenshots/web_accounts_one_dark.png" alt="带切换器的单个账户页面" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_live_light.png"><img src="docs/screenshots/web_accounts_live_dark.png" alt="实时视图：webhook 接收器和工作模式" width="92%"></picture></p>

<details><summary><b>设置(逐个子标签页)</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_interface_light.png"><img src="docs/screenshots/web_settings_interface_dark.png" alt="设置 · 此浏览器" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_general_light.png"><img src="docs/screenshots/web_settings_general_dark.png" alt="设置 · 常规" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_polling_light.png"><img src="docs/screenshots/web_settings_polling_dark.png" alt="设置 · 刷新与限制" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_cache_light.png"><img src="docs/screenshots/web_settings_cache_dark.png" alt="设置 · 读取与缓存" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_quota_light.png"><img src="docs/screenshots/web_settings_quota_dark.png" alt="设置 · 配额" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_sentinel_light.png"><img src="docs/screenshots/web_settings_sentinel_dark.png" alt="设置 · 哨兵" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_surface_light.png"><img src="docs/screenshots/web_settings_surface_dark.png" alt="设置 · 表面检查(A10)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_readiness_light.png"><img src="docs/screenshots/web_settings_readiness_dark.png" alt="设置 · 就绪度(A11)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_paths_light.png"><img src="docs/screenshots/web_settings_paths_dark.png" alt="设置 · 文件夹与文件" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_outputs_light.png"><img src="docs/screenshots/web_settings_outputs_dark.png" alt="设置 · 供其他工具使用的输出" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_ai_light.png"><img src="docs/screenshots/web_settings_ai_dark.png" alt="设置 · 哨兵使用的外部 AI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_webhook_light.png"><img src="docs/screenshots/web_settings_webhook_dark.png" alt="设置 · 入站 Webhook" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_notify_light.png"><img src="docs/screenshots/web_settings_notify_dark.png" alt="设置 · 通知" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_analytics_light.png"><img src="docs/screenshots/web_settings_analytics_dark.png" alt="设置 · 分析" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_lint_light.png"><img src="docs/screenshots/web_settings_lint_dark.png" alt="设置 · 工作流检查器" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_console_light.png"><img src="docs/screenshots/web_settings_console_dark.png" alt="设置 · 终端视图" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_advanced_light.png"><img src="docs/screenshots/web_settings_advanced_dark.png" alt="设置 · 高级(可选)" width="92%"></picture></p>

</details>

<details><summary><b>控制台工具</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_read_report_light.png"><img src="docs/screenshots/console_read_report_dark.png" alt="read_report.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_migrate_state_light.png"><img src="docs/screenshots/console_migrate_state_dark.png" alt="migrate_state.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_plan_light.png"><img src="docs/screenshots/console_plan_dark.png" alt="gha_dispatch_all.py plan" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_lint_light.png"><img src="docs/screenshots/console_lint_dark.png" alt="lint_workflows.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_tui_light.png"><img src="docs/screenshots/console_tui_dark.png" alt="tui.py" width="92%"></picture></p>

</details>

<details><summary><b>lite 版</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_now_light.png"><img src="docs/screenshots/web_lite_now_dark.png" alt="lite · 当前" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_charts_light.png"><img src="docs/screenshots/web_lite_charts_dark.png" alt="lite · 图表" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_history_light.png"><img src="docs/screenshots/web_lite_history_dark.png" alt="lite · 历史" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_settings_light.png"><img src="docs/screenshots/web_lite_settings_dark.png" alt="lite · 设置" width="92%"></picture></p>

</details>

每张图片都会跟随你 GitHub 页面的浅色或深色主题。

*演示数据：图片中的仓库和名称均为虚构。*

## 设置

所有设置都在 `actions_monitor.json`(由 `monitor/assets/examples/actions_monitor.example.json` 生成)。**设置**标签页只修改固定清单中的键,经过校验,每次保存前先备份;令牌和机密从不显示,也不写入该文件。生态系统、构建目标和批量配置是由你指定的独立文件(`ecosystems_file`、`targets_file`、`profiles_file`),附带中性的 `*.example.json` 模板。完整参考:[`monitor/docs/SETTINGS_zho.md`](monitor/docs/SETTINGS_zho.md)。

## 面向 Grafana 和仪表板的输出

默认全部关闭，仅限本地（`127.0.0.1`），无需额外令牌。在设置中启用后可使用 `/metrics`（Prometheus 格式）、`/api/outputs/grafana.json` 和 `/api/outputs/dashboard.json`，并在 [`monitor/docs/grafana`](monitor/docs/grafana) 提供可导入的 Grafana 仪表板。详情：[`monitor/docs/OUTPUTS_zho.md`](monitor/docs/OUTPUTS_zho.md)。`ci_red.json` 的格式：[`monitor/docs/CI_RED_SCHEMA_zho.md`](monitor/docs/CI_RED_SCHEMA_zho.md)。

## 安全

- 默认**仅限本机**:监听 `127.0.0.1`,拒绝其他 `Host` 或 `Origin`。网络模式(默认关闭)每个请求都要访问令牌;不加 TLS 时是明文 HTTP,切勿暴露到互联网。
- 默认**不保存令牌**:使用你自己的 `gh`。让监视器保存令牌是可选功能,默认关闭。
- **写入 GitHub**:仅限[哪些功能会写入 GitHub](#writes)所列情形。严格只读模式会全部拒绝。
- **团队模式**(默认关闭):登录、角色、锁定和访问审计([DEPLOYMENT](monitor/docs/DEPLOYMENT_zho.md)、[ACCOUNTS](monitor/docs/ACCOUNTS_zho.md))。
- **局限**:他人的插件等同于你信任的程序;脱敏无法识别所有机密;没有静态数据加密。

## 测试

不需要网络，也不需要额外的包：

```
python -m unittest discover -s monitor/tests
```

## 仓库结构

<p align="center"><img src="images/repository-structure.svg" alt="仓库结构" width="100%"></p>

```
TOOLS-GITHUB-ACTIONS-MONITOR/
├── monitor/                            程序本体
├── docs/                               架构、截图、路线图
├── tools/                              图片、指南与演示
├── deploy/                             镜像、Compose、systemd
├── images/                             横幅图和图片
├── .github/                            CI 和议题表单
├── CHANGELOG.md                        各版本变更
├── LICENSE NOTICE AUTHORS              许可证和作者
├── CONTRIBUTING.md SECURITY.md         参与方式、报告
├── SUPPORT.md CODE_OF_CONDUCT.md       支持和行为准则
└── monitor/
    ├── MONITOR_GITHUB_ACTIONS.*        启动脚本(双击)
    ├── MONITOR_LITE_GITHUB_ACTIONS.*   lite 版(无哨兵)
    ├── BATCH_GITHUB_ACTIONS.*          批量构建菜单
    ├── src/                            可导入的包
    ├── assets/                         示例、网页、语言
    ├── bin/                            简短命令(read_report、monitor_cli 等)
    ├── tests/                          离线测试
    ├── docs/                           指南、快速入门、模式、Grafana
    ├── skills/                         面向 AI 的两份技能包
    └── tools/                          发布与迁移脚本
```

## 文档

- [`monitor/docs/SETTINGS_zho.md`](monitor/docs/SETTINGS_zho.md): 所有设置
- [`monitor/docs/OUTPUTS_zho.md`](monitor/docs/OUTPUTS_zho.md): 指标、Grafana 和导出
- [`monitor/docs/CI_RED_SCHEMA_zho.md`](monitor/docs/CI_RED_SCHEMA_zho.md): ci_red.json 的格式
- [`monitor/docs/CI_RED_BRIDGE_zho.md`](monitor/docs/CI_RED_BRIDGE_zho.md): 把 ci_red.json 带到仪表板
- [`monitor/docs/WEBHOOK_zho.md`](monitor/docs/WEBHOOK_zho.md): 入站 Webhook
- [`monitor/docs/CHATOPS_zho.md`](monitor/docs/CHATOPS_zho.md): Slack 和 Discord 的只读聊天命令
- [`monitor/docs/SOUNDS_zho.md`](monitor/docs/SOUNDS_zho.md): 每种事件一种声音
- [`monitor/docs/UPDATE_zho.md`](monitor/docs/UPDATE_zho.md): 更新器：切换到其他版本并迁移配置
- [`monitor/docs/OPS_zho.md`](monitor/docs/OPS_zho.md): 运维安装：完整备份、恢复、计划备份、按需清理、doctor 及其退出码、systemd 与 Docker 设备化部署
- [`monitor/docs/LITE_zho.md`](monitor/docs/LITE_zho.md): lite 版
- [`monitor/docs/COMPLETE_INDIVIDUAL_zho.md`](monitor/docs/COMPLETE_INDIVIDUAL_zho.md): 面向个人的完整版
- [`monitor/docs/COMPLETE_SERVICE_zho.md`](monitor/docs/COMPLETE_SERVICE_zho.md): 作为服务运行的完整版
- [`monitor/docs/COMPLETE_TEAM_zho.md`](monitor/docs/COMPLETE_TEAM_zho.md): 面向团队的完整版
- [`monitor/docs/API_zho.md`](monitor/docs/API_zho.md): 面向客户端的 API
- [`monitor/docs/API_V1_zho.md`](monitor/docs/API_V1_zho.md): 只读 API v1 分步指南
- [`monitor/docs/ASSISTANT_zho.md`](monitor/docs/ASSISTANT_zho.md): 助手：向您的 AI 提出的只读固定问题
- [`monitor/docs/NOTIFICATIONS_zho.md`](monitor/docs/NOTIFICATIONS_zho.md): 通知与适配器约定

- [`monitor/docs/SKILLS_zho.md`](monitor/docs/SKILLS_zho.md): 面向 AI 的两个技能、它们的构成与安装方法
- [`monitor/docs/SCREENS_zho.md`](monitor/docs/SCREENS_zho.md): 尺寸、方向和多块屏幕
- [`monitor/docs/LESSONS_zho.md`](monitor/docs/LESSONS_zho.md): 失败记录、经验库和推送前的简报
- [`monitor/docs/AI_zho.md`](monitor/docs/AI_zho.md): AI 助手:提供方、安全与操作
- [`monitor/docs/ANALYTICS_zho.md`](monitor/docs/ANALYTICS_zho.md): 分析、条件读取与连接丢失
- [`monitor/docs/CONSOLE_TOOLS_zho.md`](monitor/docs/CONSOLE_TOOLS_zho.md): 工作流检查器与终端视图
- [`monitor/docs/DEPLOYMENT_zho.md`](monitor/docs/DEPLOYMENT_zho.md): 作为服务运行（官方镜像、Compose、systemd）、反向代理之后、GitHub 撤销登录时、权限
- [`monitor/docs/LAYOUT_zho.md`](monitor/docs/LAYOUT_zho.md): 监视器的文件夹、从 1.8.1 的迁移以及给 AI 的地图
- [`monitor/docs/QUICKSTART_zh.txt`](monitor/docs/QUICKSTART_zh.txt): 入门步骤（八种语言）
- [`monitor/docs/FIRST_STEPS_zho.md`](monitor/docs/FIRST_STEPS_zho.md)：你的前五分钟
- [`monitor/docs/SENTINEL_zho.md`](monitor/docs/SENTINEL_zho.md)：哨兵及其检查 A1-A13
- [`monitor/docs/COLLAB_zho.md`](monitor/docs/COLLAB_zho.md)：Collab 哨兵、警报标签页与静音
- [`monitor/docs/SENTINEL_SECURITY_zho.md`](monitor/docs/SENTINEL_SECURITY_zho.md): 安全哨兵：Dependabot、代码扫描、密钥、分支保护、工作流权限和 CODEOWNERS，以及它无法检查的内容
- [`monitor/docs/SENTINEL_SUPPLY_zho.md`](monitor/docs/SENTINEL_SUPPLY_zho.md): 供应链哨兵：未固定的 Action、移动分支、过宽或缺失的工作流权限、带检出的 pull_request_target，以及它无法读取的内容
- [`monitor/docs/SENTINEL_DELIVERY_zho.md`](monitor/docs/SENTINEL_DELIVERY_zho.md): 交付哨兵：未发布的条目、没有发布的标签、没有说明或文件的发布、不一致的版本、落后于共享契约的固定，以及无法读取的内容
- [`monitor/docs/AUDIT_LOG_zho.md`](monitor/docs/AUDIT_LOG_zho.md): 操作日志：谁修改了什么、哈希链、谁能读取以及设置
- [`monitor/docs/HEALTH_zho.md`](monitor/docs/HEALTH_zho.md): 仓库与团队的健康状况：组成、团队标签页、深度链接和 API
- [`monitor/docs/REPORT_SCHEDULE_zho.md`](monitor/docs/REPORT_SCHEDULE_zho.md): 定时报告：评分、变化、需要人处理的仓库和未处理的警报，以 HTML 和 Markdown 呈现，以及计划和文件
- [`monitor/docs/CLI_zho.md`](monitor/docs/CLI_zho.md)：作为监视器客户端的命令行
- [`monitor/docs/CLI_OPERATOR_zho.md`](monitor/docs/CLI_OPERATOR_zho.md)：面向运维人员的命令行：格式、watch、completions 和退出码
- [`monitor/docs/KIOSK_zho.md`](monitor/docs/KIOSK_zho.md)：电视或墙面上的监控器
- [`monitor/docs/ACCOUNTS_zho.md`](monitor/docs/ACCOUNTS_zho.md)：多个账户，每个账户一个进程
- [`monitor/docs/QUOTAS_zho.md`](monitor/docs/QUOTAS_zho.md)：GitHub 的配额与套餐
- [`monitor/docs/MODES_zho.md`](monitor/docs/MODES_zho.md)：工作模式：普通、快速和极速
- [`monitor/docs/EXTERNAL_CI_zho.md`](monitor/docs/EXTERNAL_CI_zho.md): 外部 CI 来源(只读):Buildbot、GitLab CI、Jenkins、Azure Pipelines
- [`monitor/docs/PLUGINS_zho.md`](monitor/docs/PLUGINS_zho.md): 插件（默认关闭）、软件包、隔离以及从密钥存储读取令牌
- [`monitor/docs/POSTURE_zho.md`](monitor/docs/POSTURE_zho.md): 仓库与组织的安全态势(只读)
- [`monitor/docs/COMPLIANCE_zho.md`](monitor/docs/COMPLIANCE_zho.md): 合规: 严格只读、网络策略、报告、保留与法律保留、签名并导出的操作日志
- [`monitor/docs/TRAFFIC_zho.md`](monitor/docs/TRAFFIC_zho.md): 下载与流量
- [`monitor/docs/FOLLOW_zho.md`](monitor/docs/FOLLOW_zho.md): 实时跟踪进行中的运行
- [`monitor/docs/ECOSYSTEM_TOOLS_zho.md`](monitor/docs/ECOSYSTEM_TOOLS_zho.md): 监控器周边工具及其支持程度
- [`monitor/docs/EDITIONS_zho.md`](monitor/docs/EDITIONS_zho.md): 完整版与 Lite: 各版型包含什么
- [`monitor/docs/COLLABORATION_zho.md`](monitor/docs/COLLABORATION_zho.md): 协作视图与可选的 GitHub 操作
- [`monitor/docs/FLEET_APIS_zho.md`](monitor/docs/FLEET_APIS_zho.md): 按角色与分组查看机群、CCTray 与安全 API、报告摘要值、演示站点
- [`monitor/docs/AI_CONNECTION_zho.md`](monitor/docs/AI_CONNECTION_zho.md): 连接 AI 工具:监视器说的一切,以信号形式出现在简报、端点、MCP 工具和钩子中
- [`monitor/docs/AI_SETUP_PROMPT_zho.md`](monitor/docs/AI_SETUP_PROMPT_zho.md): 用 AI 设置监视器:粘贴到你的 AI 助手中,它会安装监视器、询问你的需求并写好配置的提示词
- [`monitor/docs/QUOTA_zho.md`](monitor/docs/QUOTA_zho.md): 更多配额,更少消耗:节省模式、中央面板、GitHub App 以及如何共享配额
- [`monitor/docs/EXTRAS_zho.md`](monitor/docs/EXTRAS_zho.md): 可选附加功能：失败步骤的日志和 GitHub App 的只读令牌
- [`monitor/docs/SCORE_zho.md`](monitor/docs/SCORE_zho.md): 账户评分：各部分、状态、API、页眉中的标签、告警和设置
- [`monitor/docs/COMPARE_zho.md`](monitor/docs/COMPARE_zho.md): 对比时段：当前时段与上一时段、数值、日历过滤器、无数值的状态、API、命令和设置
- [`monitor/docs/STORAGE_zho.md`](monitor/docs/STORAGE_zho.md): 存储与保留：文件或 SQLite、备份、迁移以及保留的内容
- [`monitor/docs/ADVANCED_zho.md`](monitor/docs/ADVANCED_zho.md): 高级功能（默认全部关闭）
- [`monitor/docs/AI_ALERTS_zho.md`](monitor/docs/AI_ALERTS_zho.md): 给 AI 的警报：事件流、简报、钩子和数据流
- [`monitor/docs/AUDIT_PACKAGE_zho.md`](monitor/docs/AUDIT_PACKAGE_zho.md): 审计员资料包
- [`monitor/docs/LARGE_ACCOUNTS_zho.md`](monitor/docs/LARGE_ACCOUNTS_zho.md): 大型账户：数百个仓库
- [`monitor/docs/ORGANIZATIONS_zho.md`](monitor/docs/ORGANIZATIONS_zho.md): 组织与大型账号
- [`monitor/docs/PRODUCTIVITY_zho.md`](monitor/docs/PRODUCTIVITY_zho.md): 监视器能节省什么:一项估算、它的假设以及如何测量

## 参与贡献

请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。用议题表单报告缺陷和想法；安全问题请按 [SECURITY.md](SECURITY.md) 中的说明报告。

## 作者

作者：**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 许可证

代码采用 GPL-3.0-or-later；文档采用 CC BY-SA 4.0。参见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
