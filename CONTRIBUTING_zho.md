# 为 GitHub Actions Monitor 做贡献

## 技术栈
- **语言**:Python 3.11 或更高;核心不需要任何包(终端视图 `bin/tui.py` 使用可选的 Rich,缺少时测试会跳过依赖它的部分)。
- **界面**:在 `127.0.0.1` 提供的本地网页(`monitor/assets/static/actions_monitor.html`),外加命令行工具。
- **数据源**:官方 GitHub 命令行客户端 `gh`(默认只读调用)。

## 准则
1. **先写测试**:提交 pull request 前 `python -m unittest discover -s monitor/tests` 必须通过。离线运行:测试从不调用 GitHub。要手动试用真实服务,请使用 `python tools/manual_check_live.py`。
2. **八种语言**:用户能读到的每段文字都在 `monitor/assets/locales/<lang>.json` 中(en、es、de、fr、it、ja、zh、pt=欧洲葡萄牙语)。新键要加入全部八个文件,测试会检查它们键相同。
3. **不留秘密**:默认监视器不保存令牌(向 `gh` 索取);唯一的可选令牌只存放在系统安全存储(`secretstore.py`)中。不要添加在其他地方读取、打印、记录或写入凭据的代码,也不要提交真实的 `actions_monitor.json`。
4. **默认安全**:任何写入 GitHub、运行程序、开放网络端口或向外发送数据的功能,默认关闭,在设置 > 高级中有自己的开关,要求自己的确认,并且除非开启网络模式否则只监听 `127.0.0.1`。此类功能须附带测试,证明没有开关、没有确认、没有令牌时会拒绝,且不会向日志泄露任何内容。
5. **小步前进**:每个 pull request 一项更改,并在 `CHANGELOG.md` 加上对应的一行。
6. **图片**:编辑 `docs/architecture.json` 或 `docs/structure.json`,再运行 `python tools/make_architecture.py` / `python tools/make_structure.py`;不要手工编辑 SVG。
7. **八种语言的更新日志**:`monitor/CHANGELOG.md` 的每条新条目都要在 `monitor/docs/CHANGELOG_<spa|deu|fra|ita|jpn|zho|por>.md` 中提供翻译(版本和章节相同;尚未翻译的条目在已翻译的提示下保留英文原文)。任何翻译缺少某个版本时,`python tools/make_help_index.py --check` 和发布检查都会失败。
8. **每个版本都要复查全部帮助**：发布前（在该版本的发布拉取请求中）阅读所有帮助主题 - 仓库的 README 及其翻译（概览、功能、项目状态、测试、仓库结构、文档、安全）、`monitor/docs/` 中的每份指南、快速入门以及软件包的 README - 并在八种语言中修正任何已经过时的数字、版本、命令、路径、图片或功能列表。帮助的生成器和测试（`tools/make_glance.py`、`tools/make_help_index.py`、`tools/make_screenshots.py`、`monitor/tests/test_190_help_current.py`）只能发现其中一部分。
9. **测试数量以运行器的计数为准**:八份 README 的徽章和 Tests 行写的是 `pytest --collect-only` 收集到的数量(标注“精确”;源码统计只是备用,会标注“近似”)。增加或删除测试后,先运行 `python tools/count_tests.py record`,再运行 `python tools/make_glance.py`;CI 的 workflow `count-tests.yml` 会在 GitHub 上测量同一个数字,当文档或 `docs/test_counts.json` 的数字不同时失败。

## 每次发布后刷新状态看板

`.github/workflows/dashboard-dispatch.yml` 在 `CI` 工作流于 `main` 上变绿后运行(仅 push 事件)。如果维护者定义了可选的仓库密钥 `ECOSYSTEM_DASHBOARD_DISPATCH_TOKEN`,它会请求一个看板仓库刷新其版本表;没有该密钥时静默退出,没有任何权限,也从不更改或拖慢 CI。每次发布时 `electro-hobby-3d.project.json` 中的版本必须等于 `tool_version.py`;有测试检查。

- 帮助检查清单:每个新设置的设置帮助(`cfg.h.<键>`)、所改标签页的帮助、`monitor/docs/` 中的指南、八种语言、帮助索引(`python tools/make_help_index.py`)和更新日志。

## 守护流程的 CI 检查

- **断网测试**：`sh tools/run_offline_tests.sh discover -s monitor/tests` 在只有回环接口的网络命名空间中运行整个测试套件。需要互联网的测试会在这里失败。
- **依赖审计**：`python tools/audit_dependencies.py` 对 CI 安装的包运行 `pip-audit`。`.github/audit-suppressions.json` 中的抑制项需要 `id`、`reason` 和 `expires`（最长 180 天后）；过期的会失败，已无用的（漏洞不再出现）也会失败。
- **外部来源冒烟测试**：每周运行的工作流 `sources-smoke.yml` 用 `tools/smoke_sources.py` 访问真实的状态页、安全公告、REST API 描述和最新发布，任何一个改变格式都会失败。
- **限制**：`tools/limits_check.py` 在一个处理器、512 MB 的容器中用 120 个工作流的账户运行监视器。
- **发布顺序**：先把 GitHub 发布创建为草稿并推送标签 `vX.Y.Z`；`release-image.yml` 构建并发布镜像，只有当两个平台都能按标签响应时才发布草稿。 发布工具先把发布创建为草稿，上传 `github_actions_monitor.zip`、`SHA256SUMS` 和 `monitor_updater.py`，确认齐全后才公开（不可变发布之后不再接受文件）；镜像优先时则推送标签，由 `release-image.yml` 公开草稿。

## 使用 AI 助手时

用 AI 助手写的改动遵循同样的规则，提交人对其负责：逐行阅读、运行测试，绝不要把令牌、含私有名称的日志或 `actions_monitor.json` 的内容粘贴给助手。随监视器发布的两个技能（供与运行中的监视器对话的工具使用的 `monitor/skills/external/SKILL.md`，以及供内置 AI 使用的 `monitor/skills/internal/SKILL.md`）是产品的一部分：新增设置、路由或命令时要更新它们（`python tools/make_skill_refs.py`）。产品的用途以及绝不能做的事见 `PRODUCT_zho.md`。

## macOS：隔离标记

这些文件没有用 Apple 证书签名。用浏览器下载的 zip 带有隔离标记，macOS 可能拒绝打开 `.command` 启动脚本。请先校验发布版本（见 `monitor/docs/UPDATE_zho.md`），再从解压后的文件夹中移除该标记。目前没有在 macOS 上测试。

```sh
xattr -dr com.apple.quarantine /path/to/github_actions_monitor
```
