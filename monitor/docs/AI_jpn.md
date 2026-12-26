<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](AI.md) | [🇪🇸 Español](AI_spa.md) | [🇫🇷 Français](AI_fra.md) | [🇮🇹 Italiano](AI_ita.md) | [🇩🇪 Deutsch](AI_deu.md) | [🇨🇳 简体中文](AI_zho.md) | **🇯🇵 日本語** | [🇵🇹 Português](AI_por.md)

# センチネルの AI アシスタント

任意で**既定ではオフ**です。言語モデルが日次レポートの要約、アラートの仕分け、失敗した実行の説明、リリースノートの下書き、リポジトリに関する質問への回答を行えます。書かれた内容はすべて未検証の提案として表示されます。

## プロバイダー

- `ollama`:このコンピューター上のモデル(`127.0.0.1` のみ。何も外部に出ません)。
- `openai-compatible`:OpenAI 形式のチャットエンドポイントを持つ任意のサービス。Gemini(OpenAI 互換エンドポイント)や OpenAI 自体にも使えます。`base_url`、`model`、キーを保持する変数の名前を設定します。
- `anthropic`:Anthropic の Messages API(`https://api.anthropic.com`、ヘッダー `x-api-key` と `anthropic-version`)。モデルはあなたが選びます。組み込みのモデルはありません。
- `copilot`:自分の GitHub ログインで `gh copilot` を実行(モニターにキーは不要)。テキスト回答のみでツールは使いません。Copilot プランのプレミアムリクエストを消費します。CLI を導入するため、一度 `gh copilot` を手動で実行してください。
- キーは保存されません。環境変数の名前を設定します。3 つのリモートプロバイダーはリポジトリのデータを第三者に送信します。


## バーの AI アイコン

右上のバーには 2 つのアイコンがあります。チップはモニターに内蔵された AI、波はモニターを読む外部の AI ツールです。バッジは色に頼らずに状態を示します。チェックは有効、斜線(破線の絵)は無効、三角形はエラー(内蔵 AI は設定済みですが応答しない)です。正確な状態はポインターを合わせると表示されます。アイコンをクリックするか、フォーカス中に Enter または Space を押すと、設定の AI セクションのそれぞれ専用のグループが開きます(チップはプロバイダーとモデル、波は外部 AI ツールが読むフィードへ移動し、グループが表示位置までスクロールして点滅し、最初のコントロールにフォーカスが移ります)。

## 参照できるもの

- すべての入力は整えられます:制御文字の除去、パターンによるシークレットの伏字化、長さの制限、ランダムな区切りで囲み信頼できないデータとして宣言。回答は切り詰められ、リンクは無効化されます。
- 同じ単一のクリーナー(トークン、キー、アドレス内の認証情報、メールアドレス、IP アドレス、ホームフォルダー)が、このアシスタント、AI 向けフィード、エンドポイント、フックのすべてに使われます。パターンで動作します:リスクを下げますが、保証ではありません。プロバイダーへの呼び出しはリダイレクトに従わず(キーが別のアドレスに渡るため)、環境のプロキシ変数も使いません。このコンピューター上のサーバーは直接呼び出され、リモートのサーバーは `network.use_proxy` のときだけプロキシを経由します。
- 設定タブで、分析できるイベントの種類(`build`、`codeql`、`report`)、参照できるリポジトリ(空ならモニターが監視するもの)、回答の言語、1 日の呼び出し上限、サイズ上限を選べます。ボタンで接続をテストでき、ページには本日の呼び出し数が表示されます。


## アクションの提案と実行

- レベル 3(`ai.actions.enabled`):回答中のコマンドは、限定リストに一致する場合のみ残ります:`gh run rerun N --failed`、`gh run rerun N`、`gh issue close N`、`act -W FILE -j JOB`(最後のものは表示のみ)。表示されるコマンドは検証済みの要素から組み立て直したもので、モデルのテキストのコピーではありません。リポジトリと実行/issue 番号はモニターが既に監視しているものに限ります。
- レベル 4(`ai.actions.execute`、独立したスイッチ、既定オフ):各提案に確認ボタンがあり、ダイアログにコマンド全文が表示され、承認するまで何も実行されません。自分の `gh` ログインでシェルなしに実行され、1 時間に最大 `ai.actions.max_per_hour` 件、各試行はページに表示されるローカルログに記録され、2 回連続で失敗するとロック解除するまでアクションはロックされます。
- 意図的にリストに無いもの:ブランチの削除、プルリクエストのクローズやマージ、シークレットや設定に関わるすべて。

## プロバイダーのモデル

モデル名は自由入力ですが、モニターはプロバイダーからモデル一覧を読み取り、名前を照合できます。モデルやバージョンは頻繁に変わるため、モニターはモデル一覧を同梱しません。プリセットの例は古くなっている場合があります。

- **一覧。** 設定の「外部 AI」タブ、「モデルとモデルごとのデータ」ブロック: 「プロバイダーのモデルを読み込む」は、読み取り専用のリクエスト 1 回で一覧を読み取ります (OpenAI 形式サーバーの `/models`、Anthropic API の同等の一覧、Ollama の `/api/tags`)。キーはヘッダーで送られ、環境変数から読み取られ、保存されません。一覧を検索し、「このモデルを使う」で選びます。一覧は保存され、`ai.catalog.ttl_minutes` と `ai.catalog.max_requests_per_day` で制限されます。`ai.catalog.enabled` をオン (既定はオフ) にすると、設定したモデルが一覧から消えた (廃止または名称変更) ときにモニターが警告します。オフの間は、あなたが操作したときだけ読み取ります。
- **モデルごとのデータ。** コンテキストウィンドウ、100 万トークンあたりの入力・出力価格、ツール対応の有無は、プロバイダーが返した内容だけで埋められます。返されないものは「不明」のままです (数値を作ることはありません)。自分の値を入力することもでき、その値が優先されます。`ai.catalog.fit_context` をオン (既定はオフ) にすると、コンテキストウィンドウが分かっている場合に入力の上限を合わせます。
- **モデルのテスト。** 「このモデルをテスト」または `monitor_cli.py ai test --provider 名前 --model 名前` は、合成の障害 (リポジトリのデータは使いません) についてモデルに尋ね、遅延、トークン数、推定コスト、回答例を表示します。1 日の上限の 1 回分として数えられ、結果 (「テスト済み」とローカル日付) は表に保存されます。
- **コマンド。** `monitor_cli.py ai models [--refresh]` はモデルとデータを表示します。`ai doctor` は AI が応答しない理由 (キーの変数が未設定、不明なモデル、クォータ、ネットワーク) を説明し、キーは表示しません。
- **ルート。** `GET /api/ai/models` (保存済みの一覧、確認、表。読み取り専用) と、このコンピューターからのみ `POST /api/ai/models/refresh`、`POST /api/ai/models/test`、`POST /api/ai/models/data`、`POST /api/ai/doctor`。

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

## 推論より先に回答

`ai.answer_first`（オフ）。`<think>` ブロックを書くモデルでも、回答を先に、推論を 600 文字に短縮して後に表示します。CodeQL アラートの判定は 1 行目だけから読みます。回答の `finding_id`（`ai1:...`）は質問と整形済みデータから作られ、モデルが作り出すことはできません。

## 新しい失敗の自動分析

初期値はオフです（`ai.auto.enabled`、設定の *外部 AI* タブ）。プロバイダー、`ai.events` の `build`、アラートフィード（`ai_alerts.enabled`）が必要です。サイクルの後、有効化以降に開いた本物の実行アラートをそれぞれ一度だけ分析します。すでに失敗していたものは対象外です。上限は 1 サイクル `ai.auto.max_per_cycle`（3）、1 日 `ai.auto.daily_limit`（100）、リポジトリごと `ai.auto.repo_daily_limit`（10）、推定費用 `ai.auto.daily_cost_limit`（0.5）です。この呼び出しは `ai.daily_limit` に数えません（0 ならすべて停止）。`ai.cost_limit_daily` も適用されます。

回答は 5 項目です。原因、ファイルまたはステップ、対処、確信度（高、中、不明）、ログから写した 1 行。モニターは送った本文にその行があるか確認し、なければ *根拠なし* と表示します。回答は提案にすぎず、何も実行、マージ、クローズ、書き込みしません。比較のため、モデルなしでのモニターの判断も併記します。

同じ失敗（時刻、コミット、数値、フォルダーを除いたステップとエラー行）は一度だけ問い合わせ、共有するアラートはまとめて表示します。*役立った* か *役立たない* を投票します。10 票以上で `ai.auto.min_useful_percent`（60）未満なら、票を消すまで停止します。`ai.auto.propose_lessons` がオンなら、後のコミットで成功したときに教訓を提案し、承認した場合だけ書き込みます（`lessons.allow_write`）。

要求に応じた 1 件の分析は `monitor_cli.py ai explain --repo 名前 --run ID` か MCP ツール `ai_explain` です。画面は `GET /api/triage` を読みます。ほかのルートは `POST /api/triage/vote`、`POST /api/triage/lesson`、`POST /api/triage/explain` です。

送る内容は、リポジトリ、ワークフロー、ブランチ、ステップ、そのリポジトリの過去の失敗 `ai.auto.history`（5）件まで、失敗ログの抜粋（失敗内容を示す行、次に末尾）で、`ai.max_input_chars` 以内です。すべての質問と同じ除去処理と区切りを通り、データであって指示ではありません。

## アドバイザー: センチネルのすべての検出結果を支援

既定はオフです（`ai.advisor.enabled`、設定の「外部 AI」タブ）。オンにすると、センチネルの各タブに、すべての検出結果をまとめた枠が表示されます（30 リポジトリの同じ問題は 1 件）。「今すぐ」「近いうちに」「後でよい」の順に並び、対処方法が示されます。これはルールで行い、モデルも GitHub への追加の呼び出しも使いません。対象はセキュリティ警告、Actions の消費とリスク（急増、頻繁すぎる実行、予算、使われないのに有効な Actions）、停滞したビルド、待機中のリリースと署名、動かないプルリクエスト、遅い・不安定なワークフロー、衛生状態、モニター自体の健全性です。

モデルに問い合わせるのは、グループの「AI に聞く」を押したとき、または `ai.advisor.auto` による自動（1 サイクルに「今すぐ」のグループを最大 2 件）だけです。回答は時期、理由、対処を示します（セキュリティでは本物らしいかどうかも）。`ai.advisor.digest` は 1 日 1 回、起きたこと、対応が必要なこと、後でよいことを書きます。緊急の回答と要約は `ALERTS_BRIEF.md` にも載ります。

`ai.advisor.panels_off` でパネルを除外できます（a1, a3, a4, a5, a6, a7, a9, a10, a11, a12, a13, collab, security, delivery, supply, monitor）。上限: `ai.advisor.daily_limit`（20）、`ai.advisor.panel_daily_limit`（5）、`ai.advisor.daily_cost_limit`（0.2）、`ai.advisor.share_percent`（50）。当日の呼び出しか費用が `ai.daily_limit` または `ai.cost_limit_daily` のこの割合に達するとアドバイザーは停止し、失敗した実行とあなたの質問が優先されます。同じ検出結果は 1 週間再問い合わせしません。有用票が `ai.advisor.min_useful_percent`（60）を下回ると自動問い合わせを停止します。

読み取りと提案のみで、何も却下、クローズ、変更しません。送信内容は他の質問と同じフィルターと区切りを通ります。API: `GET /api/advisor`、`POST /api/advisor/ask`、`POST /api/advisor/vote`、`POST /api/advisor/digest`。

また、`ai.auto.changes`（オン）では、失敗した実行の解析に直近の成功以降のコミット件名とファイル名を渡します。MCP の `ai_explain` は呼び出しを消費するため `mcp_server.py --allow-ai` が必要です。

## AI のパネル

既定はオフ（`ai.panel.enabled`）。オンにすると **AI** タブ（アドレス `#ai`）に、モニターの AI の発言が残ります。新しい失敗した実行の分析、センチネルの指摘への助言、本日のまとめ、メッセージへの返答を新しい順に、機密情報を除いて、データフォルダーの 1 つのファイルに保存します。件数は `ai.panel.history`（100）、日数は `ai.panel.keep_days`（7）が上限です。本日の使用量と各上限を表示します。入力欄は自由チャット（`ai.chat.enabled`）を使います。返答が提案を残すことがあり、その採否は従来どおりアラートタブで人が決めます。パネル自体がモデルを呼び出すことはありません。API: `GET /api/aipanel`、`POST /api/aipanel/clear`。

`ai.panel.wall`（オフ）は壁画面 `/screen/ai` に表示し、`ai.panel.wall_write`（オフ）はそこにメッセージ入力欄を追加します（`POST /api/screens/ai`）。**オンにすると、その画面の前にいる人は誰でも書き込んで AI の呼び出しを消費できます。** 専用の上限 `ai.panel.wall_daily_limit`（1 日 10 回）があり、`ai.daily_limit` とコスト上限の内側で働きます。壁画面の入力は身元不明の人のデータとして扱います。モデルは匿名化した情報だけを読み（非表示のリポジトリは private-N で、数値のみで文章はなし）、できるのは読み取りだけです。そこから生じた提案には必ずパソコン側の人の承認が必要で、壁画面からは何も承認できません。

壁画面のリポジトリ名は `screens.show_repo_names` に従います。AI の文章は自由記述なので書き換えません。非表示のリポジトリ（非表示のものがある場合はアカウント全体）の情報に基づく内容や、その名前を含む内容は表示しません。この画面は切り替え表示には含まれません。
