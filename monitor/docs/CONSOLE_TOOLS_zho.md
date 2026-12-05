<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](CONSOLE_TOOLS.md) | [🇪🇸 Español](CONSOLE_TOOLS_spa.md) | [🇫🇷 Français](CONSOLE_TOOLS_fra.md) | [🇮🇹 Italiano](CONSOLE_TOOLS_ita.md) | [🇩🇪 Deutsch](CONSOLE_TOOLS_deu.md) | **🇨🇳 简体中文** | [🇯🇵 日本語](CONSOLE_TOOLS_jpn.md) | [🇵🇹 Português](CONSOLE_TOOLS_por.md)

# 控制台工具:工作流检查器与终端视图

两个可选的命令行工具。监视器本身不需要任何包;终端视图在你需要时使用 Rich。

## 工作流检查器:`bin/lint_workflows.py`

- `py -3 bin/lint_workflows.py [路径 ...] [--json] [--fail-on info|warn|bad]` 在推送前检查 `.github/workflows/*.yml`。不带路径时查看当前文件夹。它只打开文件。`--remote OWNER/REPO`(可重复)通过 `gh` 从 GitHub 读取仓库的工作流文件,无需克隆;读不到时会说明原因(SSO 未授权、无访问权限)。
- 当 `lint.anonymous_public` 开启时(默认关闭),`--remote OWNER/REPO --anon` 完全不使用凭据读取公开仓库(例如第三方仓库):工作流文件夹的列表是匿名请求,每个文件来自 `raw.githubusercontent.com`,不消耗你令牌的任何额度。未变化的文件不会重复读取,超过 256 KiB 的文件会被跳过,私有或不存在的仓库显示“未找到”(绝不是“干净”),与网络隔离的监视器从不读取。从不发送带有密钥的请求头。
- 规则(可在设置标签页的“工作流检查器”子标签页中分别关闭或调整严重程度):`unpinned_uses`(未固定到完整提交 SHA 的 Action)、`permissions`(没有 `permissions:` 块或为 `write-all`)、`secrets_in_clear`(看起来像写在文件里的令牌或密钥)、`injection`(第三方文本被粘贴进 `run:` 脚本)和 `pr_target`(检出拉取请求代码的 `pull_request_target`)。
- 可选规则（开启前默认关闭）：`no_timeout`（没有 `timeout-minutes` 的作业）、`secrets_inherit`（调用可复用工作流时的 `secrets: inherit`）、`own_action_main`（跟随 `@main` 的自有账户 action）和 `permissions_top`（作业有自己的 `permissions:`，但文件顶层没有）。`unpinned_uses` 会说明该 action 是自有的还是第三方的（`lint.own_owners`），`lint.unpinned_own` 可降低或隐藏自有的。
- 每条发现都带有规则、类别、行范围和列、严重程度以及单独的可信度、实际内容与期望内容、一段简短摘录(该行可能含机密时为空),以及在文件其他位置修改后仍保持不变的指纹。`--json` 输出全部内容;`--details` 在每条发现下连同修复方法一起显示。 文件所述内容(详情、种类、名称)在每种格式中都会被安全显示:文本和模板把控制字符、不可见字符和改变方向的字符写成 `\uXXXX`,JSON 把它们写成转义,GitHub 注释从不携带它。`--details` 以解释该规则的页面结尾,方便自行核实;`{link}` 把它交给模板,注释也以它结尾。
- 信息规则 `archived_action`(开启前不生效;需要 GitHub):列出文件所用的 GitHub Action 和可复用工作流中仓库已**归档**的,并且在开启 `lint.maintenance.inactive` 时,还列出已有 `lint.maintenance.inactive_years` 年(默认 2 年)没有推送的。每个 Action 只向 GitHub 查询一次(命令行用 `--check-actions` 和 `--inactive-years N`;监视器使用自己的配额读取,每次扫描最多 `lint.maintenance.max_calls_per_tick` 个 Action,并将每个回答保留 `lint.maintenance.refresh_seconds` 秒)。它只提供信息:始终是信息级别,绝不会使 `--fail-on` 失败,也不会改变退出码。无法连接 GitHub 时不会判断这些 Action,也不会就它们给出提示,输出会说明有多少个无法读取。
- 当某项发现达到 `--fail-on`(默认 `bad`)时退出码为 1,因此可作为推送前钩子。当监视器能看到你的克隆时,还会在每日报告中增加一行。使用 `--remote` 时,如果某个仓库无法读取(不存在或令牌看不到、SSO 未授权、无网络)或其名称不是 `OWNER/REPO`,退出码为 2:未读取的仓库绝不会被当作干净。 指定的文件夹或文件不存在,或某个工作流文件无法读取时同样如此:它会在错误输出中点名,其余文件仍会检查,退出码为 2。
- 策略即代码(`lint.policy.enabled`,默认关闭):监视器应用自身目录下的 `config/lint_policy.json`,绝不使用被分析仓库中的文件:按规则设置严重程度和开关、为匹配模式的仓库设置覆盖值,以及附带理由的豁免。文件只要有任何错误就完全不应用,检查器面板会说明原因。示例:`monitor/assets/examples/lint_policy.example.json`。
- 看起来像密钥的值会被分类,但绝不会被打印或保存:已知的令牌格式或高熵的长字符串为严重(`bad`);`placeholder`、`dummy`、`changeme`、`ci` 之类可读的占位符只是信息;其他情况为警告;`${{ secrets.X }}`、`${X}` 或空值不算发现。要让某项发现不再出现,在它所在行或上一行写注释:`# monitor-lint: ignore secrets_in_clear 因为这是 docker compose config 的占位符`(规则名或 `all`);或在设置 `lint.ignore` 中列出 `仓库:文件:规则` 模式(可用 `*`)。


## 终端视图:`bin/tui.py`

- 先执行 `pip install rich`,然后 `py -3 bin/tui.py [--port 8765] [--refresh 5] [--once] [--theme dark|light]`。它绘制一个实时表格,显示正在运行的内容、红色工作流、签名队列和报告,数据来自 `127.0.0.1` 上运行的监视器(不使用 GitHub 配额)。
- 它是只读的:没有任何按键会重新运行、关闭或写入内容。没有 Rich 时它会说明如何安装并以代码 3 退出;监视器及其测试从不需要 Rich。
- 交互式终端应用 `bin/tui_textual.py`(`pip install textual`;精简版加 `--lite`)可在“设置”标签页中编辑其所列分组的简单设置、**列表**(各项以逗号分隔输入:`a, b, c`)和数字**映射**(`name=3, other=5`);服务器会再次校验每个值,安全相关选项只能在页面中修改。

## 工作流检查器的攻击规则

针对真实攻击的可选规则，在设置标签页（工作流检查器子页）或用 `lint.rules.<rule>.enabled` 打开之前全部关闭。它们只读取工作流文件的文本：不发起任何调用，也不写入任何内容。打开你关心的规则，用 `# monitor-lint: ignore <rule>` 让单条结果静默。

`--use-settings`: 应用 actions_monitor.json 中的 lint 设置(可选规则、列表、忽略项);不加此项时使用默认值.

`--log FILE`: 用读取日志的规则读取一次运行的日志(文件,或用 - 表示标准输入);需要 --use-settings 并启用该规则;多个日志请重复使用

`--ledger FILE`: 记住日志中所见标签和分支提交的文件(mutable_ref_moved 规则需要);优先于 lint.ledger_file

`--oidc-inventory`: 以 JSON 列出通过 OIDC 获取云凭据的工作流作业,以及信任策略必须接受的主体(不做检查,也不发出任何请求)

`--make-lock PATH`: 输出 PATH 下工作流的锁文件(.github/workflows.lock.json):每个动作的提交来自其引用、用 --log 给出的日志,或在使用 --resolve 时来自 GitHub

`--resolve`: 与 --make-lock 一起使用时,向 GitHub 询问其他方式无法解析的引用的提交和仓库编号(受调用上限限制;隔离网络的电脑上从不执行)

- `hidden_unicode` (`lint.rules.hidden_unicode.enabled`): 文件中有不可见或双向控制字符. 请删除：文件在人眼和运行器看来必须一致。
- `self_hosted_fork` (`lint.rules.self_hosted_fork.enabled`): 自托管运行器会运行派生仓库的拉取请求. 拉取请求请使用 GitHub 托管的运行器，或要求审批并使用一次性运行器。
- `cache_poisoning` (`lint.rules.cache_poisoning.enabled`): 缓存键使用了派生仓库可控制的文本. 缓存键应由锁文件和系统生成，绝不要用拉取请求的分支名或标题。
- `fork_artifact` (`lint.rules.fork_artifact.enabled`): 在有权限的运行中使用了另一次运行的构件. 视为不可信：单独解压、检查内容，绝不执行。
- `unsafe_pr_checkout` (`lint.rules.unsafe_pr_checkout.enabled`): allow-unsafe-pr-checkout 会引入拉取请求的代码. 请删除，或把工作移到不带机密的 pull_request 运行中。
- `bot_condition` (`lint.rules.bot_condition.enabled`): 条件信任了机器人的名称. 应检查拉取请求的发起者（user.login）和事件，而不是最后的操作者。
- `input_injection` (`lint.rules.input_injection.enabled`): 运行的输入被直接拼接进脚本. 通过 env: 传值，并在脚本中给变量加引号。
- `env_file_write` (`lint.rules.env_file_write.enabled`): 脚本把外部数据写入 GITHUB_ENV 或 GITHUB_PATH. 写入前先校验该值，或改用步骤输出。
- `agent_surface` (`lint.rules.agent_surface.enabled`): AI 代理或其配置可能被外部操控. 只给代理可信的文本，绝不要在工作流中写入其配置。
- `checkout_credentials` (`lint.rules.checkout_credentials.enabled`): checkout 会把令牌留在仓库目录中. 除非后续步骤需要推送，请设置 persist-credentials: false。
- `static_cloud_key` (`lint.rules.static_cloud_key.enabled`): 使用长期云密钥而不是 OpenID Connect. 改用 role-to-assume 和 id-token: write，并删除存储的密钥。
- `github_app_scope` (`lint.rules.github_app_scope.enabled`): GitHub App 令牌拥有全部权限或从不吊销. 只申请需要的权限（permission-*），并让令牌被吊销。
- `secret_in_command` (`lint.rules.secret_in_command.enabled`): 机密被直接写进命令. 通过 env: 或标准输入传递，绝不要写进命令文本。
- `secret_build_arg` (`lint.rules.secret_build_arg.enabled`): 机密被放进镜像的构建参数. 构建参数会留在镜像里：请改用构建机密。
- `context_dump` (`lint.rules.context_dump.enabled`): 整体输出了全部机密或整个上下文. 只引用需要的机密名称，绝不要序列化整个上下文。
- `debug_access` (`lint.rules.debug_access.enabled`): 留下了调试会话或远程 shell. 找到故障后请删除调试步骤或变量。
- `publish_job` (`lint.rules.publish_job.enabled`): 作业在没有受保护环境的情况下发布，或在同一作业中构建. 为发布作业设置环境，并在不带机密的作业中构建。
- `pipe_to_shell` (`lint.rules.pipe_to_shell.enabled`): 下载内容直接交给 shell 执行. 先下载到文件，校验哈希或签名后再执行。
- `unpinned_image` (`lint.rules.unpinned_image.enabled`): 容器镜像未按摘要固定. 写成 name@sha256:...，使标签移动也不会改变镜像。
- `unlocked_install` (`lint.rules.unlocked_install.enabled`): 安装未遵循锁文件. 按锁文件安装，把依赖固定到提交，并跳过安装脚本。
- `masked_failure` (`lint.rules.masked_failure.enabled`): 失败被掩盖，运行仍显示绿色. 去掉 continue-on-error 或 || true，或在后续步骤中检查结果。
- `write_unused` (`lint.rules.write_unused.enabled`): 某个作业请求写权限，但其步骤只读取. 只给该作业读权限，或把写入步骤移到需要它的作业。
- `static_publish_credential` (`lint.rules.static_publish_credential.enabled`): 使用保存的凭据发布软件包. 改用带 id-token: write 的可信发布，并删除保存的凭据。
- `unmasked_secret` (`lint.rules.unmasked_secret.enabled`): 机密被逐字段读取，各部分不会被屏蔽. 把每个值单独保存为机密，或在使用前屏蔽它。
- `obfuscated_code` (`lint.rules.obfuscated_code.enabled`): 编码文本被解码后执行. 把可读的脚本放在仓库中并执行该文件。
- `with_injection` (`lint.rules.with_injection.enabled`): 外部文本被拼接进会被该操作执行的输入. 通过 env: 传值，并给变量加引号。
- `privilege_escalation` (`lint.rules.privilege_escalation.enabled`): 某个步骤在机器上开放了超出需要的访问. 避免 --privileged、Docker 套接字、777 权限和免密码 sudo。
- `secret_egress` (`lint.rules.secret_egress.enabled`): 持有机密的步骤向其他主机发送数据. 确认该主机符合预期；不要把机密交给这类步骤。
- `fork_code_with_secrets` (`lint.rules.fork_code_with_secrets.enabled`): 带权限的运行在含机密的作业中检出拉取请求. 拆分工作：不带机密地构建，在另一个作业中使用机密。
- `moving_pr_ref` (`lint.rules.moving_pr_ref.enabled`): 检出跟随的拉取请求引用在批准后仍可移动. 检出经过审查的确切提交 SHA。
- `no_concurrency` (`lint.rules.no_concurrency.enabled`): 发布工作流没有并发组. 添加并发组，避免两次发布重叠。
- `deprecated_runner_syntax` (`lint.rules.deprecated_runner_syntax.enabled`): 使用了已移除或不安全的工作流命令. 改为写入 GITHUB_OUTPUT、GITHUB_STATE、GITHUB_ENV 或 GITHUB_PATH。
- `adhoc_install` (`lint.rules.adhoc_install.enabled`): 只按名称安装软件包，没有版本也没有清单. 在清单中以锁定版本声明，或固定版本号。
- `tainted_output` (`lint.rules.tainted_output.enabled`): 脚本使用了携带外部文本的输出. 通过 env: 传递该输出，并给变量加引号。
- `build_of_fork_code` (`lint.rules.build_of_fork_code.enabled`): 拉取请求的代码在带权限的情况下被构建或运行. 在没有机密的 pull_request 运行中构建它。
- `mutable_remote_code` (`lint.rules.mutable_remote_code.enabled`): 脚本从分支或最新版本读取文件. 使用某个提交或版本的 URL 并校验其摘要。
- `unsigned_release` (`lint.rules.unsigned_release.enabled`): 发布版本时没有签名或证明. 给文件签名或添加构建证明。
- `app_key_in_pr` (`lint.rules.app_key_in_pr.enabled`): 拉取请求运行可以取得 GitHub App 的私钥. 把密钥放在拉取请求无法访问的受保护环境中。
- `sha_without_version` (`lint.rules.sha_without_version.enabled`): 操作固定到提交但没有版本注释. 在提交 SHA 后以注释写明版本。
- `broad_trigger` (`lint.rules.broad_trigger.enabled`): 触发器响应的事件超出需要. 用 branches 或 types 加以限制。
- `unknown_needs` (`lint.rules.unknown_needs.enabled`): 作业等待或读取了不存在的作业. 在 needs 中填写存在的作业，并把读取到的每个作业加入 needs。
- `unknown_step_ref` (`lint.rules.unknown_step_ref.enabled`): 表达式读取了作业中没有的步骤. 给该步骤设置这个 id，或改正表达式中的名称。
- `duplicate_step_id` (`lint.rules.duplicate_step_id.enabled`): 同一作业的两个步骤使用相同的 id. 为每个步骤设置各自的 id。
- `invalid_cron` (`lint.rules.invalid_cron.enabled`): 按当前写法 GitHub 无法执行的计划. 使用五个有效字段，两次运行至少间隔五分钟。
- `outdated_action` (`lint.rules.outdated_action.enabled`): 常用操作的版本仍在使用已停用的 Node. 升级到该操作的当前主版本。
- `typosquat_action` (`lint.rules.typosquat_action.enabled`): 操作的所有者或名称与知名操作只差一个字母. 在信任之前逐个字母核对所有者和名称。
- `forbidden_action` (`lint.rules.forbidden_action.enabled`): 清单不允许使用的 action. 改用允许的 action，或在审查后将其加入 lint.actions.allowed。 (`lint.actions.allowed`, `lint.actions.forbidden`)
- `cache_write_privileged` (`lint.rules.cache_write_privileged.enabled`): 特权或发布运行会写入缓存. 在这些运行中只读缓存（cache-mode: read 或 lookup-only: true），或不使用缓存。
- `unnamed_definition` (`lint.rules.unnamed_definition.enabled`): 没有名称的工作流或作业. 给它起一个说明用途的名称。
- `dynamic_vars` (`lint.rules.dynamic_vars.enabled`): 变量名称在运行时拼接. 逐个写出要读取的变量名，不要对 vars 做动态索引。
- `escalation_pair` (`lint.rules.escalation_pair.enabled`): 外部人员可触发的事件同时拥有写权限和已保存的机密. 拆分：对外部分不给机密和写权限，特权部分放在审批之后。
- `dependabot_exec` (`lint.rules.dependabot_exec.enabled`): Dependabot 可以执行其所更新软件包的代码. 将 insecure-external-code-execution 设为 deny。
- `repo_jacking` (`lint.rules.repo_jacking.enabled`): action 的所有者已不存在或仓库已改名. 确认现在该名称由谁持有，并将真正的仓库固定到某个提交。
- `ref_version_mismatch` (`lint.rules.ref_version_mismatch.enabled`): 固定的提交与注释所写版本不一致. 固定该标签对应的提交，或更正注释。
- `impostor_commit` (`lint.rules.impostor_commit.enabled`): 固定的提交不在任何标签、分支顶端或默认分支上. 它可能只存在于某个 fork：请固定已发布标签的提交。
- `false_green` (`lint.rules.false_green.enabled`): 可能说谎的绿色结果:某个命令、选项或最后的作业忽略了失败. 让失败体现在步骤结果中,或读取所依赖作业的结果。
- `artifact_retention` (`lint.rules.artifact_retention.enabled`): 发布工作流按默认时长保留构建产物. 为每个上传的产物设置 retention-days。
- `image_registry` (`lint.rules.image_registry.enabled`): 发布工作流使用了未被允许的镜像仓库. 改用允许的仓库,或将其加入 lint.allowed_registries。
- `workflow_owners` (`lint.rules.workflow_owners.enabled`): 没有代码所有者审查工作流的改动. 在 CODEOWNERS 中为 .github/ 指定所有者,并要求其审查。
- `bot_automerge` (`lint.rules.bot_automerge.enabled`): 工作流在不等待检查、也不限制更新类型的情况下合并机器人的拉取请求. 使用带必需检查的自动合并,绝不使用 --admin,并按更新类型加以限制。
- `moving_tag` (`lint.rules.moving_tag.enabled`): 某个动作使用按设计会移动的标签或分支引用. 固定到提交,至少固定到已发布的版本。
- `tag_pin` (`lint.rules.tag_pin.enabled`): 一律按摘要固定:某个动作未固定到提交. 固定到提交;必须用标签引用的动作请列入 lint.tag_required。
- `package_registry` (`lint.rules.package_registry.enabled`): 仓库的包管理器有不安全的仓库源设置. 使用 https,从环境变量读取令牌,并只用一个索引源。
- `package_lifecycle` (`lint.rules.package_lifecycle.enabled`): 仓库中有文件会在安装软件包时执行代码. 检查它执行什么,并尽可能关闭脚本安装。
- `package_cooldown` (`lint.rules.package_cooldown.enabled`): 包管理器在版本一发布就立即采用. 在其配置中设置版本最小发布天数。
- `lockfile_integrity` (`lint.rules.lockfile_integrity.enabled`): 缺少锁定文件,或其中某个软件包没有校验和. 保留为每个软件包记录校验和、并经 https 获取的锁定文件。
- `versioned_binary` (`lint.rules.versioned_binary.enabled`): 仓库中保存了已编译的二进制文件. 在 CI 中构建,或连同 sha256 列入 lint.allowed_binaries。
- `sts_policy` (`lint.rules.sts_policy.enabled`): octo-sts 信任策略过宽、授予写权限,或缺少工作流所请求的策略. 指定精确的 subject,只授予所需权限,并为每个使用的身份保留策略。
- `self_repository` (`lint.rules.self_repository.enabled`): 工作流用完整名称和引用调用自己的仓库. 使用本地写法 ./路径,以运行同一个提交。
- `dependabot_cooldown` (`lint.rules.dependabot_cooldown.enabled`): Dependabot 在版本刚发布时就提议升级. 为 dependabot.yml 的每个生态添加 cooldown。
- `evil_merge` (`lint.rules.evil_merge.enabled`): 合并提交修改了没有冲突的文件. 查看合并新增了什么,把真正的改动放到经过审查的提交中。
- `compromised_action` (`lint.rules.compromised_action.enabled`): 某个已知曾被入侵的动作. 固定到你检查过的提交或替换它,并轮换其运行可读取的机密。
- `advisory_action` (`lint.rules.advisory_action.enabled`): 某动作的该版本有已发布的安全公告. 升级到公告指明的修复版本,如公告要求则轮换机密。
- `composite_action` (`lint.rules.composite_action.enabled`): 复合动作在内部使用了未固定的动作. 选择固定其依赖的动作,或请作者这样做。
- `fresh_action` (`lint.rules.fresh_action.enabled`): 某动作版本仅发布了几天. 过了冷却期再采用,并按提交固定。
- `missing_action` (`lint.rules.missing_action.enabled`): 该引用中没有动作,或动作仓库已迁移. 使用当前的所有者和仓库,以及包含 action.yml 的引用。
- `lint.scripts.enabled`: 启用 `hidden_unicode` 时，也读取被运行的脚本和 `.github` 下的脚本。
- `no_actions_updates` (`lint.rules.no_actions_updates.enabled`)：没有任何机制让仓库的 action 保持最新。在 .github/dependabot.yml 中添加 github-actions 条目，或使用 Renovate
- `unknown_key` (`lint.rules.unknown_key.enabled`)：此位置存在 GitHub 不认识的键。检查该键的拼写和缩进
- `invalid_matrix` (`lint.rules.invalid_matrix.enabled`)：GitHub 无法展开的矩阵。为每个维度提供非空列表，并且只排除存在的维度
- `invalid_glob` (`lint.rules.invalid_glob.enabled`)：按现有写法无法匹配的分支或路径过滤器。修正模式；不要同时使用过滤器及其 -ignore 形式，也不要只写否定项
- `action_metadata` (`lint.rules.action_metadata.enabled`)：自有 action 的 action.yml 不完整或已过时。提供 name、description 和受支持的 runs.using；复合 action 的每个 run 步骤都需要 shell
- `context_unavailable` (`lint.rules.context_unavailable.enabled`)：GitHub 在此键中不提供的上下文。把值移到支持该上下文的键中，或通过 env、outputs 传递
- `unknown_function` (`lint.rules.unknown_function.enabled`)：GitHub 没有、或不能在此键使用的函数。检查名称；状态函数用于 if:，hashFiles 用于步骤
- `lint.evaluate.enabled`：依据文件中写明的条件和矩阵值，去掉不可能发生的注入告警。
- `unreachable_job` (`lint.rules.unreachable_job.enabled`)：工作流的任何事件都无法启动的作业。修正其 if: 或所依赖的作业，或删除它
- `attack_path` (`lint.rules.attack_path.enabled`)：外部人员存在从触发器到机密、可写令牌或你的运行器的路径。切断其中一环：为作业设置门槛、不引入其内容，或不留下可触及的目标
- `lint.simulate.enabled`：外部人员无法通过的门槛之后的告警仅作提示。
- `--questions` 逐个作业显示谁能启动它、引入谁的内容以及是否运行，并标注已证实、推定或未知。
- `reusable_call` (`lint.rules.reusable_call.enabled`)：对可复用工作流的调用与其声明不符。只传递已声明的输入和机密，传齐必填项，并调用带 workflow_call 的文件
- `undeclared_reference` (`lint.rules.undeclared_reference.enabled`)：工作流读取了未声明的输入或机密。在 workflow_call 或 workflow_dispatch 中声明，或更正名称
- `unknown_with` (`lint.rules.unknown_with.enabled`)：with: 传递了 action 未声明的输入。使用该 action 的 action.yml 中列出的输入
- `--uses` 为每个 `uses:` 输出一条记录（形式、ref、固定方式、版本注释）。按行读取：用锚点或流式映射构造的 `uses:` 无法识别。
- `lint.local_actions.enabled`：工作流使用的复合 action 也按已启用规则读取。
- `lint.actions_table.enabled`: `config/lint_actions.json` = `{"version": 1, "oldest_major": {"owner/name": 3}}`.
- `actionlint` (`lint.rules.actionlint.enabled`)：actionlint 的结果（本机已安装）。按 actionlint 代码的说明处理
- `zizmor` (`lint.rules.zizmor.enabled`)：zizmor 的结果（本机已安装）。按 zizmor 代码的说明处理
- `shellcheck` (`lint.rules.shellcheck.enabled`)：shellcheck 的结果（本机已安装）。按 shellcheck 代码的说明处理
- `--startup` 用于排查未启动的运行（STARTUP_FAILURE）：只运行全部有效性规则。
- `lint.strict_config.enabled`: 写错的安全条目以及无效或失控的模式会被指出，而不是丢弃。
- `image_index_digest` (`lint.rules.image_index_digest.enabled`): 镜像的摘要属于单个平台，而不是其标签的索引. 固定索引（即标签）的摘要，使每种架构都能找到自己的镜像。
- `image_stale_digest` (`lint.rules.image_stale_digest.enabled`): 镜像的标签现在指向另一个镜像，或者镜像仓库已不再有该摘要. 重新读取标签的摘要并更新固定值，或选择仍然存在的镜像。
- `executed_sha` (`lint.rules.executed_sha.enabled`): 运行通过标签或分支下载了动作:日志记录了实际执行的提交. 将动作固定到所示提交,版本写在注释里,并检查该提交一次。
- `mutable_ref_moved` (`lint.rules.mutable_ref_moved.enabled`): 标签或分支解析到的提交与上次读取运行时不同. 按可能的攻击处理:比较两个提交,固定你审查过的那个,并轮换这些运行可能读取的密钥。
- `unresolved_action` (`lint.rules.unresolved_action.enabled`): 运行找不到某个动作:日志说明了原因(引用不存在、仓库已迁移或已消失). 请填写当前的所有者和仓库(日志或 GitHub 会说明它迁到了哪里)以及存在的引用;如果已消失,请替换该动作。
- `oidc_exchange` (`lint.rules.oidc_exchange.enabled`): 运行无法与云交换其 OIDC 令牌:日志说明了提供商和失败类型. 请一并检查三件事:作业中的 id-token: write、受众,以及信任策略的主体(日志会显示实际发送的主体)。
- `oidc_identity` (`lint.rules.oidc_identity.enabled`): 作业通过 OIDC 获取云凭据,但主体只是分支或拉取请求,而不是环境. 为作业设置带必需审查者的环境,并让信任策略只接受 repo:OWNER/REPO:environment:NAME。
- `oidc_untrusted_action` (`lint.rules.oidc_untrusted_action.enabled`): 第三方动作在可请求云身份令牌的作业中运行,但未按提交固定,或其所有者不在你信任的名单中. 用完整提交指定该动作,并在审查后把其所有者写入 lint.cloud_trust_owners;不会阻止任何内容,其余只会报告。
- `oidc_subject` (`lint.rules.oidc_subject.enabled`): 作业通过 OIDC 获取云凭据,但同一文件也会在外部人员可触发的事件上运行,或令牌权限被授予了整个文件. 只给需要的作业授予 id-token: write,让该作业位于环境之后,并让获取云凭据的文件不再响应外部人员可触发的事件。
- `phone_home_action` (`lint.rules.phone_home_action.enabled`): 某个动作会把运行数据发送到其作者的服务. 确保该去向是你的选择:阅读它发送的内容,并把接受的动作写入 lint.phone_home_allowed。 通过移动标签与原件保持同步的动作副本写入 `lint.phone_home_mirrors`:对其引用如果不是提交,会以类型 `mirror` 报告。
- `workflow_lockfile` (`lint.rules.workflow_lockfile.enabled`): 缺少工作流的锁文件,或其内容与工作流使用的不一致. 用 lint-workflows --make-lock 生成 .github/workflows.lock.json,在拉取请求中审查,并在动作变化时更新。
  类型(`kind`):`no_token_permission`、`trust_denied`、`provider_missing`、`audience_mismatch`、`permission_denied`、`token_expired`;提供商(aws、azure、gcp、octo-sts)和运行发送的主体在详情中。


## 会发送数据的动作(`phone_home_action` 的内置表)

| 动作 | 主机 | 发送的内容 | 许可证 | 来源 |
|---|---|---|---|---|
| `step-security/harden-runner` | stepsecurity.io | 运行在网络和文件上的行为,供服务的 Insights 页面使用 | Apache-2.0 | https://github.com/step-security/harden-runner |
| `codecov/codecov-action` | codecov.io | 覆盖率报告和提交数据 | MIT | https://github.com/codecov/codecov-action |
| `coverallsapp/github-action` | coveralls.io | 测试套件的覆盖率数据 | MIT | https://github.com/coverallsapp/github-action |
| `getsentry/action-release` | sentry.io | 发布版本,以及(如有要求)源码映射 | Apache-2.0 | https://github.com/getsentry/action-release |
| `ossf/scorecard-action` | securityscorecards.dev | 分析结果,仅在 `publish_results: true` 时 | Apache-2.0 | https://github.com/ossf/scorecard-action |

许可证是 GitHub 为该动作仓库显示的许可证;来源是其页面。该表只是已知情况的清单,不是扫描:不在表中的动作并不代表没有问题。


**不是你编写的仓库。** `actionlint`、`zizmor` 和 `shellcheck` 只在 PATH 的绝对目录中查找，绝不从当前目录或仓库内运行（Windows 上仅限 `.exe`）；它们拿不到任何令牌或其他凭据，忽略仓库自带的配置文件，并且只能按名称（`--select`）或在设置中启用，`--init` 不会启用它们。git 运行时会关闭本地配置中的程序。指向目录之外的链接不会交给任何组件。重复部分可能匹配同一段文本的表达式（`\s*\s*x`、`.*a.*b`）会被拒绝。`pr_target` 规则还能识别带引号的 `"on":`、`refs/pull/N/merge` 以及对拉取请求执行的 `git fetch`/`gh pr checkout`。读取失败，或已启用但无法运行的规则（隔离模式，或没有 `--check-actions`），会使结论为 `unknown`，退出码为 2（仅作提示的规则 `archived_action` 只说明未能读取的内容）。GitHub 不向该令牌显示的引用记为 `not_visible`；锁定文件还会报告 `sha_moved`（标签或分支如今指向另一个提交）和 `ref_gone`。

## 工作流锁文件(`workflow_lockfile`)

文件为 `.github/workflows.lock.json`(JSON,最大 512 KiB)。`lint-workflows --make-lock 路径` 可输出一份;请把它放在仓库中,并像代码一样审查。此文件的格式是临时的自有格式，在官方格式发布之前使用。

```json
{"format": 1, "locked_at": "YYYY-MM-DD", "actions": {"owner/action@v4": {"sha": "<40 hex>", "repo_id": 123456}}}
```

`format` 为 1。`locked_at` 是生成或更新的日期。`actions` 的每个键是 `uses:` 的原文(小写;包含文件夹中动作和可复用工作流的路径)。`sha` 是该引用所指的提交。`repo_id`(可选)是仓库编号:重命名后保持不变,别人删除并重新创建仓库时会变化。

该规则报告:`missing`(有外部动作但没有文件)、`unreadable`、`unlocked`(文件中没有的 `uses:`)、`sha_moved`, `ref_gone`, `sha_mismatch`(提交形式的引用指向另一个提交)、`bad_entry`、`stale`(早于 `lint.lock_max_age_days`)、`unowned`(CODEOWNERS 未覆盖该文件),以及在 `lint.online.max_calls` 范围内询问 GitHub 后的 `repo_changed` 或 `repo_gone`(仓库编号与文件中的不同)。

## 规则 `container_input_name`：容器操作中带连字符的输入

可选（`lint.rules.container_input_name.enabled`，默认关闭，严重程度 `warn`）。对于包含在容器中运行的操作（`action.yml` 中的 `runs.using: docker`）的仓库，它会查找带连字符输入的陷阱：GitHub 会把 `fail-on-findings` 以 `INPUT_FAIL-ON-FINDINGS`（保留连字符）传给程序，因此读取 `INPUT_FAIL_ON_FINDINGS` 的脚本永远看不到该值（只警告的模式会悄悄失效）。发现项会指出脚本、行号和输入名；也会指出 shell 形式 `$INPUT_FAIL-ON-FINDINGS`，因为 shell 会在连字符处截断名称。请用 `printenv` 或所用语言的环境变量读取该值。

## 检查器的安全性

您编写的表达式在以下情况会被拒绝：超过 200 个字符、重复已重复的分组、重复分支选择、使用反向引用或包含五个以上的重复。`lint.ignore` 中写错的条目由监视器报告。指向扫描文件夹之外的链接工作流文件不会被读取。

## 敏感度与置信度

`--sensitivity auditor`（默认）显示全部，`pedantic` 略去低置信度，`regular` 还略去信息级。`--min-confidence medium` 设定下限。策略文件中为 `sensitivity`、`min_confidence`。

## 忽略与过滤

`--ignore ci.yml:unpinned_uses:6` 略去一处，`--exclude-path 'release*'` 略去文件，`--exclude-message 'actions/'` 按文本略去结果。注释行 `# monitor-lint: ignore-file no_timeout` 在整个文件中关闭某条规则。

## 基线

无噪声地采用检查器：先运行一次 `--write-baseline lint_baseline.json`，之后使用 `--baseline lint_baseline.json`。文件其他位置被修改后，结果仍能识别。

## 安全豁免

在策略文件中，`"never_suppress": ["secrets_in_clear"]` 使规则无论注释、豁免或过滤如何都保持可见，`"exempt_topics"` 列出主题。先试用：`--preview-ignore ':release*:*'`。

## 规则分组

分组包括 `supply_chain`、`permissions`、`secrets`、`injection`、`triggers`、`reliability`、`maintenance`。示例：`--group secrets --breakdown`。

`lint_workflows.py` 的其他选项： `--check-with` (按 action 的 action.yml 校验 with:；通过 gh 读取第三方定义（最多 20 次调用）)；`--never-suppress RULE` (任何过滤条件或基线都无法隐藏的规则)；`--exempt-topic TOPIC` (配合 --remote：跳过带有此主题的仓库)；`--skip-group GROUP` (略去此规则组)。

## 入门

`--list-rules` 显示全部规则；`--select injection --select pr_target` 只运行这些规则；`--repos-file repos.txt` 读取多个仓库；`--init lint_policy.json` 写出初始策略。

## 输出格式

在工作流中使用 `--format github` 会为行添加注释。`--template '{file}:{line} {rule}'` 自定义行格式。`--policy-schema > lint_policy.schema.json` 供编辑器使用。

## 摘要与拉取请求

`--summary` 说明本次运行。在 PR 检查中使用 `--changed-from origin/main`。若 git 无法比较，退出码为 2，绝不视为通过。

## 文件来源

`--root-aware` 允许在子文件夹中运行。`--branches main --branches release` 也会读取这些分支（本地 git，无网络），结果会列出其 `branches`。锚点 `&name` 在自身所在行判定，`*name` 的使用位置出现在 `alias_lines`。

## 谁能启动工作流与报告差异

类别：`outsider`、`privileged`、`scheduled`、`manual`、`code`。`--trigger-class privileged` 仅显示由这类事件启动的工作流。先 `--report today.json`，再 `--explain-diff yesterday.json today.json`，即可知道改变了什么及原因。

## 自定义规则

开启 `lint.policy.enabled` 和 `lint.rules.custom.enabled`，然后在 `config/lint_policy.json` 中写：`"custom": [{"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "请固定运行器镜像。"}]`。模式是针对单行的简单表达式；有风险的会被拒绝并说明原因。规则绝不由 AI 解释。

## 结论与仅建议模式

`--decision` 输出 `clear`（无警告级）、`review`（有警告）、`block`（有严重结果）或 `unknown`（有内容未读取，不作断言）。`--advisory` 输出后始终以 0 退出，适合采用初期。

## 工作流读取器的模糊测试

`py -3 tools/fuzz_lint.py --seed 1234 --rounds 300` 每次重放相同的怪异输入，并在首次失败时给出种子和轮次后停止。覆盖率引导模糊器使用 `fuzz_one(data)`，其文件位于 `.clusterfuzzlite/`。

含数千个空格的行以线性时间读取：模糊测试发现对 `uses:` 的搜索曾为此耗时数秒。
