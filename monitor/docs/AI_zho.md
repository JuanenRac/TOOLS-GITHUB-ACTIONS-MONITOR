<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](AI.md) | [🇪🇸 Español](AI_spa.md) | [🇫🇷 Français](AI_fra.md) | [🇮🇹 Italiano](AI_ita.md) | [🇩🇪 Deutsch](AI_deu.md) | **🇨🇳 简体中文** | [🇯🇵 日本語](AI_jpn.md) | [🇵🇹 Português](AI_por.md)

# 哨兵的 AI 助手

可选功能,**默认关闭**。语言模型可以总结每日报告、对警报分类、解释失败的运行、起草发布说明,并回答关于某个仓库的问题。它写的所有内容都会显示为未经验证的建议。

## 提供方

- `ollama`:本机上的模型(仅限 `127.0.0.1`;没有任何内容离开本机)。
- `openai-compatible`:任何提供 OpenAI 风格聊天端点的服务。也适用于 Gemini(其 OpenAI 兼容端点)和 OpenAI 本身:设置 `base_url`、`model` 以及保存密钥的变量名称。
- `anthropic`:Anthropic 的 Messages API(`https://api.anthropic.com`,请求头 `x-api-key` 和 `anthropic-version`)。模型由你选择,没有内置的。
- `copilot`:使用你自己的 GitHub 登录运行 `gh copilot`(监视器中没有密钥),只返回文本且不使用工具。它会消耗你 Copilot 套餐的高级请求。请手动运行一次 `gh copilot` 以安装该 CLI。
- 密钥从不保存:你设置的是环境变量的名称。三个远程提供方会把你仓库的数据发送给第三方。


## 栏中的 AI 图标

右上角的栏显示两个图标:芯片是监视器内置的 AI,波形是读取监视器的外部 AI 工具。徽标不依赖颜色来表示状态:对勾表示启用,斜线(并配虚线图形)表示未启用,三角形表示出错(已配置内置 AI,但它没有响应)。将指针悬停可看到确切状态;单击图标,或在其获得焦点时按 Enter 或空格键,即可打开设置中 AI 部分里各自对应的分组(芯片通往提供商和模型,波形通往外部 AI 工具读取的订阅源;该分组会滚动到视野内、短暂闪烁,其第一个控件获得焦点)。

## 它能看到什么

- 所有输入都会被清理:去除控制字符、按模式遮盖密钥、限制长度、把内容放在随机分隔符之间并声明为不可信数据。回答会被截断,其中的链接会被失效处理。
- 同一个清理器(令牌、密钥、地址中的凭据、电子邮件地址、IP 地址、你的主目录)同时服务于这个助手、面向 AI 的信息流、各端点和钩子。它按模式工作:能降低风险,但不是保证。对提供方的调用从不跟随重定向(否则密钥会被送到另一个地址),也不使用环境中的代理变量:本机上的服务器直接调用,远程服务器只有在设置了 `network.use_proxy` 时才经代理。
- 在设置标签页中你可以选择它可分析的事件类型(`build`、`codeql`、`report`)、它可查看的仓库(留空=监视器监视的仓库)、回答语言、每日调用上限和大小上限。按钮可测试连接,页面显示今天的调用次数。


## 提出并执行操作

- 第 3 级(`ai.actions.enabled`):回答中的命令只有匹配封闭列表才会保留:`gh run rerun N --failed`、`gh run rerun N`、`gh issue close N` 和 `act -W 文件 -j 作业`(最后一个只显示)。显示的命令由已检查的部分重新组装,绝不从模型文本复制;仓库以及运行或 issue 编号必须是监视器已在监视的。
- 第 4 级(`ai.actions.execute`,独立开关,默认关闭):每个建议都有确认按钮;对话框显示完整命令,在你接受之前不会运行任何内容。它使用你自己的 `gh` 登录且不经过 shell,每小时最多 `ai.actions.max_per_hour` 次,每次尝试都记入页面显示的本地日志,连续失败两次后操作会锁定,直到你解锁。
- 刻意不在列表中的:删除分支、关闭或合并拉取请求、任何与密钥或设置有关的操作。

## 提供方的模型

模型名称是自由文本，但监视器可以从提供方读取模型列表并据此检查名称。模型和版本经常变化，因此监视器不附带任何模型列表：预设中的示例可能已经过时。

- **列表。** 设置，“外部 AI”选项卡，“模型与各模型数据”区块：“加载提供方的模型”通过一次只读请求读取列表（OpenAI 风格服务器的 `/models`、Anthropic API 的对应列表、Ollama 的 `/api/tags`）。密钥放在请求头中，从其环境变量读取，绝不保存。可在列表中搜索，并用“使用此模型”选择。列表会被保存，并受 `ai.catalog.ttl_minutes` 和 `ai.catalog.max_requests_per_day` 限制。开启 `ai.catalog.enabled`（默认关闭）后，监视器还会在已配置的模型不再出现在列表中（已下线或改名）时发出警告；关闭时只有你主动触发才会读取。
- **各模型数据。** 上下文窗口、每百万令牌的输入与输出价格以及是否支持工具，仅用提供方返回的内容填写；未给出的保持“未知”（绝不编造数字）。你可以填写自己的值，你的值优先。开启 `ai.catalog.fit_context`（默认关闭）后，在已知上下文窗口时会按其调整输入上限。
- **测试模型。** “测试此模型”或 `monitor_cli.py ai test --provider 名称 --model 名称` 会就一个合成的故障（绝不使用你仓库的数据）询问模型，并显示延迟、令牌数、估算成本和示例回答。它计为每日上限中的一次调用，结果（“已测试”及本地日期）保存在表中。
- **命令。** `monitor_cli.py ai models [--refresh]` 显示模型与数据；`ai doctor` 说明 AI 为何没有响应（密钥变量未设置、模型未知、配额、网络），并且绝不输出密钥。
- **路由。** `GET /api/ai/models`（已保存的列表、检查和表；只读），以及仅限本机的 `POST /api/ai/models/refresh`、`POST /api/ai/models/test`、`POST /api/ai/models/data` 和 `POST /api/ai/doctor`。

## 兼容的 AI

监视器已支持其协议的托管服务和本地服务器(`openai-compatible`、`anthropic` 或 `ollama`)。该列表是中立的表格,而非推荐:默认均未启用,密钥始终从您指定名称的环境变量中读取(绝不写入设置、日志、报告或 API),预设只填入地址、该变量的名称和一个示例模型(可编辑;不会下载任何内容,也不附带模型权重)。在 AI 设置中选择预设,按填入按钮,检查并保存,再按“测试连接”。该列表是数据(`ai_presets.json`),以只读方式通过 `GET /api/ai/presets` 提供。

| 名称 | 类型 | 提供方 | 地址 | 密钥变量 | 示例模型 | 隐私 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OpenAI | 托管 | `openai-compatible` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `gpt-4o-mini`, `gpt-4.1-mini` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| Anthropic | 托管 | `anthropic` | `默认地址` | `ANTHROPIC_API_KEY` | — | 通过互联网发送 | 协议兼容,尚未用本工具测试 |
| Google Gemini | 托管 | `openai-compatible` | `https://generativelanguage.googleapis.com/v1beta/openai` | `GEMINI_API_KEY` | `gemini-2.5-flash` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| xAI Grok | 托管 | `openai-compatible` | `https://api.x.ai/v1` | `XAI_API_KEY` | `grok-4.7` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| Mistral | 托管 | `openai-compatible` | `https://api.mistral.ai/v1` | `MISTRAL_API_KEY` | `mistral-small-latest` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| DeepSeek | 托管 | `openai-compatible` | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-flash` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| Groq | 托管 | `openai-compatible` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| OpenRouter | 托管 | `openai-compatible` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| Together AI | 托管 | `openai-compatible` | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| Fireworks AI | 托管 | `openai-compatible` | `https://api.fireworks.ai/inference/v1` | `FIREWORKS_API_KEY` | `accounts/fireworks/models/llama-v3p1-8b-instruct` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| Perplexity | 托管 | `openai-compatible` | `https://api.perplexity.ai` | `PERPLEXITY_API_KEY` | `sonar` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| Cohere | 托管 | `openai-compatible` | `https://api.cohere.ai/compatibility/v1` | `COHERE_API_KEY` | `command-a-03-2025` | 通过互联网发送 | 地址取自公开文档;协议兼容,尚未用本工具测试 |
| Ollama | 本地 | `ollama` | `http://127.0.0.1:11434` | 无(本地服务器) | `llama3.2`, `mistral`, `qwen2.5`, `deepseek-r1` | 保留在本机 | 协议兼容,尚未用本工具测试 |
| LM Studio | 本地 | `openai-compatible` | `http://127.0.0.1:1234/v1` | 无(本地服务器) | `llama-3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it`, `phi-4` | 保留在本机 | 协议兼容,尚未用本工具测试 |
| llama.cpp server | 本地 | `openai-compatible` | `http://127.0.0.1:8080/v1` | 无(本地服务器) | `llama-3.2-3b-instruct`, `mistral-7b-instruct`, `qwen2.5-7b-instruct` | 保留在本机 | 协议兼容,尚未用本工具测试 |
| vLLM | 本地 | `openai-compatible` | `http://127.0.0.1:8000/v1` | 无(本地服务器) | `meta-llama/Llama-3.2-3B-Instruct`, `Qwen/Qwen2.5-7B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.3` | 保留在本机 | 协议兼容,尚未用本工具测试 |
| LocalAI | 本地 | `openai-compatible` | `http://127.0.0.1:8081/v1` | 无(本地服务器) | `llama-3.2-3b-instruct`, `mixtral-8x7b-instruct`, `phi-4` | 保留在本机 | 协议兼容,尚未用本工具测试 |
| Jan | 本地 | `openai-compatible` | `http://127.0.0.1:1337/v1` | 无(本地服务器) | `llama3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it` | 保留在本机 | 协议兼容,尚未用本工具测试 |

## 答案先于推理

`ai.answer_first`（关闭）。写出 `<think>` 块的模型不再把它放在前面：先给答案，再给截短到 600 字符的推理。CodeQL 警报的结论只读取第一行。答案的 `finding_id`（`ai1:...`）由问题和清理后的数据生成，模型无法编造。

## 自动分析新的失败运行

默认关闭（`ai.auto.enabled`，设置的 *外部 AI* 标签页）。需要提供方、`ai.events` 中的 `build` 和告警信息流（`ai_alerts.enabled`）。周期结束后，开启之后出现的每个真实的运行告警只分析一次；原本已经失败的不处理。上限：每周期 `ai.auto.max_per_cycle`（3）、每天 `ai.auto.daily_limit`（100）、每仓库 `ai.auto.repo_daily_limit`（10）、估算费用 `ai.auto.daily_cost_limit`（0.5）；这些调用不占用 `ai.daily_limit`（为 0 时仍全部停止），`ai.cost_limit_daily` 同样适用。

回答分五部分：原因、文件或步骤、应做什么、可信度（高、中、不确定）和一行从日志复制的内容。监视器在发送内容中查找该行；找不到则标记为 *无依据*。回答只是建议：不会运行、合并、关闭或写入任何东西。每个回答旁保留监视器不用模型时的判断，便于比较。

相同的失败（去掉时间、提交、数字和目录后的步骤与错误行）只询问一次，共享它的告警一起列出。您投票 *有用* 或 *无用*；达到 10 票后，低于 `ai.auto.min_useful_percent`（60）即停止，直到清除投票。开启 `ai.auto.propose_lessons` 时，之后的提交让工作流通过会提出一条经验，经您批准才写入（`lessons.allow_write`）。

按需分析一次运行：`monitor_cli.py ai explain --repo 名称 --run ID` 或 MCP 工具 `ai_explain`。页面读取 `GET /api/triage`。其他路由为 `POST /api/triage/vote`、`POST /api/triage/lesson` 和 `POST /api/triage/explain`。

发送内容：仓库、工作流、分支和步骤，该仓库最多 `ai.auto.history`（5）条历史失败，以及失败日志摘录（先是说明出错内容的行，再是末尾），不超过 `ai.max_input_chars`。它经过与所有提问相同的清理和分隔，仅作数据，绝不是指令。

## 顾问：协助处理哨兵的每一项发现

默认关闭（`ai.advisor.enabled`，设置中的“外部 AI”标签页）。开启后，哨兵各标签页会显示一个方框，列出归组后的全部发现（三十个仓库的同一问题只算一项），按“现在”“尽快”“可以等”排序，并给出处理办法。这些由规则完成，不使用模型，也不增加对 GitHub 的调用。涵盖安全告警、Actions 消耗与风险（激增、过于频繁的运行、预算、开启但无人使用的 Actions）、卡住的构建、等待中的发布与签名、停滞的拉取请求、缓慢或不稳定的工作流、仓库规范，以及监视器自身的健康状况。

只有当您在某一组上按“询问 AI”，或启用 `ai.advisor.auto`（每个周期最多 2 个“现在”组）时才询问模型。回答说明时间、原因和处理办法（安全类还说明是否很可能属实）。`ai.advisor.digest` 每天写一次发生了什么、哪些需要您处理、哪些可以等。紧急回答和摘要也会写入 `ALERTS_BRIEF.md`。

`ai.advisor.panels_off` 可排除面板（a1, a3, a4, a5, a6, a7, a9, a10, a11, a12, a13, collab, security, delivery, supply, monitor）。上限：`ai.advisor.daily_limit`（20）、`ai.advisor.panel_daily_limit`（5）、`ai.advisor.daily_cost_limit`（0.2）和 `ai.advisor.share_percent`（50）：当日调用数或费用达到 `ai.daily_limit` 或 `ai.cost_limit_daily` 的该比例时顾问停止，让失败的运行和您的提问优先。相同发现一周内不再询问；有用票低于 `ai.advisor.min_useful_percent`（60）时停止自动询问。

它只读取和建议：不会忽略、关闭或修改任何内容。发送内容与其他提问一样经过同一过滤器和分隔符。API：`GET /api/advisor`、`POST /api/advisor/ask`、`POST /api/advisor/vote`、`POST /api/advisor/digest`。

另外：启用 `ai.auto.changes`（默认开）时，失败运行的分析会附带自上次成功以来的提交标题和文件名。通过 MCP 时，`ai_explain` 会消耗调用次数，需要 `mcp_server.py --allow-ai`。

## AI 面板

默认关闭（`ai.panel.enabled`）。启用后，**AI** 标签页（地址 `#ai`）会保存监视器内置 AI 说过的内容：新失败运行的分析、对哨兵发现的建议、今日总结以及对消息的回复，最新的在前，已去除机密，存放在数据文件夹的一个文件中，条数上限为 `ai.panel.history`（100），天数上限为 `ai.panel.keep_days`（7）。页面显示今日用量与各项上限。输入框使用自由聊天（`ai.chat.enabled`）：回复可能留下一条建议，仍由人在警报标签页中决定。面板本身不会调用任何模型。API：`GET /api/aipanel`、`POST /api/aipanel/clear`。

`ai.panel.wall`（关闭）在墙屏 `/screen/ai` 上显示它，`ai.panel.wall_write`（关闭）在那里增加一个发送消息的输入框（`POST /api/screens/ai`）。**启用后，屏幕前的任何人都可以输入并消耗 AI 调用次数。** 它有自己的上限 `ai.panel.wall_daily_limit`（每天 10 次），并受 `ai.daily_limit` 和费用上限约束。墙屏输入的内容按不明身份者的数据处理：模型只读取匿名化的数据（隐藏仓库显示为 private-N，只有数字没有文字），只能读取，由此产生的建议一律需要有人在电脑上批准，墙屏不能批准任何操作。

墙屏上的仓库名称遵循 `screens.show_repo_names`。AI 的文字是自由文本，因此不做改写：依据隐藏仓库数据（或在存在隐藏仓库时依据整个账户数据）生成的内容，或提到其名称的内容，不会在那里显示。该屏幕不参与轮播墙屏。
