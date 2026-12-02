<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

# 詳細機能(すべて既定でオフ)

このページの内容は、*設定 > 詳細設定*(または `actions_monitor.json`)でオンにするまで**オフ**です。モニターに誰が到達できるか、GitHub で何ができるかを決めるキーはセキュリティオプションとして印が付いています。必要なものだけオンにしてください。

## ネットワークで待ち受け

既定ではページは `127.0.0.1` でのみ応答します。`listen.network` をオン(再起動が必要)にすると `listen.host` でも待ち受けます。このPCのプライベートアドレス(Tailscale などの VPN が割り当てる `100.64.0.0/10` の範囲も可)、または全インターフェースを表す `0.0.0.0` です。公開アドレスは拒否されます。

- **すべてのリクエストにアクセストークンが必要**です(Cookie、`X-Monitor-Access` ヘッダー、または `Authorization: Bearer`)。トークンは `listen.token_env` で指定した環境変数の値(16文字以上)で、無い場合は起動のたびにランダムなトークンが作られ、コンソールに一度だけ表示されます。そこに表示されたアドレスを一度開くと Cookie が設定され、きれいなアドレスに移動します。
- ページの使い捨てトークンは強制され、モードがオンの間は全タブに赤いバーが表示され、`listen.*`、`github_token.*`、`act.*`、`github_actions.*` のキーはこのPC自身からのみ変更できます。
- `listen.allowed_hosts` はページを開ける名前の一覧です(DNSリバインディング対策)。
- **インターネットに公開する場合（まずプライベートネットワーク）。** `listen.allowed_networks` はモニターに接続してよいアドレスを制限します（空 = すべて。プロキシの背後では `listen.trusted_proxy` が必要）。誤ったトークンはアドレスをロックし（`listen.max_failed_attempts`）、誤ったトークン、ロック、リスト外のアドレスはすべて、同じアドレスにつき1分に1回、アクセス監査（`auth_audit.jsonl`。トークンは含みません）に記録されます。`monitor_cli.py doctor` は公開の行の末尾に `verdict: OK` または `verdict: RISK (コード)` を示し、モニターも起動時に同じことを伝えます。プライベートネットワーク（VPN）かトンネルを優先してください。長いランダムなトークンを使った HTTPS プロキシ背後の開放ポートは最後の手段です。
- **リスク。** 通信は暗号化されないHTTPです。ネットワークを盗聴できる人はトークンとデータを読めます。信頼できるネットワークでのみ使うか、HTTPS のリバースプロキシを前に置いてください(`DEPLOYMENT.md` を参照)。インターネットには絶対に公開しないでください。LITE版はこのPCの外では待ち受けません。
- **HTTPS。** 自分の証明書と鍵(`listen.tls_cert_file`、`listen.tls_key_file`)を指定すると、モニター自身が HTTPS を提供します。プロキシが HTTPS を担当する場合は `listen.secure_cookie` を設定してください。どちらの場合も、ブラウザーは変更のたびに `Origin: https://ホスト:ポート` を送り、検査はセッションのスキームだけを受け付けます(別のスキーム、別のホスト、別のポート、不正な形式のオリジンは拒否)。ブラウザーが使うアドレスにはモニターのポートが含まれている必要があります。ただし、既定の 443 番で `Host` と `Origin` をポートなしで転送する HTTPS プロキシの後ろでは、その公開名を `listen.proxy_public_host` に指定してください(ホスト名のみ、既定は空)。HTTPS のときだけ有効で、ポートなしで受け付けるのはその名前だけであり、変更できるのは同じコンピューターからだけです。
- **POST でセッションを開く。** `?access=` 付きのアドレスの代わりに、JSON `{"token": "..."}` を付けて `POST /api/access` を送れます。トークンはアドレスバー、履歴、ログに残らず、Cookie は応答で返ります。`?access=` 付きのアドレスは非推奨です。既定では拒否され(受け付けるには `listen.query_access` をオンにします)、受け付ける場合も `GET` のときだけ有効ですが、トークンは履歴・ログ・`Referer` に残り、モニターは `Deprecation` ヘッダーで応答します。オフのまま(既定)なら、セッションは `POST /api/access` またはヘッダー `X-Monitor-Access` でのみ開けます。`listen.host` が `0.0.0.0` のとき、設定の上部に赤いバーで警告します。スキーマが secure とするすべての設定(`listen.*`、`github_token.*`、`act.*`、`github_actions.*` だけでなく、Webhook、AI アクション、通知、OpenTelemetry、ミラー、ランナー、出力も)は、そのコンピューター自身からのみ変更できます。
- **ネットワークで待ち受けるときの最初の手順。** `listen.query_access` を既定どおりオフのままにし (トークンがアドレス・履歴・ログに残らなくなります。セッションは `POST /api/access` またはヘッダーで開きます)、その前に HTTPS (`listen.tls_cert_file` の証明書または HTTPS プロキシ) か VPN を置いてください。古いアドレスをオンにしてネットワークモードを始めると、コンソールが同じ注意を表示します。

## チームモード：ユーザーとロール

既定ではオフです。1人でログインなしにモニターを使います。`auth.enabled` をオンにしても（再起動不要）、最初の管理者が作成されるまでは何も変わりません。lite 版にログインはありません。

- **最初の管理者。** モニターを実行しているコンピューターで `/login` を開いて作成します（そのコンピューターからのみ、1回だけ。プロキシ経由のリクエストは拒否されます）。またはコンソールで `python -m github_actions_monitor.security.auth_cli create-admin 名前 --password-env 変数名`（パスワードはコマンドラインに入れません）。以降、ページはログインを求めます。同じツールの `reset-password` と `revoke` で、失われた管理者パスワードを復旧できます。
- **ロール。** `viewer` は閲覧（すべての GET）、`maintainer` は動作モードの変更も可能で、アラートのミュートと確認応答はモニターのあるコンピューターからのみ（ネットワーク経由は不可）、`admin` は設定、ユーザー、GitHub や外部に到達しうるすべての変更も可能です。一覧にないルートは admin 以外すべて閉じられます。各ユーザーには閲覧できるアカウントの一覧もあります（admin はすべて）。`?account=` や `X-Account-Id` で他のアカウントを要求すると、API でもエクスポートでも 403 `account_scope` を返します。 `account` を複数回指定したリクエストは 400 `account_repeated` を返します。アカウントは一度だけ決定され、判定されるものと提供されるものは同じです。
- **セッション。** ブラウザーは Cookie `monitor_session`（HttpOnly、SameSite=Strict、HTTPS では Secure）と、すべての POST が送る CSRF トークン（`X-CSRF-Token`、ログインと `/api/auth/me` が返します）を受け取ります。スクリプトやアプリは `{"client": "api"}` で `POST /api/auth/login` を呼び、得たトークンを `Authorization: Bearer msn_...` で送ります（`auth.allow_bearer` がオンの間だけ有効。既定ではオフ）。ページの使い切りトークン（`session_guard`）はセッションに加えて引き続き必要です。
- **パスワード。** ソルト付き scrypt ハッシュとしてのみ保存され、`auth.min_length` 文字以上が必要です。誤ったパスワードが `auth.max_failed_logins` 回に達すると、そのユーザーは `auth.lockout_minutes` 分ロックされ、アドレスごとにもリクエスト上限があります。パスワード・ロール・状態を変更すると、そのユーザーのセッションは終了します。有効な管理者は常に1人以上残ります。 モニターのあるコンピューターの前にいる人は決してロックされず、その人の誤ったパスワードはユーザーのカウントに含まれません。存在しない名前も同じように数えられてロックされるため、「ロック」の表示から存在する名前は分かりません。
- **エンドポイント。** `/api/auth/login`、`logout`、`me`、`bootstrap`、`password`。管理者用に `/api/auth/users`（`/update`、`/delete`、`/revoke`）と `/api/auth/audit`。エラーは安定したコード付きの JSON です：`{"error": "...", "code": "..."}`。
- **監査。** `auth_audit.jsonl`（非公開ファイル、古い1世代を保持）にログイン、ロック、拒否されたリクエスト、ユーザーの変更を記録します。パスワード・ハッシュ・トークンは記録しません。`auth.audit` でオフにできます。
- **複数アカウント。** `ACCOUNTS.md` のアカウントでは、`GET /api/accounts` の一覧、`/api/accounts/<id>/status`、`?account=` や `X-Account-Id` を付けたすべてのリクエストは、そのユーザーに割り当てられたアカウントだけが対象です（admin はすべて）。アカウントのモニターは操作者を知るため、アラートタブのミュートは誰が行ったかを記録します（`GET /api/alerts` の `muted_by` とミュート履歴）。
- **ページ。** ヘッダーのボックスにサインイン中の人の名前とロールが表示され、メニューが開きます：パスワードの変更、ユーザーと監査ログ（管理者）、ログアウト。ページが送るすべての変更に CSRF トークンが付きます。個別モードと lite 版ではページは何も描画せず、新しい要求もしません。
- **リスク。** ネットワーク上の暗号化されない HTTP では Cookie とパスワードが平文で流れます。ネットワークモードと同様に HTTPS か VPN を使ってください。

## モニターが保持する GitHub トークン

既定は引き続き自分の `gh` ログインです。`github_token.enabled` をオンにすると、設定 > 詳細設定でトークンを貼り付けられます。トークンはシステムの安全な保管庫(Windows DPAPI、macOSキーチェーン、Linux Secret Service)に、無い場合のみ権限600のファイルに保存されます(ページに表示されます)。`actions_monitor.json`、ログ、バージョン情報パネル、サポート用テキストには決して書かれず、プロセスの環境経由でのみ `gh` に渡ります。**トークンを削除**ボタンですべての場所から消去します。

トークンを保存する代わりに、Vault、SOPS、Bitwarden、クラウドのシークレット保管庫から読むこともできます(`secrets.backend`、`github_token.enabled` もオン):[PLUGINS_jpn.md](PLUGINS_jpn.md) を参照。

## GitHub への操作

`github_actions.enabled` をオンにすると、失敗した実行の再実行(`rerun_failed`、`rerun_run`、`rerun_job`)、実行のキャンセル(`cancel`)、Issue やプルリクエストのクローズ(`close_issue`、`close_pr`)、マージ(`merge_pr`、`github_actions.merge_method` を使用)ができます。使えるのは `github_actions.allowed` にある名前だけです(既定は `rerun_failed` と `cancel`)。**各操作は個別に確認されます**。ページは送信内容(メソッドとエンドポイント)を正確に表示し、そのプランを使い捨てトークンで確認するまで何も送りません。GitHub トークンには権限が必要です(実行には `workflow`、Issue とプルリクエストには `repo`。なければ GitHub の拒否が表示されます)。すべての試行は `github_actions_log.jsonl` に記録されます。AIアシスタントはこれらを開始できません。

共同作業の表示で追加: `update_branch`, `approve_fork`, `approve_deployment`, `force_cancel`, `enable_workflow`, `dispatch` ([COLLABORATION_jpn.md](COLLABORATION_jpn.md)).

## act でここでワークフローを実行

`act.enabled` をオンにし、`act.allowed` に `リポジトリ:ファイル.yml:イベント` の項目(3つとも完全一致)を入れると、正確なコマンドラインを確認した後、ボタンでローカルクローンに対して `act` を実行します。実際のシークレットは渡されません(シークレット・変数・環境・入力のファイルは空、トークンのない最小限の環境)。出力は逐次表示され、一度に1回だけ実行され、`act.timeout_seconds` の時間制限があり、停止もできます。

## アーティファクトのローカルコピー

`mirror.enabled` をオンにし、このPC上の `mirror.folder` を指定すると、完了した実行のアーティファクトがそこにコピーされます(1サイクルあたり `mirror.max_per_cycle`、フォルダー全体で `mirror.max_mb`、保持 `mirror.keep_days`)。各1回のみで、名前はフォルダー内で整形されます。

## セルフホストランナー

`runners.enabled` をオンにすると、設定 > 詳細設定に各ランナーが待機・使用中・オフラインで表示されます。ディスクと負荷は `runners.metrics`({名前: このPCまたはプライベートアドレスの node exporter のアドレス})に載せたランナーだけ表示されます。

`runners.model.enabled` をオンにすると(既定はオフ、読み取り専用)、ジョブのラベル(`runs-on`)で**GitHubホスト型**・**大型**・**サードパーティ有料**・**セルフホスト**のランナーを区別します。独自の名前は `runners.model.thirdparty_labels`(ラベルの先頭)、`runners.model.large_labels`(独自の大型ランナーグループの名前またはパターン)、`runners.model.self_labels` で追加します。1サイクルで未完了の実行を最大 `runners.model.jobs_per_cycle` 件読み取ります(1件につき1リクエスト)。`GET /api/runners/model` と設定 > 詳細には、種類別のキュー(待機中のジョブと最長待機)、`finops.jobs_per_cycle` がサンプリングする完了済み実行の種類別の分数とコスト(サードパーティの1分は `runners.model.thirdparty_usd_per_minute` を設定した場合のみ価格が付き、GitHubは課金しません)、直近1時間に `runners.model.runaway_runs_per_hour` 回以上開始されたワークフロー(プルリクエストは数えません。モニターはリポジトリごとにサンプリングした実行しか見えず、上限がそのサンプルを超えるとその旨を表示します)、`runners.model.queue_warn_minutes` 分以上セルフホストランナーを待つジョブとその理由(オンラインのランナーにラベルがない、適合するランナーがすべて使用中、空きランナーが取らない。`runners.enabled` がオフの間は `unknown`)が表示されます。暴走ワークフローと、誰も取らないセルフホストのキューはアラートになります(`runners.model.alerts`、レベルは `runners.model.alert_level`)。 ランナーの一覧、アカウントの組織、更新の通知、各ソースの割り当ては、サイクルが読み取ります(最短でも 5 分おき、またはそれぞれの間隔で)。`GET` ルートは読み取り済みの内容を表示するだけで、`gh` を起動することはありません。 `runners.model.observed_reads_per_cycle` が 0 より大きい場合(既定はオフ)、モニターはセルフホストランナー上のジョブがあるリポジトリのワークフローファイルも読み、ファイルの記述(`runs-on`)と実際にジョブが動いた場所を比べます。`GET /api/runners/model` の `observed` は、そうしたリポジトリごとに見えたランナーと、確認する価値がある場合はその理由(式から来るランナー、どのファイルにも宣言がないランナー、公開リポジトリのセルフホストランナー)を一覧にします。見えるのは未完了の実行のジョブだけで、リポジトリは 6 時間後に再読み込みし、ファイルは変更があったときだけ読みます。何も書き込みません。 `runners.group_by` (既定は `none`) を設定すると、一覧のランナーは汎用でない最初のラベルで分けられ (`label`)、モデルのジョブはそのラベル、または GitHub がジョブに付けるランナーグループ (`group`) で分けられます。`GET /api/runners` の `groups` と `GET /api/runners/model` の `grouped` です。新しく読むものはありません。GitHub のランナー一覧にはランナーのグループが載っていないため、そこでは `group` は「利用不可」と表示されます。

**既知の制限。** 種類はジョブのラベルから読み取るため、名前を変えたランナーグループには `runners.model.large_labels` または `runners.model.self_labels` が必要です。リポジトリのプランは `unknown` になることがあります(非公開や無料のリポジトリは示しません)。その場合、クォータはエラーではなくプラン上限なしで表示されます。

## OpenTelemetry

`otlp.enabled` をオンにして `otlp.endpoint`(HTTPS、またはこのPC上のHTTP)を指定すると、完了した実行がトレースとして、ヘッダーの数値がメトリクスとして送られます(JSON の OTLP/HTTP)。各実行は1回だけです。送るのはリポジトリ、ワークフロー、ブランチ、イベント、結果、所要時間だけです。

## 組織とコスト

- `organizations.discover` は設定 > 基本にログインの組織を一覧表示します。1つを監視するには、`github_owner` をその組織にした2つ目のモニターを起動してください。
- `finops.jobs_per_cycle` を0より大きくすると、1サイクルあたりその数の完了した非公開実行のジョブのラベルを読み、仮定した1つのシステムではなく正しい倍率(Linux、Windows、macOS、`quotas.json` の大型ランナー)で分を計算します。請求レポート(`quota.billing_api`)をオンにすると、Codespaces と Packages の金額、使用中のストレージ、含まれる分を超えた分の料金も表示されます。

## 実サービスでの確認

`python tools/manual_check_live.py`(リポジトリ内)は、トークンのスコープ、請求レポート、組織、ランナー、`gh copilot` のフラグを読み取り、動作中のモニターにチャネル経由でテストメッセージを送らせます。シークレットは決して尋ねません。

## 安全上の注意（オンにする前にお読みください）

- **ネットワークモード**: 信頼できるネットワークでのみ使ってください。アクセストークンは暗号化の代わりにはならず、平文の HTTP ではトークンとデータがそのまま流れます。前段に HTTPS プロキシを置く（`listen.secure_cookie` を設定）か、モニターに自分の証明書と鍵（`listen.tls_cert_file`、`listen.tls_key_file`）を渡してください。その場合は自身が HTTPS（TLS 1.2 以上）を提供し、ファイルを使えないときは起動しません。すべてのインターフェースよりも、このコンピューターの特定のプライベートアドレス 1 つを選んでください。受け付けるのは IPv4 アドレスのみです。初回アクセスの後、アドレスバーからトークンが消え、Cookie は HttpOnly、SameSite=Strict（HTTPS では Secure も）になります。1 分間に `listen.max_failed_attempts` 回誤ったトークンを送ったアドレスは 5 分間拒否されます。`/metrics` と `dashboard.json` はリポジトリを一覧するため、ネットワークモードではトークンが必要です。
- **GitHub 上のアクション**: **既定でオフ、アクションごとに確認、閉じたリスト**（実行やジョブの再実行、キャンセル、Issue やプルリクエストのクローズ、リストに加えた場合のプルリクエストのマージ）。ブランチやリポジトリの削除、シークレット、設定は**ありません**。AI はより小さなリスト（`rerun_failed`、`rerun_run`、`close_issue`）を提案でき、マージは決してしません。
- **act**: 既定でオフ、実行ごとに確認、`リポジトリ:ファイル:イベント` の閉じたリスト、本物のシークレットなし。クローンはワークスペース内の実在フォルダーでなければならず、他の場所へのリンクであるフォルダーは `act.allow_symlinks` がオンでない限り拒否されます。時間制限と Stop は、その実行が起動したプロセスツリー全体を終了し、作成した `act-` コンテナーを削除します。
- **自分のトークン**は、あればシステムのストアに保管されます。通常のファイル（権限 600）は最も弱い保管方法です。トークンは `gh` にのみ渡され、`act` やあなたのコマンドには渡りません。`--doctor` は保管先を表示し、トークン自体は表示しません。
- **避けるべき組み合わせ**（`--doctor` が指摘します）: すべてのインターフェースでのネットワークモード、ネットワークモード中に実行される AI アクション、ネットワークモード中の `act`、通常ファイル内のトークン。
- **互いに打ち消し合う設定**（`--doctor` の `conflicts` チェックが名前を挙げ、起動時に表示され、`config_check.strict` ではその状態での起動を拒否します）: `repos` と `exclude` の両方にあるリポジトリ、リポジトリ一覧と `ecosystems`、隔離されたインストールでオンの `updates.check`、サウンドがオフなのにこのコンピューターのビープ音・壁面画面の音・環境音・チク音がオン、開始と終了が同じ静音時間、有効化されていないのに実行する AI アクション、オフなのに切り替えるキオスク。
- MCP サーバーは標準入出力のみで動作します。ネットワークポートの背後に置かないでください。

`listen.trusted_proxy`(既定でオフ):「同じ」コンピューター上のあなた自身のリバースプロキシが唯一の入口である場合に限ります。その場合、失敗した試行はプロキシではなく `X-Forwarded-For` の最後のアドレス(あなたのプロキシが追加するもの。nginx では `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;`)に数えられ、さらに、利用できる `X-Forwarded-For` のないリクエストに限り、それら全体の合計でも3倍の上限で数えられます(この共通のロックが、正しいトークンを持つリクエストを止めることはありません)。モニターはループバックで届くあらゆる接続でそのヘッダーを信じるため、別のマシン上のプロキシでは決して使わず、他の誰かがモニターに直接届く場合はオフのままにしてください。プロキシを宣言している場合(`listen.proxy_public_host`、`listen.secure_cookie` または `listen.trusted_proxy`)、メインポートに届くものはこのコンピューターとは見なされません。`listen.local_port`(0 = オフ、それ以外は 1024〜65535)は、モニターのあるコンピューターを操作する人のために `127.0.0.1` だけで待ち受ける第2のポートを開きます(デプロイガイド参照)。 プロキシが別のコンテナや別のマシンにある場合は、そのアドレスまたはネットワークを `listen.trusted_proxies`（`MONITOR_TRUSTED_PROXIES`。Docker Compose ファイルではネットワーク `MONITOR_SUBNET`）に列挙してください。それらのアドレスまたはこのコンピューターからの接続では、試行回数の集計に `X-Forwarded-For` が信用されます。リクエストがこのコンピューターとして扱われることはありません。

## 更新ループ:ハートビートとウォッチドッグ

`/api/data` は `loop` も返します。更新サイクルの段階(`collect`、`maintain`、`publish`、`log`、`extras`、`idle`)、サイクルが続いている時間、最後に成功したサイクル、最後のエラーとその段階、再起動回数、ログや AI 向け要約の書き込みの問題です。ページ下部のバーは、サイクルが長すぎるときは赤で、ファイルを書き込めないときは警告で表示します。ウォッチドッグは、`watchdog_minutes`(既定 10、0 でオフ)を超えたサイクルを、全スレッドのトレースバックを `actions_monitor_log.txt` に書いたうえで新しいスレッドで再起動します。

## 管理者がいないとネットワークモードは起動しません

`auth.enabled` と `listen.network` がともにオンでユーザーがまだいない場合、モニターは起動せず、次の手順を表示します。最初の管理者はこのコンピューターからしか作成できないため、`listen.network` をオフにしてモニターを起動し（このコンピューターのみで待ち受けます）、ページを開いて管理者を作成してから、`listen.network` をオンにして再起動してください。ローカルモード（127.0.0.1）は常に起動します。

## 最新機能のスイッチ

以下はすべてローカルで読み取り専用であり、特に記載がなければ既定ではオフです。それぞれのガイドはページ(? ボタン)とこのフォルダーにあります。 (レッスンはオンで、ローカルファイルに書き込むだけです。それ以外はオフです)

- `lessons.enabled` - docs/LESSONS_jpn.md
- `savings.webhook_first`, `savings.feeds.enabled` - docs/QUOTA_jpn.md
- `sentinels.collab.search_api` - docs/COLLAB_jpn.md
- `logs.failed_step.enabled`, `github_app.share_reads` - docs/EXTRAS_jpn.md
- `reports.workflow_hygiene.enabled`, `reports.queue.enabled`, `reports.release_view.enabled`, `reports.supply_chain.enabled` - docs/EXTRAS_jpn.md
- `ai.skill` - docs/SKILLS_jpn.md
- `ui.orientation`, `ui.screen1_tabs`, `ui.now_sort`, `ui.alerts_sort`, `ui.remember_folds` - docs/SCREENS_jpn.md
- `ports.complete`, `ports.lite` - docs/DEPLOYMENT_jpn.md
- `notify.users.enabled` - docs/NOTIFICATIONS_jpn.md

## CI/CD の規約に沿った OpenTelemetry とジョブごとのスパン

OpenTelemetry エクスポート（`otlp.*`、どちらも既定ではオフ）の 2 つのスイッチで、トレースをバックエンドで扱いやすくできます。`otlp.cicd_conventions` は各実行のスパンに CI/CD 向け OpenTelemetry セマンティック規約の属性（`cicd.pipeline.name`、`cicd.pipeline.run.id`、`cicd.pipeline.run.url.full`、`cicd.pipeline.result`、`cicd.pipeline.run.attempt`、`vcs.repository.name`、`vcs.repository.ref.name`）を加え、スパン名を `RUN <workflow>` にします。`gha.*` 属性は残ります。`otlp.job_spans` は完了したジョブごとに 1 つのスパン（`TASK <job>`）を、同じトレース内でその実行のスパンの子として送ります。ランナー、そのグループ、ラベル、キュー待ち時間、結果が付きます。ジョブは署名付きの `workflow_job` イベントから得るため Webhook が必要です（Webhook が一度も見ていないジョブにはスパンがありません）。ほかは変わらず、スパンにはタイトル、作者、コミットメッセージ、ログは含まれません。

## 複数のワークスペース

`workspaces.list` には `名前=フォルダー` の項目（このコンピューター上のフォルダーで、ネットワークアドレスは不可）を入れ、`workspaces.active` でモニターがローカルのクローン、監査、署名記録に使うものを指定します。別のクローン群（別の組織や別のコンピューターのコピー）を 1 語変えるだけで切り替えたいときに使います。環境変数 `MONITOR_ROOT` は両方より優先され、`workspaces.active` は `workspace_root` より優先されます。リストが空（既定）なら何も変わりません。`monitor_cli.py toolbox workspaces` で一覧と使用中のものを確認できます。
## GitHub 上の管理された操作、ストリーム、公開範囲

- **理由と実行者**（`github_actions.require_reason`、オン）：理由（3～200 文字）と実行者名（`github_actions.operator`、チームモードではサインイン中の人）がない操作の計画をサーバーは拒否します。両方が `github_actions_log.jsonl` と操作ログに記録されます。`github_actions.comment_on_target`（オフ）をオンにすると、閉じた issue やプルリクエストにもそれらを書いたコメントが付きます（GitHub が表示する実行者はトークンまたは App のため）。
- **対象を直前に再確認**：すでに閉じた issue、終了した実行、マージ済みのプルリクエストは `stale` と答え、何も送られません。
- **権限の診断**（`github_actions.preflight`、オン）：計画の前に、認証情報にそれができるか（書き込み権限があり、ブランチへ push できる人の一覧から外れていない）を副作用なしで確認し、できなければ理由付きで拒否します。
- **書き込めるのは 1 つだけ**（`github_actions.writer_lock`、オン）：このコンピューターで最初に操作したモニターがロックを取り、ほかのモニターと `--profile qa` で起動したモニターは、すべての操作を拒否する観察者になります。 このプロファイルは別のポート（通常のポート +100。`--port` を指定した場合を除く。`MONITOR_PROFILE=qa` を設定するとコマンドラインも従います）で待ち受け、ETag キャッシュを終了時に削除される一時ファイルに置きます。
- **ストリームはセッションとともに終わります**：ライブストリームは `auth.stream_revalidate_min` 分（10）ごとにセッションを確認し、取り消し・期限切れ・ユーザー削除・ロールの変更で許可されなくなると終了します。
- **閲覧のみのユーザーとプライベートリポジトリ**（`auth.hide_private_from_viewers`、オフ）: チームモードが有効なとき、viewer ロールのユーザーにはプライベートのリポジトリも公開範囲を読み取れていないリポジトリも見えません。すべての応答とソケットの間にある 1 つのフィルターがあらゆるルート（データ、トラフィック、センチネル、ライブフロー、画面、レポート、バージョン付き API、ストリーム）で処理します。名前は `private-` と 6 文字に置き換わり、そのリポジトリの項目は捨てられ、名指しする要求は 404 になり、絞り込めない PDF やダウンロードは拒否されます。メンテナーと管理者には常にすべて見えます。
- **インデックスされません**（`listen.noindex`、オン）：すべての応答に `X-Robots-Tag: noindex, nofollow` が付き、`/robots.txt` はすべてを禁止します。doctor の公開範囲チェックは、ネットワークモードに TLS とログインがあるかを示し、誰でも開けるページはフィッシングと判定されることがあるので公開しないよう注意します。Caddy や Cloudflare Tunnel の背後では `listen.proxy_public_host` を設定します。HTTPS のもとでポートなしのその名前だけが追加で受け入れられるホストです。
