<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](CONSOLE_TOOLS.md) | [🇪🇸 Español](CONSOLE_TOOLS_spa.md) | [🇫🇷 Français](CONSOLE_TOOLS_fra.md) | [🇮🇹 Italiano](CONSOLE_TOOLS_ita.md) | [🇩🇪 Deutsch](CONSOLE_TOOLS_deu.md) | [🇨🇳 简体中文](CONSOLE_TOOLS_zho.md) | **🇯🇵 日本語** | [🇵🇹 Português](CONSOLE_TOOLS_por.md)

# コンソールツール:ワークフロー Lint とターミナル表示

任意のコマンドラインツールが 2 つあります。モニター本体はパッケージを必要とせず、ターミナル表示は必要なときだけ Rich を使います。

## ワークフロー Lint:`bin/lint_workflows.py`

- `py -3 bin/lint_workflows.py [パス ...] [--json] [--fail-on info|warn|bad]` は push の前に `.github/workflows/*.yml` を検査します。パスを省略すると現在のフォルダーを見ます。ファイルを開くだけです。`--remote OWNER/REPO`(複数指定可)を付けると、クローンなしで `gh` 経由で GitHub からリポジトリのワークフローファイルを読み、読めない場合は理由(SSO 未承認、アクセス権なし)を表示します。
- `--remote OWNER/REPO --anon` は、`lint.anonymous_public` がオンのとき(既定はオフ)、公開リポジトリ(たとえば第三者のもの)を認証情報なしで読みます。ワークフローフォルダの一覧は匿名リクエストで、各ファイルは `raw.githubusercontent.com` から取得され、トークンの割り当てを消費しません。変更のないファイルは再読込されず、256 KiB を超えるファイルはスキップされ、非公開または存在しないリポジトリは「見つかりません」(「問題なし」ではない)と表示され、エアギャップのモニターは読み取りません。秘密を含むヘッダーは送信されません。
- ルール(設定タブ、サブタブ「ワークフロー Lint」で個別にオフにしたり重大度を変更できます):`unpinned_uses`(完全なコミット SHA で固定されていないアクション)、`permissions`(`permissions:` ブロックが無い、または `write-all`)、`secrets_in_clear`(トークンやキーのように見えるものがファイルに書かれている)、`injection`(第三者のテキストが `run:` スクリプトに埋め込まれている)、`pr_target`(プルリクエストのコードをチェックアウトする `pull_request_target`)。
- 任意ルール（有効にするまでオフ）: `no_timeout`（`timeout-minutes` のないジョブ）、`secrets_inherit`（再利用可能ワークフローの呼び出しでの `secrets: inherit`）、`own_action_main`（`@main` を追う自分のアカウントのアクション）、`permissions_top`（ジョブに独自の `permissions:` があるのにファイル先頭にない）。`unpinned_uses` はそのアクションが自分のものか第三者のものかを示し（`lint.own_owners`）、`lint.unpinned_own` で自分のものの重要度を下げたり非表示にできます。
- 各指摘には、規則、分類、行の範囲と桁、重大度、それとは別の確度、検出内容と期待される内容、短い抜粋(行に秘密が含まれ得る場合は空)、ファイルの他の部分を編集しても変わらないフィンガープリントがあります。`--json` はすべてを出力し、`--details` は各指摘の下に直し方とともに表示します。 ファイルが述べる内容(詳細、種類、名前)はどの形式でも安全に表示されます。テキストとテンプレートは制御文字、不可視文字、方向を変える文字を `\uXXXX` と書き、JSON はエスケープで書き、GitHub の注釈には決して含まれません。`--details` はルールを説明するページで終わり、自分で確認できます。`{link}` はテンプレートにそのページを渡し、注釈もそれで終わります。
- 情報用の規則 `archived_action`(オンにするまで無効。GitHub が必要):ファイルが使う GitHub のアクションや再利用可能ワークフローのうち、リポジトリが**アーカイブ済み**のものを、`lint.maintenance.inactive` をオンにするとさらに `lint.maintenance.inactive_years` 年(既定は 2)プッシュのないものも一覧にします。GitHub への問い合わせはアクションごとに 1 回です(コマンドラインでは `--check-actions` と `--inactive-years N`。モニターは自分の割り当てで読み、1 回のスキャンで最大 `lint.maintenance.max_calls_per_tick` 件、各回答を `lint.maintenance.refresh_seconds` 秒保持します)。知らせるだけで、常に情報レベルであり、`--fail-on` を失敗させることも終了コードを変えることもありません。GitHub に接続できないときはアクションを判定せず、それらについての通知も出さず、読み取れなかった件数を出力に示します。
- 指摘が `--fail-on`(既定 `bad`)に達すると終了コードは 1 になるため、push 前フックとして使えます。モニターがクローンを参照できる場合は、日次レポートにも 1 行追加します。`--remote` を使うとき、リポジトリを読めなかった場合(存在しない、トークンから見えない、SSO 未承認、ネットワークなし)や名前が `OWNER/REPO` でない場合は終了コードが 2 になります。読めなかったリポジトリが問題なしとして扱われることはありません。 指定したフォルダやファイルが存在しない場合や、読めないワークフローファイルがある場合も同様で、エラー出力にその名前が示され、他のファイルは引き続き確認され、終了コードは 2 になります。
- コードとしてのポリシー(`lint.policy.enabled`、既定はオフ):モニターは自身のフォルダーの `config/lint_policy.json` を適用し、解析対象のリポジトリのファイルは使いません。規則ごとの重大度と有効・無効、パターンに一致するリポジトリ用の上書き、理由付きの除外を指定できます。誤りが一つでもあるファイルは適用されず、リンターのパネルに理由が表示されます。例:`monitor/assets/examples/lint_policy.example.json`。
- シークレットらしく見える値は、出力も保存もされずに分類されます。既知のトークン形式や高エントロピーの長い文字列は重大(`bad`)、`placeholder`、`dummy`、`changeme`、`ci` のように読めるダミーは情報のみ、それ以外は警告で、`${{ secrets.X }}`、`${X}`、空の値は指摘になりません。指摘を黙らせるには、その行または直前の行にコメントを書きます:`# monitor-lint: ignore secrets_in_clear docker compose config 用のダミーのため`(ルール名または `all`)。または設定 `lint.ignore` に `リポジトリ:ファイル:ルール`(`*` 可)のパターンを並べます。


## ターミナル表示:`bin/tui.py`

- `pip install rich` の後、`py -3 bin/tui.py [--port 8765] [--refresh 5] [--once] [--theme dark|light]`。実行中のもの、赤のワークフロー、署名キュー、レポートのライブ表を、`127.0.0.1` で動いているモニターから読み取って描画します(GitHub の割り当ては使いません)。
- 読み取り専用で、再実行・クローズ・書き込みを行うキーはありません。Rich が無いときはインストール方法を表示してコード 3 で終了します。モニターとそのテストは Rich を必要としません。
- 対話型ターミナルアプリ `bin/tui_textual.py`(`pip install textual`。lite 版には `--lite` を付けます)は、設定タブで、一覧表示されるグループの単純な設定、**リスト**(項目をカンマで区切って入力:`a, b, c`)、数値の**マップ**(`name=3, other=5`)を編集できます。サーバーが各値を再度検証し、セキュリティのオプションはページでのみ変更できます。

## ワークフローリンターの攻撃ルール

実際の攻撃に関する任意のルールです。設定タブ（ワークフローリンターのサブタブ）か `lint.rules.<rule>.enabled` で有効にするまで、すべてオフです。ワークフローファイルの文章を読むだけで、何も呼び出さず、何も書き込みません。必要なものだけを有効にし、個々の検出は `# monitor-lint: ignore <rule>` で黙らせます。

`--use-settings`: actions_monitor.json の lint 設定 (任意ルール、リスト、除外) を適用します。指定しない場合は既定値を使います.

`--log FILE`: 実行ログ(ファイル、または標準入力の -)をログ用ルールで読みます。--use-settings とルールの有効化が必要です。複数のログには繰り返し指定します

`--ledger FILE`: ログで見たタグとブランチのコミットを記憶するファイル(mutable_ref_moved ルールに必要)。lint.ledger_file より優先されます

`--oidc-inventory`: OIDC でクラウドの認証情報を取得するワークフローのジョブを、信頼ポリシーが受け入れるべきサブジェクトとともに JSON で一覧表示します(検査も問い合わせもしません)

`--make-lock PATH`: PATH 以下のワークフローのロックファイル(.github/workflows.lock.json)を出力します。各アクションのコミットは参照自体、--log で渡したログ、または --resolve 指定時は GitHub から得ます

`--resolve`: --make-lock と併用し、他で解決できない参照のコミットとリポジトリ番号を GitHub に尋ねます(呼び出し上限内。エアギャップ環境では行いません)

- `hidden_unicode` (`lint.rules.hidden_unicode.enabled`): ファイル内の不可視文字や双方向制御文字. 削除してください。人とランナーが同じ内容を読める必要があります。
- `self_hosted_fork` (`lint.rules.self_hosted_fork.enabled`): セルフホストランナーがフォークのプルリクエストを実行する. プルリクエストには GitHub ホストのランナーを使うか、承認を必須にして使い捨てランナーを使ってください。
- `cache_poisoning` (`lint.rules.cache_poisoning.enabled`): キャッシュキーにフォークが操作できる文字列が入っている. キーはロックファイルと OS から作り、プルリクエストのブランチ名やタイトルは使わないでください。
- `fork_artifact` (`lint.rules.fork_artifact.enabled`): 別の実行の成果物を権限付きで使っている. 信頼できないものとして扱い、別の場所に展開して中身を確認し、決して実行しないでください。
- `unsafe_pr_checkout` (`lint.rules.unsafe_pr_checkout.enabled`): allow-unsafe-pr-checkout がプルリクエストのコードを取り込む. 削除するか、シークレットのない pull_request の実行に移してください。
- `bot_condition` (`lint.rules.bot_condition.enabled`): 条件がボット名を信用している. 直近の actor ではなく、プルリクエストを開いたユーザー（user.login）とイベントを確認してください。
- `input_injection` (`lint.rules.input_injection.enabled`): 実行の入力値がスクリプトに直接埋め込まれている. 値は env: で渡し、スクリプトでは変数を引用符で囲んでください。
- `env_file_write` (`lint.rules.env_file_write.enabled`): スクリプトが外部データを GITHUB_ENV か GITHUB_PATH に書き込む. 書き込む前に値を検証するか、ステップの出力を使ってください。
- `agent_surface` (`lint.rules.agent_surface.enabled`): AI エージェントやその設定が外部から操作されうる. エージェントには信頼できる文章だけを渡し、ワークフローから設定を書き換えないでください。
- `checkout_credentials` (`lint.rules.checkout_credentials.enabled`): checkout がトークンをリポジトリのフォルダーに残す. 後のステップで push しないなら persist-credentials: false を指定してください。
- `static_cloud_key` (`lint.rules.static_cloud_key.enabled`): OpenID Connect ではなく長期有効なクラウドキーを使っている. id-token: write と role-to-assume を使い、保存したキーを削除してください。
- `github_app_scope` (`lint.rules.github_app_scope.enabled`): GitHub App トークンが全権限、または失効されない. 必要な権限だけを指定し（permission-*）、トークンは失効させてください。
- `secret_in_command` (`lint.rules.secret_in_command.enabled`): シークレットがコマンドに直接埋め込まれている. env: か標準入力で渡し、コマンドの文字列には含めないでください。
- `secret_build_arg` (`lint.rules.secret_build_arg.enabled`): シークレットがイメージのビルド引数に渡されている. ビルド引数はイメージに残ります。ビルドシークレットを使ってください。
- `context_dump` (`lint.rules.context_dump.enabled`): 全シークレットまたはコンテキスト全体が出力される. 必要なシークレットだけを名前で指定し、コンテキストを丸ごと変換しないでください。
- `debug_access` (`lint.rules.debug_access.enabled`): デバッグセッションやリモートシェルが開いたままになる. 原因が分かったら、デバッグのステップや変数を削除してください。
- `publish_job` (`lint.rules.publish_job.enabled`): ジョブが保護環境なしで公開する、または同じジョブでビルドする. 公開ジョブに環境を設定し、ビルドはシークレットのないジョブで行ってください。
- `pipe_to_shell` (`lint.rules.pipe_to_shell.enabled`): ダウンロードしたものをそのままシェルで実行している. ファイルに保存し、ハッシュか署名を確認してから実行してください。
- `unpinned_image` (`lint.rules.unpinned_image.enabled`): コンテナーイメージがダイジェストで固定されていない. タグが移動しても変わらないよう、name@sha256:... の形で指定してください。
- `unlocked_install` (`lint.rules.unlocked_install.enabled`): ロックファイルに従わないインストール. ロックファイルからインストールし、依存はコミットに固定して、インストールスクリプトは省いてください。
- `masked_failure` (`lint.rules.masked_failure.enabled`): 失敗が隠れて実行が緑のままになる. continue-on-error や || true を外すか、後のステップで結果を確認してください。
- `write_unused` (`lint.rules.write_unused.enabled`): ジョブが書き込み権限を要求しているが、ステップは読み取りだけです. ジョブは読み取り権限のみにするか、書き込むステップを移してください。
- `static_publish_credential` (`lint.rules.static_publish_credential.enabled`): 保存した認証情報でパッケージを公開しています. id-token: write の信頼できる公開を使い、保存した認証情報を削除してください。
- `unmasked_secret` (`lint.rules.unmasked_secret.enabled`): シークレットを項目ごとに読み出すため、各部分がマスクされません. 値ごとに別のシークレットにするか、使う前にマスクしてください。
- `obfuscated_code` (`lint.rules.obfuscated_code.enabled`): エンコードされた文字列を復号して実行しています. スクリプトは読める形でリポジトリに置き、そのファイルを実行してください。
- `with_injection` (`lint.rules.with_injection.enabled`): アクションが実行する入力に外部テキストが埋め込まれています. 値は env: で渡し、変数を引用符で囲んでください。
- `privilege_escalation` (`lint.rules.privilege_escalation.enabled`): ステップがマシン上で必要以上のアクセスを開いています. --privileged、Docker ソケット、モード 777、パスワードなしの sudo を避けてください。
- `secret_egress` (`lint.rules.secret_egress.enabled`): シークレットを持つステップが別のホストへデータを送っています. 想定したホストか確認し、そのようなステップにシークレットを渡さないでください。
- `fork_code_with_secrets` (`lint.rules.fork_code_with_secrets.enabled`): 権限付きの実行が、シークレットのあるジョブにプルリクエストを取得します. 作業を分け、シークレットなしでビルドして別のジョブで使ってください。
- `moving_pr_ref` (`lint.rules.moving_pr_ref.enabled`): 承認後に移動し得るプルリクエスト参照をチェックアウトしています. レビューしたコミットの SHA を指定して取得してください。
- `no_concurrency` (`lint.rules.no_concurrency.enabled`): 公開するワークフローに同時実行グループがありません. 公開が重ならないように concurrency グループを追加してください。
- `deprecated_runner_syntax` (`lint.rules.deprecated_runner_syntax.enabled`): 廃止された、または危険なワークフローコマンドを使っています. GITHUB_OUTPUT、GITHUB_STATE、GITHUB_ENV、GITHUB_PATH に書き込んでください。
- `adhoc_install` (`lint.rules.adhoc_install.enabled`): バージョンもマニフェストもなく名前だけでパッケージを入れています. 固定バージョンでマニフェストに記載するか、バージョンを指定してください。
- `tainted_output` (`lint.rules.tainted_output.enabled`): 外部テキストを含む出力をスクリプトで使っています. 出力は env: で渡し、変数を引用符で囲んでください。
- `build_of_fork_code` (`lint.rules.build_of_fork_code.enabled`): プルリクエストのコードを権限付きでビルドまたは実行しています. シークレットのない pull_request 実行でビルドしてください。
- `mutable_remote_code` (`lint.rules.mutable_remote_code.enabled`): スクリプトがブランチや最新リリースのファイルを読んでいます. コミットやバージョンの URL を使い、ダイジェストを確認してください。
- `unsigned_release` (`lint.rules.unsigned_release.enabled`): 署名も証明もなくリリースを公開しています. ファイルに署名するか、ビルドの証明を追加してください。
- `app_key_in_pr` (`lint.rules.app_key_in_pr.enabled`): GitHub App の秘密鍵がプルリクエスト実行から届きます. プルリクエストが届かない保護された環境に鍵を置いてください。
- `sha_without_version` (`lint.rules.sha_without_version.enabled`): バージョン注記なしでアクションがコミットに固定されています. コミット SHA の後ろにバージョンをコメントで書いてください。
- `broad_trigger` (`lint.rules.broad_trigger.enabled`): トリガーが必要以上のイベントで起動します. branches か types で絞ってください。
- `unknown_needs` (`lint.rules.unknown_needs.enabled`): ジョブが存在しないジョブを待つか参照しています. needs には実在するジョブを書き、参照するジョブはすべて needs に追加してください。
- `unknown_step_ref` (`lint.rules.unknown_step_ref.enabled`): 式がジョブにないステップを参照しています. そのステップに id を付けるか、式の名前を直してください。
- `duplicate_step_id` (`lint.rules.duplicate_step_id.enabled`): ジョブ内の 2 つのステップが同じ id を持っています. ステップごとに別の id を付けてください。
- `invalid_cron` (`lint.rules.invalid_cron.enabled`): このままでは GitHub が守れないスケジュールです. 正しい 5 つのフィールドを使い、実行の間隔を 5 分以上あけてください。
- `outdated_action` (`lint.rules.outdated_action.enabled`): よく使われるアクションが廃止された Node を使うバージョンです. アクションの現行のメジャーバージョンに移してください。
- `typosquat_action` (`lint.rules.typosquat_action.enabled`): アクションの所有者名またはリポジトリ名が有名なものと 1 文字違いです. 信用する前に所有者名とリポジトリ名を 1 文字ずつ確認してください。
- `forbidden_action` (`lint.rules.forbidden_action.enabled`): リストで許可されていないアクション. 許可されたアクションを使うか、確認のうえ lint.actions.allowed に追加してください。 (`lint.actions.allowed`, `lint.actions.forbidden`)
- `cache_write_privileged` (`lint.rules.cache_write_privileged.enabled`): 特権または公開を行う実行がキャッシュに書き込みます. そこではキャッシュを読み取り専用にする (cache-mode: read または lookup-only: true) か、使わないでください。
- `unnamed_definition` (`lint.rules.unnamed_definition.enabled`): 名前のないワークフローまたはジョブ. 何をするかが分かる名前を付けてください。
- `dynamic_vars` (`lint.rules.dynamic_vars.enabled`): 変数名が実行時に組み立てられています. vars を添字で引かず、読む変数を名前で指定してください。
- `escalation_pair` (`lint.rules.escalation_pair.enabled`): 外部者が起動できるイベントに、書き込み権限と保存済みシークレットが同時にあります. 分割してください。外部向けはシークレットも書き込み権限もなし、特権部分は承認の後にします。
- `dependabot_exec` (`lint.rules.dependabot_exec.enabled`): Dependabot が更新対象パッケージのコードを実行できます. insecure-external-code-execution を deny にしてください。
- `repo_jacking` (`lint.rules.repo_jacking.enabled`): アクションの所有者が存在しないか、リポジトリ名が変わっています. 現在その名前を持つのが誰かを確認し、本来のリポジトリをコミットで固定してください。
- `ref_version_mismatch` (`lint.rules.ref_version_mismatch.enabled`): 固定したコミットがコメントのバージョンと一致しません. そのタグのコミットを固定するか、コメントを直してください。
- `impostor_commit` (`lint.rules.impostor_commit.enabled`): 固定したコミットがタグ・ブランチ先端・既定ブランチのいずれにもありません. フォークにしか存在しない可能性があります。公開されたタグのコミットを固定してください。
- `false_green` (`lint.rules.false_green.enabled`): 嘘をつく可能性のある成功表示です。失敗を無視するコマンド、オプション、または最後のジョブがあります. 失敗がステップの結果に反映されるようにするか、依存するジョブの結果を読み取ってください。
- `artifact_retention` (`lint.rules.artifact_retention.enabled`): 公開を行うワークフローが成果物を既定の期間のまま保存しています. アップロードするすべての成果物に retention-days を指定してください。
- `image_registry` (`lint.rules.image_registry.enabled`): 公開を行うワークフローが許可されていないイメージレジストリを使っています. 許可されたレジストリを使うか、lint.allowed_registries に追加してください。
- `workflow_owners` (`lint.rules.workflow_owners.enabled`): ワークフローの変更を確認するコードオーナーがいません. CODEOWNERS で .github/ にオーナーを割り当て、レビューを必須にしてください。
- `bot_automerge` (`lint.rules.bot_automerge.enabled`): ワークフローが、チェックを待たず更新の種類も限定せずにボットのプルリクエストをマージします. 必須チェック付きの自動マージを使い、--admin は使わず、更新の種類で限定してください。
- `moving_tag` (`lint.rules.moving_tag.enabled`): アクションが、設計上移動するタグやブランチで指定されています. コミット、少なくとも公開済みのバージョンに固定してください。
- `tag_pin` (`lint.rules.tag_pin.enabled`): すべてダイジェスト固定: アクションがコミットに固定されていません. コミットに固定してください。タグ指定が必要なアクションは lint.tag_required に登録します。
- `package_registry` (`lint.rules.package_registry.enabled`): リポジトリのパッケージマネージャーに安全でないレジストリ設定があります. https を使い、トークンは環境から渡し、インデックスは一つにしてください。
- `package_lifecycle` (`lint.rules.package_lifecycle.enabled`): パッケージのインストール時にコードを実行するファイルがリポジトリにあります. 実行内容を確認し、可能な場合はスクリプトを無効にしてインストールしてください。
- `package_cooldown` (`lint.rules.package_cooldown.enabled`): パッケージマネージャーが公開直後のバージョンをそのまま取り込みます. 設定でリリースの最小経過日数を指定してください。
- `lockfile_integrity` (`lint.rules.lockfile_integrity.enabled`): ロックファイルがないか、その中のパッケージにチェックサムがありません. すべてのパッケージにチェックサムがあるロックファイルを https で取得して保持してください。
- `versioned_binary` (`lint.rules.versioned_binary.enabled`): コンパイル済みバイナリがリポジトリに保存されています. CI でビルドするか、sha256 を付けて lint.allowed_binaries に登録してください。
- `sts_policy` (`lint.rules.sts_policy.enabled`): octo-sts の信頼ポリシーが広すぎる、書き込みを許可している、または利用するワークフロー用が存在しません. subject を正確に指定し、必要な権限だけを与え、使う ID ごとにポリシーを用意してください。
- `self_repository` (`lint.rules.self_repository.enabled`): ワークフローが自分のリポジトリを完全名と参照で呼び出しています. 同じコミットが実行されるように ./パス の形式を使ってください。
- `dependabot_cooldown` (`lint.rules.dependabot_cooldown.enabled`): Dependabot が公開直後のバージョンを提案します. dependabot.yml の各エコシステムに cooldown を追加してください。
- `evil_merge` (`lint.rules.evil_merge.enabled`): マージコミットが競合のないファイルを変更しています. マージが追加した内容を確認し、実際の変更はレビュー済みのコミットに移してください。
- `compromised_action` (`lint.rules.compromised_action.enabled`): 侵害されたことが知られているアクションです. 自分で確認したコミットに固定するか置き換え、実行で読めたシークレットを更新してください。
- `advisory_action` (`lint.rules.advisory_action.enabled`): アクションのこのバージョンにはセキュリティ勧告が公開されています. 勧告が示す修正版に移行し、指示があればシークレットを更新してください。
- `composite_action` (`lint.rules.composite_action.enabled`): 複合アクションが内部で固定されていないアクションを使っています. 内部の参照を固定しているアクションを選ぶか、作者に依頼してください。
- `fresh_action` (`lint.rules.fresh_action.enabled`): 数日前に公開されたばかりのアクションのバージョンです. 待機期間を過ぎてから採用し、コミットで固定してください。
- `missing_action` (`lint.rules.missing_action.enabled`): 参照先にアクションがないか、アクションのリポジトリが移動しています. 現在の所有者とリポジトリ、action.yml を含む参照を指定してください。
- `lint.scripts.enabled`: `hidden_unicode` がオンのとき、実行されるスクリプトと `.github` 配下のスクリプトも読みます。
- `no_actions_updates` (`lint.rules.no_actions_updates.enabled`)：リポジトリのアクションを最新に保つ仕組みがありません。.github/dependabot.yml に github-actions の項目を追加するか、Renovate を使ってください
- `unknown_key` (`lint.rules.unknown_key.enabled`)：この場所で GitHub が知らないキーがあります。キーの綴りとインデントを確認してください
- `invalid_matrix` (`lint.rules.invalid_matrix.enabled`)：GitHub が展開できない matrix です。各軸に空でないリストを指定し、exclude には存在する軸だけを使ってください
- `invalid_glob` (`lint.rules.invalid_glob.enabled`)：このままでは一致しないブランチまたはパスのフィルターです。パターンを直してください。フィルターと -ignore 形式を併用せず、否定だけを指定しないでください
- `action_metadata` (`lint.rules.action_metadata.enabled`)：自分のアクションの action.yml が不完全か古くなっています。name、description、対応する runs.using を指定してください。複合アクションの run ステップには shell が必要です
- `context_unavailable` (`lint.rules.context_unavailable.enabled`)：このキーでは GitHub が提供しないコンテキストです。コンテキストが使えるキーに値を移すか、env や outputs で渡してください
- `unknown_function` (`lint.rules.unknown_function.enabled`)：GitHub に存在しないか、このキーでは使えない関数です。名前を確認してください。状態関数は if:、hashFiles はステップで使います
- `lint.evaluate.enabled`: ファイルに書かれた条件と matrix の値により、起こり得ないインジェクション指摘を除きます。
- `unreachable_job` (`lint.rules.unreachable_job.enabled`)：ワークフローのどのイベントでも開始できないジョブです。if: か依存先のジョブを直すか、削除してください
- `attack_path` (`lint.rules.attack_path.enabled`)：部外者がトリガーからシークレット、書き込みトークン、ランナーまで到達する経路があります。どこかを断ち切ってください。ジョブに関門を置く、相手の内容を取り込まない、到達先をなくす
- `lint.simulate.enabled`: 部外者が通れない関門の先の指摘は情報扱いになります。
- `--questions` はジョブごとに、誰が起動できるか、誰の内容を取り込むか、実行されるかを、証明済み・推定・不明の別で表示します。
- `reusable_call` (`lint.rules.reusable_call.enabled`)：再利用ワークフローの呼び出しが宣言と一致しません。宣言された入力とシークレットだけを渡し、必須のものを指定し、workflow_call を持つファイルを呼び出してください
- `undeclared_reference` (`lint.rules.undeclared_reference.enabled`)：宣言していない入力やシークレットをワークフローが参照しています。workflow_call か workflow_dispatch で宣言するか、名前を直してください
- `unknown_with` (`lint.rules.unknown_with.enabled`)：with: がアクションの宣言していない入力を渡しています。そのアクションの action.yml にある入力を使ってください
- `--uses` は `uses:` ごとに記録（形式、ref、固定方法、バージョン注記）を表示します。行単位で読むため、アンカーやフロー形式で作られた `uses:` は見えません。
- `lint.local_actions.enabled`: ワークフローが使う複合アクションも有効なルールで読みます。
- `lint.actions_table.enabled`: `config/lint_actions.json` = `{"version": 1, "oldest_major": {"owner/name": 3}}`.
- `actionlint` (`lint.rules.actionlint.enabled`)：actionlint の指摘（このコンピューターにインストール済み）。actionlint のコードの説明に従ってください
- `zizmor` (`lint.rules.zizmor.enabled`)：zizmor の指摘（このコンピューターにインストール済み）。zizmor のコードの説明に従ってください
- `shellcheck` (`lint.rules.shellcheck.enabled`)：shellcheck の指摘（このコンピューターにインストール済み）。shellcheck のコードの説明に従ってください
- `--startup` は開始しなかった実行（STARTUP_FAILURE）向けで、妥当性ルールだけをすべて実行します。
- `lint.strict_config.enabled`: 誤記された安全設定や無効・暴走するパターンを黙って捨てず指摘します。
- `image_index_digest` (`lint.rules.image_index_digest.enabled`): イメージのダイジェストがタグのインデックスではなく 1 つのプラットフォームのものです. 各アーキテクチャが自分のイメージを見つけられるよう、(タグの) インデックスのダイジェストを固定してください。
- `image_stale_digest` (`lint.rules.image_stale_digest.enabled`): イメージのタグが別のイメージを指しているか、レジストリにそのダイジェストがもうありません. タグのダイジェストを読み直して固定を更新するか、まだ存在するイメージを選んでください。
- `executed_sha` (`lint.rules.executed_sha.enabled`): 実行がタグまたはブランチでアクションを取得しました。ログに実際に動いたコミットが記録されています. 示されたコミットにアクションを固定し、バージョンをコメントに書いて、そのコミットを一度確認してください。
- `mutable_ref_moved` (`lint.rules.mutable_ref_moved.enabled`): タグまたはブランチが、前回読んだ実行時とは別のコミットに解決されました. 攻撃の可能性として扱ってください。2つのコミットを比較し、確認した方に固定し、それらの実行が読めたシークレットを更新してください。
- `unresolved_action` (`lint.rules.unresolved_action.enabled`): 実行がアクションを見つけられませんでした。ログに理由があります(存在しない参照、移動または消えたリポジトリ). 現在の所有者とリポジトリ(移動先はログか GitHub で分かります)と、存在する参照を指定してください。なくなった場合はアクションを置き換えてください。
- `oidc_exchange` (`lint.rules.oidc_exchange.enabled`): 実行が OIDC トークンをクラウドと交換できませんでした。ログにプロバイダーと失敗の種類があります. 次の3点を合わせて確認してください。ジョブの id-token: write、audience、信頼ポリシーのサブジェクト(送信されたものはログに出ます)。
- `oidc_identity` (`lint.rules.oidc_identity.enabled`): ジョブが OIDC でクラウドの認証情報を取得しますが、サブジェクトが環境ではなくブランチまたはプルリクエストだけです. ジョブに必須レビュアー付きの環境を設定し、信頼ポリシーが repo:OWNER/REPO:environment:NAME だけを受け入れるようにしてください。
- `oidc_untrusted_action` (`lint.rules.oidc_untrusted_action.enabled`): サードパーティのアクションが、クラウドの ID トークンを要求できるジョブで、コミット固定なし、または信頼する所有者なしで実行されます. アクションを完全なコミットで指定し、確認したら所有者を lint.cloud_trust_owners に記載してください。何もブロックされず、その他は報告されるだけです。
- `oidc_subject` (`lint.rules.oidc_subject.enabled`): ジョブが OIDC でクラウドの認証情報を取得しますが、外部の人が起動できるイベントでも同じファイルが動くか、トークン権限がファイル全体に与えられています. id-token: write は必要なジョブだけに与え、そのジョブを環境で保護し、クラウドの認証情報を取得するファイルから外部の人が起動できるイベントを外してください。
- `phone_home_action` (`lint.rules.phone_home_action.enabled`): アクションが実行に関するデータを作成元のサービスへ送信します. その送信先が自分の選択であることを確認してください。送信内容を読み、受け入れるアクションを lint.phone_home_allowed に書いてください。 タグを移動して元のアクションに合わせているコピーは `lint.phone_home_mirrors` に書きます。コミットでない参照は種類 `mirror` で報告されます。
- `workflow_lockfile` (`lint.rules.workflow_lockfile.enabled`): ワークフローのロックファイルがないか、ワークフローが使うものと一致しません. lint-workflows --make-lock で .github/workflows.lock.json を作り、プルリクエストでレビューし、アクションが変わったら更新してください。
  種類(`kind`): `no_token_permission`、`trust_denied`、`provider_missing`、`audience_mismatch`、`permission_denied`、`token_expired`。プロバイダー(aws、azure、gcp、octo-sts)と実行が送ったサブジェクトは詳細に入ります。


## データを送信するアクション(`phone_home_action` の内蔵表)

| アクション | ホスト | 送信されるもの | ライセンス | 出典 |
|---|---|---|---|---|
| `step-security/harden-runner` | stepsecurity.io | 実行がネットワークとファイルで行うこと(サービスの Insights ページ用) | Apache-2.0 | https://github.com/step-security/harden-runner |
| `codecov/codecov-action` | codecov.io | カバレッジレポートとコミットのデータ | MIT | https://github.com/codecov/codecov-action |
| `coverallsapp/github-action` | coveralls.io | テストスイートのカバレッジデータ | MIT | https://github.com/coverallsapp/github-action |
| `getsentry/action-release` | sentry.io | リリースと、指定時はソースマップ | Apache-2.0 | https://github.com/getsentry/action-release |
| `ossf/scorecard-action` | securityscorecards.dev | 分析結果(`publish_results: true` の場合のみ) | Apache-2.0 | https://github.com/ossf/scorecard-action |

ライセンスは GitHub がアクションのリポジトリについて示すもの、出典はそのページです。この表は既知の例の一覧であり、検査ではありません。載っていないアクションが安全だという意味ではありません。


**自分で書いていないリポジトリ。** `actionlint`、`zizmor`、`shellcheck` は PATH の絶対パスのフォルダーだけから探し、現在のフォルダーやリポジトリ内からは実行しません（Windows では `.exe` のみ）。トークンなどの認証情報は渡さず、リポジトリの設定ファイルは無視します。有効になるのは名前を指定した場合（`--select`）か設定だけで、`--init` では有効になりません。git はローカル設定のプログラムを無効にして実行します。フォルダーの外へ出るリンクはどこにも渡しません。繰り返しが同じ文字列を取り合う正規表現（`\s*\s*x`、`.*a.*b`）は拒否します。`pr_target` ルールは引用符付きの `"on":`、`refs/pull/N/merge`、プルリクエストの `git fetch`／`gh pr checkout` も検出します。読み取りの失敗や、有効なのに実行できなかったルール（隔離モード、または `--check-actions` なし）があると判定は `unknown`、終了コードは 2 です（情報のみのルール `archived_action` は読み取れなかったものを伝えるだけです）。このトークンに GitHub が見せない参照は `not_visible` です。ロックファイルは `sha_moved`（タグやブランチが今は別のコミットを指す）と `ref_gone` も報告します。

## ワークフローのロックファイル(`workflow_lockfile`)

ファイルは `.github/workflows.lock.json`(JSON、最大 512 KiB)です。`lint-workflows --make-lock PATH` で出力できます。リポジトリに置き、コードと同じようにレビューしてください。このファイルの形式は暫定の独自形式で、公式の形式ができるまでの間のものです。

```json
{"format": 1, "locked_at": "YYYY-MM-DD", "actions": {"owner/action@v4": {"sha": "<40 hex>", "repo_id": 123456}}}
```

`format` は 1。`locked_at` は作成または更新した日。`actions` の各キーは `uses:` の書かれたとおりの文字列(小文字。フォルダ内のアクションや再利用可能ワークフローのパスを含む)。`sha` は参照が指していたコミット。`repo_id`(任意)はリポジトリ番号で、名前変更では変わらず、別の人がリポジトリを削除して作り直すと変わります。

ルールは次を報告します。`missing`(外部アクションがあるのにファイルがない)、`unreadable`、`unlocked`(ファイルにない `uses:`)、`sha_moved`, `ref_gone`, `sha_mismatch`(コミットの参照が別のコミットを示す)、`bad_entry`、`stale`(`lint.lock_max_age_days` より古い)、`unowned`(CODEOWNERS がファイルを含まない)、そして `lint.online.max_calls` の範囲で GitHub に尋ねた場合の `repo_changed` と `repo_gone`(リポジトリ番号がファイルと異なる)。

## ルール `container_input_name`：コンテナーアクションのハイフン付き入力

オプション（`lint.rules.container_input_name.enabled`、既定はオフ、重大度 `warn`）。コンテナーで動くアクション（`action.yml` の `runs.using: docker`）を持つリポジトリで、ハイフン付き入力の落とし穴を探します。GitHub は `fail-on-findings` をプログラムに `INPUT_FAIL-ON-FINDINGS`（ハイフンのまま）として渡すため、`INPUT_FAIL_ON_FINDINGS` を読むスクリプトは値を受け取れず、警告だけのモードが静かに機能しなくなります。検出結果にはスクリプト、行、入力名が示されます。シェルはハイフンで名前を切るため、シェル形式の `$INPUT_FAIL-ON-FINDINGS` も指摘します。値は `printenv` または使用言語の環境変数から読んでください。

## リンターの安全性

ユーザーの正規表現は、200 文字を超える場合、繰り返しグループを繰り返す場合、選択肢を繰り返す場合、後方参照を使う場合、繰り返しが 5 個を超える場合は拒否されます。`lint.ignore` の誤った項目はモニターが知らせます。解析対象フォルダーの外へのリンクであるワークフローファイルは読みません。

## 感度と信頼度

`--sensitivity auditor`（既定）はすべて表示し、`pedantic` は信頼度の低いものを、`regular` は情報レベルも除きます。`--min-confidence medium` で下限を指定します。ポリシーファイルでは `sensitivity`、`min_confidence` です。

## 無視とフィルター

`--ignore ci.yml:unpinned_uses:6` は 1 か所を、`--exclude-path 'release*'` はファイルを、`--exclude-message 'actions/'` は本文で指摘を除外します。コメント行 `# monitor-lint: ignore-file no_timeout` はファイル全体で規則を無効にします。

## ベースライン

ノイズなしで導入できます。最初に `--write-baseline lint_baseline.json`、以後は `--baseline lint_baseline.json`。他の場所を編集しても指摘は識別されます。

## 安全な除外

ポリシーファイルの `"never_suppress": ["secrets_in_clear"]` は、コメント・除外・フィルターに関係なく規則を表示し続けます。`"exempt_topics"` はトピックの一覧です。先に `--preview-ignore ':release*:*'` で確認できます。

## 規則グループ

グループは `supply_chain`、`permissions`、`secrets`、`injection`、`triggers`、`reliability`、`maintenance` です。例: `--group secrets --breakdown`。

`lint_workflows.py` のその他のオプション： `--check-with` (with: をアクションの action.yml と照合する。外部アクションの分は gh で読む（最大 20 回）)；`--never-suppress RULE` (フィルターやベースラインで隠せない規則)；`--exempt-topic TOPIC` (--remote 使用時、このトピックを持つリポジトリを省略)；`--skip-group GROUP` (この規則グループを除外)。

## はじめに

`--list-rules` は全規則を表示し、`--select injection --select pr_target` はそれだけを実行します。`--repos-file repos.txt` は複数リポジトリを読み、`--init lint_policy.json` は最初のポリシーを書き出します。

## 出力形式

ワークフロー内の `--format github` は行に注記します。`--template '{file}:{line} {rule}'` で独自の行を作れます。`--policy-schema > lint_policy.schema.json` はエディターを補助します。

## 要約とプルリクエスト

`--summary` は実行内容を説明します。PR の検査では `--changed-from origin/main`。git が比較できない場合は終了コード 2 で、問題なしにはなりません。

## ファイルの取得元

`--root-aware` でサブフォルダーから実行できます。`--branches main --branches release` はそれらのブランチも読み（ローカル git、ネットワークなし）、指摘に `branches` を示します。アンカー `&name` は自身の行で判定し、`*name` の使用箇所は `alias_lines` に出ます。

## 起動できる者とレポートの差異

分類: `outsider`、`privileged`、`scheduled`、`manual`、`code`。`--trigger-class privileged` はそのイベントで起動するワークフローだけを表示します。`--report today.json` のあと `--explain-diff yesterday.json today.json` で変更点と理由が分かります。

## 独自規則

`lint.policy.enabled` と `lint.rules.custom.enabled` をオンにし、`config/lint_policy.json` に `"custom": [{"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "ランナーイメージを固定"}]` と書きます。パターンは 1 行に対する単純な式で、危険なものは理由付きで拒否されます。AI が規則を解釈することはありません。

## 判定と助言モード

`--decision` は `clear`（警告に達するものなし）、`review`（警告あり）、`block`（重大な指摘あり）、`unknown`（読めなかったものがあり断定しない）のいずれかを出力します。`--advisory` は出力して常に終了コード 0 で終わります。導入時に使えます。

## ワークフロー読み取り部のファズ

`py -3 tools/fuzz_lint.py --seed 1234 --rounds 300` は毎回同じ奇妙な入力を再生し、最初の失敗のシードとラウンドを示して止まります。カバレッジ誘導ファザーは `fuzz_one(data)` を使い、そのファイルは `.clusterfuzzlite/` にあります。

数千個の空白の行は線形時間で読まれます。ファズにより、`uses:` の検索に数秒かかっていたことが分かりました。
