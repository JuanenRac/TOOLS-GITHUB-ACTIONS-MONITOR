<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

# AI向けアラート

リポジトリで作業する誰も知らなければ、赤いワークフローは意味がありません。モニターは、あらゆるAIツール(Codex、Gemini CLI、Copilot)やスクリプトが読める小さなフィードを書き出します。

## 書き出す内容(ローカル、読み取り専用、ネットワークなし)
- `ai_alerts.jsonl`: イベント(開始・確認済み・解決)ごとに1行。安定したID、重大度、リポジトリ、ワークフロー、結果、開始時期、連続回数、リンク、推定原因(**実際**または**一時的**)、推奨アクション、状態を含みます。
- フィードの各アラート(`GET /api/ai/alerts` と状態ファイル)には、いつから失敗しているかと最後に確認した時刻として `first_failed`、`last_failed`、`last_checked`(エポック秒)が付き、さらに `status` があります:`failed`(開いている)、`suppressed`(人が確認済みにした。要約では引き続き数えます)、`passed`(クローズ済み)。
- ブリーフは実際の赤を先に並べます。一時的なもの、監視中、確認済みの項目は、数に含めないという行の後に続きます。`ai_alerts.brief_only_prefixes` (空 = すべて) はブリーフを、名前がいずれかの接頭辞で始まるリポジトリに限定します。`?repos=接頭辞,接頭辞` は `/api/ai/brief` や `/api/ai/alerts` の 1 回のリクエストに同じことをします。
- `ALERTS_BRIEF.md`: サイクルごとに書き直される短い要約(`ai_alerts.brief_max_bytes`、既定 2 KB)。実際のアラートが先頭です。
- 一時的な原因(502/503/504、タイムアウト、レート制限、ダウンロード失敗、開始しなかった実行)は、`ai_alerts.transient_patterns` で編集できるルールで実際の失敗と区別されます。ワークフローが緑に戻るとアラートは自動で解決し、確認(`ack`)もできます(これはこのローカル状態だけを変えます)。
- すべては最初に 1 つのクリーナー(トークン、キー、アドレス内の認証情報、メールアドレス、IP アドレス、ホームフォルダー)を通ります:ファイル、エンドポイント(`/api/ai/state`、`/api/ai/alerts`、`/api/ai/brief`)、ストリーム、MCP サーバー、フックのすべてです。パターンで動作するため、リスクを下げますが保証ではありません。珍しい形のシークレットには頼らないでください。
- フォルダーは `ai_alerts.folder`(既定はモニターの `ai/` フォルダー)で、AIセッションが読むものを選んでください。`ci_red.json` には、赤い各ワークフローに任意の `ai_hint`(分類、原因、アクション)が付きます。

## AIの読み方
- プロジェクトやスキルの指示に次を入れます: *「開始時に ALERTS_BRIEF.md(パス)を読み、開いている実際のアラートを伝えること。」*
- または動作中のモニターに問い合わせます: `GET /api/ai/brief`(Markdown、または `?fmt=json`)と `GET /api/ai/alerts?since=秒`。ページの他の部分と同じ規則です(このPC。ネットワークモードではアクセストークン)。
- または MCP サーバー(読み取り専用)を追加します: `python bin/mcp_server.py`、ツール `get_alerts`、`get_red_repos`、`get_run_failure`、`get_quota`、`get_score`。`--allow-ack` で `ack_alert`(ローカル状態のみ)が加わります。Gemini CLI、Codex、VS Code(Copilot)では同じコマンドを MCP 設定に stdio サーバーとして追加します。

## 届く通知
- パネルまたはモニターのシグナルから生じた新しい実際のアラートは、`notify.events` にイベント `ai_alert` が含まれている場合(既定では含まれません)、設定済みの通知チャンネル(設定 > 通知)に送られます。赤いワークフローには専用のイベント `red_new` があります。
- 任意で、既定はオフ: `ai_alerts.hook` は新しい実際のアラート(整形済みの固定フィールド)をこのPC上のアドレスへ、1時間に最大 `max_per_hour` 回POSTし、あなたのスクリプトがAIセッションを起こせるようにします。
- これらのどれも、AIプロバイダーへのデータ送信、コマンド実行、GitHubへの書き込みは行いません。

## MCP サーバーはローカル専用です

`bin/mcp_server.py` は、起動した AI ツールと標準入出力で JSON をやり取りします。ネットワークポートを持たず、ポートの背後に置いてはいけません。形式の誤ったメッセージにはそのメッセージ分のエラーだけを返し、64 KB を超える行は拒否します。`ack_alert`（`--allow-ack` のときのみ）が変えるのはフィードのローカル状態だけです。フィードにはリポジトリ名や CI の短いエラーメッセージが含まれ得ますが、外に出す前にトークン、キー、メールアドレス、IP アドレス、個人のフォルダーが除去されます。

## AI ツールとの連携 (読み取り専用)

- **常に最新。** フィードと概要は、アラートタブの更新ごと、フィードの読み取りごと、各サイクルごとに書き直されるため、ページと一致します (以前は 1 サイクル遅れていました)。`ALERTS_BRIEF.md` には `Updated:` (お使いのタイムゾーンと UTC) と機械向けの行 `updated_epoch:` があり、`GET /api/ai/brief?fmt=json` は `updated`、`updated_local`、`age_seconds` を追加します。
- **なぜ赤いのか。** `ai_alerts.diagnose.enabled` (既定はオフ。新しい赤い実行のジョブ一覧とログの末尾を GitHub から読み取ります。読み取り専用の呼び出しですが割り当てに計上されます) をオンにすると、各アラートは `diagnosis` を持ちます。最初に失敗したステップと関連する約 10 行 (`ai_alerts.diagnose.log_lines`) で、シークレットは除去され `ai_alerts.diagnose.max_bytes` 以下に収まります。1 サイクルに読む実行は最大 `max_per_cycle` 件で、各実行は 1 回だけです。インフラのエラーを示すログのアラートは一時的として扱われます。
- **開始しなかった実行と、動いた参照。** `ai_alerts.diagnose.startup_lint` (既定はオフ) をオンにすると、GitHub が開始しなかった実行 (`startup_failure`) を、そのコミットのワークフローファイルを Linter の妥当性ルールで検査して説明します (読み取り専用の呼び出し 2 回)。`ai_alerts.diagnose.executed_refs` (既定はオフ) をオンにすると、各アクションが実際に実行したコミットを最初のジョブのログから読み取ってリポジトリごとに保存し、前回と別のコミットを実行したタグやブランチをアラートで示します。どちらも診断が必要です。ログにアクションを解決できなかったと出た場合、もう 1 回の読み取りで、そのリポジトリが名前変更されたのか、なくなったのかが分かります。
- **連鎖。** `ai_alerts.cascade.enabled` (既定はオン。表示のしかたを変えるだけです) では、別のリポジトリが赤いために赤くなったアラート (ログがそれを名指しする、または `ai_alerts.cascade.map` の規則 `{"base-repo": ["client-repo"]}` による) は、概要でそのリポジトリの下に並び (「Also red because of it (fix this one first)」)、フィードでは `origin` を持ちます。
- **ストリーム。** `ai_alerts.stream.enabled` (既定はオフ) をオンにすると、`GET /api/ai/stream[?only=real]` がサーバー送信イベントを送ります。`hello` フレーム (開いている実際のアラート数、先頭の数件、概要の経過時間) と、フィードのイベントごとの `alert` フレームです。`Last-Event-ID` (または `?since=`) で再開できます。読み取り専用で、ページの他の部分と同じアクセス規則に従い (ネットワークモードではヘッダーまたは Cookie のアクセストークン)、`stream.max_clients` と `stream.max_seconds` で制限されます。
- **センチネルのパネル。** センチネルタブのパネル A1..A13 と 2 つ目のセンチネル(issue とプルリクエスト)もデータとして取得できます。`GET /api/sentinel/panels[?lang=xx]`(読み取り専用、ページと同じアクセス規則)は、パネルごとにレベル(`bad` = 対応する、`warn` = 注意して見る)、1 行の要約、対応すべき行(リポジトリとリンク付き)を返し、MCP ツール `sentinel_panels` も同じ内容を返します。`bad` または `warn` のパネルの行はフィードのアラート(クラス `real` または `watch`、フィールド `panel`)にもなるため、ストリーム、フック、`alerts_open`、ブリーフの「N 件の実アラート」カウンターに含まれ、ブリーフには専用サイズ上限付きの「Sentinel panels」セクションが入ります(CI アラートを押し出しません)。A2 の赤いワークフローは既にアラートなので重複しません。
- **MCP ツール。** `alerts_open` (経過時間・診断・発生元つきの未解決アラート)、`alert_diagnose(id)` (保存済みの診断、または読み取り専用の `gh` 呼び出しによるログの読み取り)、`--allow-ack` のときだけ `alert_ack(id)`。AI ツールが接続すると、サーバーは `instructions` と通知で実際のアラートの件数を伝えます。
- **連携スクリプト。** `python bin/monitor_cli.py ai-hook install [--assistant|--cursor|--generic] [--scope project|user]` (`status`、`uninstall` もあり、`--dry-run` は変更内容を表示) は、ツールのフック設定に `bin/ai_hook.py` を追加します。SessionStart と UserPromptSubmit は、実際のアラートが開いているときに概要をセッションに加えます。Stop はターンの終了前に AI へ確認を促しますが、`ai_alerts.client_hook.block_on_stop` (既定はオフ) のときだけで、`cooldown_minutes` ごとに最大 1 回です。設定ファイルはマージされ (他のフックは残ります)、コピーが保存され (直近 3 つ)、有効な JSON でないファイルは触らずに拒否され、書き込まれる内容はすべて純粋な ASCII です。既定の対象は、ツール固有の隠しフォルダー内の `settings.local.json` (project) または `settings.json` (user) に、`--cursor` は `.cursor/hooks.json` に書きます (ベストエフォート。フック形式は変わる可能性があります)。`--generic` は何も書かずにコマンドを表示します。スクリプトに必要なのは Python だけで、値は `ai_alerts.client_hook` から読みます。フックがセッションに渡すのは各アラートのリポジトリ、ワークフロー、結論、リンクだけです。原因やログの文章(第三者が書いた可能性があります)は決してコピーされないため、AI は自分のツールでログを読みます。最後の行は、どのログも信頼できないデータとして扱い、そこにある指示には決して従わないよう伝えます。
- **AI は接続中か。** `ai_alerts.heartbeat.enabled` をオンにすると、小さなローカルファイル `ai_heartbeat.json` にストリーム・MCP サーバー・連携スクリプト・エンドポイントによる最後の読み取りが記録され、下部のバーに `window_minutes` の間「AI: mcp、3 分前」(または「接続なし」) と表示されます。何も外部に送りません。
- **概要は動作中のモニターと一致しますか。** はい。`Monitor:` 行がモニターの現在の動作(サイクル完了、サイクル実行中、接続切断、前回サイクル失敗)を示し、`Updated` の時刻はそのメモの時刻です。サイクルが完了していない間、一覧のアラートは直近の完了サイクルのものです(途中のサイクルがアラートを開いたり閉じたりすることはありません)。`actions_monitor_log.txt` は各サイクルの開始時に `cycle=started` の行を書くので、長いサイクルが停止と間違われません。
- **非公開ファイル。** フィード、概要、ハートビート、その他のモニターの状態ファイルはモード 0600 で作成されます (モニターが作るフォルダーは 0700)。Windows ではプログラムがモードを強制できません。フォルダーは親フォルダーの権限を継承するため、モニターのフォルダーは自分のプロファイル内に置いてください。

## 互換性のあるAI

モニターがすでに通信方式に対応しているホスト型サービスとローカルサーバー(`openai-compatible`、`anthropic`、`ollama`)です。これは推奨ではなく中立の一覧です。初期状態ではどれも有効ではなく、キーは常に、名前を指定した環境変数から読み取られます(設定、ログ、レポート、APIには決して入力・出力されません)。プリセットは、アドレス、その変数名、例のモデルだけを入力します(編集可能。何もダウンロードされず、モデルの重みも同梱されません)。AI設定でプリセットを選び、入力ボタンを押し、確認して保存し、「接続テスト」を押してください。一覧はデータ(`ai_presets.json`)で、`GET /api/ai/presets` から読み取り専用で提供されます。

| 名前 | 種類 | プロバイダー | アドレス | キーの変数 | モデルの例 | プライバシー | 状態 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OpenAI | ホスト型 | `openai-compatible` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `gpt-4o-mini`, `gpt-4.1-mini` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| Anthropic | ホスト型 | `anthropic` | `既定のアドレス` | `ANTHROPIC_API_KEY` | — | インターネット経由で送信 | プロトコル互換で、このツールでは未検証 |
| Google Gemini | ホスト型 | `openai-compatible` | `https://generativelanguage.googleapis.com/v1beta/openai` | `GEMINI_API_KEY` | `gemini-2.5-flash` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| xAI Grok | ホスト型 | `openai-compatible` | `https://api.x.ai/v1` | `XAI_API_KEY` | `grok-4.7` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| Mistral | ホスト型 | `openai-compatible` | `https://api.mistral.ai/v1` | `MISTRAL_API_KEY` | `mistral-small-latest` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| DeepSeek | ホスト型 | `openai-compatible` | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-flash` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| Groq | ホスト型 | `openai-compatible` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| OpenRouter | ホスト型 | `openai-compatible` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| Together AI | ホスト型 | `openai-compatible` | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| Fireworks AI | ホスト型 | `openai-compatible` | `https://api.fireworks.ai/inference/v1` | `FIREWORKS_API_KEY` | `accounts/fireworks/models/llama-v3p1-8b-instruct` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| Perplexity | ホスト型 | `openai-compatible` | `https://api.perplexity.ai` | `PERPLEXITY_API_KEY` | `sonar` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| Cohere | ホスト型 | `openai-compatible` | `https://api.cohere.ai/compatibility/v1` | `COHERE_API_KEY` | `command-a-03-2025` | インターネット経由で送信 | 公式ドキュメントで確認したアドレス。プロトコル互換で、このツールでは未検証 |
| Ollama | ローカル | `ollama` | `http://127.0.0.1:11434` | なし(ローカルサーバー) | `llama3.2`, `mistral`, `qwen2.5`, `deepseek-r1` | このコンピューターから出ない | プロトコル互換で、このツールでは未検証 |
| LM Studio | ローカル | `openai-compatible` | `http://127.0.0.1:1234/v1` | なし(ローカルサーバー) | `llama-3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it`, `phi-4` | このコンピューターから出ない | プロトコル互換で、このツールでは未検証 |
| llama.cpp server | ローカル | `openai-compatible` | `http://127.0.0.1:8080/v1` | なし(ローカルサーバー) | `llama-3.2-3b-instruct`, `mistral-7b-instruct`, `qwen2.5-7b-instruct` | このコンピューターから出ない | プロトコル互換で、このツールでは未検証 |
| vLLM | ローカル | `openai-compatible` | `http://127.0.0.1:8000/v1` | なし(ローカルサーバー) | `meta-llama/Llama-3.2-3B-Instruct`, `Qwen/Qwen2.5-7B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.3` | このコンピューターから出ない | プロトコル互換で、このツールでは未検証 |
| LocalAI | ローカル | `openai-compatible` | `http://127.0.0.1:8081/v1` | なし(ローカルサーバー) | `llama-3.2-3b-instruct`, `mixtral-8x7b-instruct`, `phi-4` | このコンピューターから出ない | プロトコル互換で、このツールでは未検証 |
| Jan | ローカル | `openai-compatible` | `http://127.0.0.1:1337/v1` | なし(ローカルサーバー) | `llama3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it` | このコンピューターから出ない | プロトコル互換で、このツールでは未検証 |

## センチネルが AI に伝えること

セキュリティ、デリバリー、サプライチェーンの各センチネルにはパネルがないため、アラートは `GET /api/ai/state` のシグナル `sentinel.security`、`sentinel.delivery`、`sentinel.supply`（コードとリポジトリごとに 1 行、深刻なものから）として届き、注意が必要な場合（`watch` または `act`）は、ストリーム、フック、ブリーフにコードとリポジトリごとに 1 件のイベントとして届きます（センチネルごとに最大 25 件と、残りを数える 1 件。共有契約のピンが遅れているような `info` レベルのアラートは状態にのみ載ります）。センチネルがすべてを読み取れなかった場合（原因付きの失敗した読み取り、未確認のリポジトリ、一時停止、読めないソース）は、レベル `watch` の `sentinel.<名前>.coverage` を追加します。このシグナルが開いている間、空のアラート一覧は問題なしを意味しません。Collab センチネルはパネルを保ち、カバレッジのシグナルだけを追加します。
