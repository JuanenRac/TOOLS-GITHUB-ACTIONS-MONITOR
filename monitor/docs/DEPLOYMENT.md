<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->


**🇺🇸 English** | [🇪🇸 Español](DEPLOYMENT_spa.md) | [🇫🇷 Français](DEPLOYMENT_fra.md) | [🇮🇹 Italiano](DEPLOYMENT_ita.md) | [🇩🇪 Deutsch](DEPLOYMENT_deu.md) | [🇨🇳 简体中文](DEPLOYMENT_zho.md) | [🇯🇵 日本語](DEPLOYMENT_jpn.md) | [🇵🇹 Português](DEPLOYMENT_por.md)

# Running it as a service

The monitor is a program that, by default, listens on `127.0.0.1` only and has no login. These notes are for running it as a service: the official image, Docker Compose with a reverse proxy, a classic install with systemd, and what happens when GitHub revokes the login.

## Where it listens

The monitor listens in one of three ways, and the page, `GET /api/accounts`, `bin/monitor_cli.py status` and `bin/monitor_cli.py accounts` say which: **this computer** (only `127.0.0.1`: the default, no login), **the network** (the network mode, `listen.network`: it also listens on `listen.host` and every request carries the access token) or **behind a proxy** (the network mode with a reverse proxy declared in front: `listen.proxy_public_host`, `listen.secure_cookie` or `listen.trusted_proxy`). The image and the service unit are made for the second and the third; a monitor you start by hand stays on the first.

In the network mode the supervisor of several accounts follows the same rules as the monitor of one account: the access token on every request (cookie, header or `POST /api/access`), a lock-out after wrong tokens, the `Host` check, optional TLS with your certificate, the second port of the person at the computer (`listen.local_port`), and the keys that decide exposure, the login of GitHub and the actions on GitHub only from the computer of the monitor (a request from the network reaches the account marked as remote).

## The ports of the two editions

The complete edition listens on port 8765 and the lite one on 8766 unless the configuration file says another: `ports.complete` and `ports.lite` (a whole number from 1024 to 65535, restart needed; they are also in the Settings page, block Ports). Both numbers are read in one place, so the start, the check "there is already a monitor on this port", `--doctor`, the health check (`python -m github_actions_monitor.cli.healthcheck`), the command line (`--lite` talks to the lite port), the terminal views and the launchers all agree. The order is: `--port N` on the command line, then `MONITOR_PORT` (the service and the container set it; the complete edition only), then the file of the edition, then the file of the other edition (one menu can set both), then the default. The lite edition never takes the port of the complete one: when both name the same number, the lite one keeps 8766, and the Settings page refuses to save the same number for both. When the port is busy the monitor takes the next free one, up to ten above.

## Without a browser, and the health check

`python -m github_actions_monitor.service` is the entry of a service: it prepares the folders and the first account from the environment (see the table below) and starts the monitor without a browser. `python bin/actions_monitor.py --no-browser --port 8765` still works for a monitor you manage yourself.

`GET /api/health` answers `{"ok": true, "version": ..., "loaded": ..., "offline": ...}` plus the state of the refresh cycle and of the GitHub login of the account; it makes no call to GitHub. `GET /api/health?deep=1` is the deep check: it answers 503 when the refresh cycle of an account has run longer than `watchdog_minutes` (30 minutes if that is 0) or its thread is gone; in the supervisor of several accounts also when the supervision loop itself has stopped, when the cycle of ANY account is stuck, or when no account answers once the start is over. An account whose GitHub login is no good (blind) is named in the answer but is not a failure: a restart does not fix a lost login, a new one does.

`python -m github_actions_monitor.cli.healthcheck` makes that call for a container or a service manager (exit code 0 healthy, 1 unhealthy, 2 no answer, 3 refused). It reads the access token from `MONITOR_ACCESS_TOKEN`, from the file named by `MONITOR_ACCESS_TOKEN_FILE` or from the file the service keeps in `MONITOR_STATE_DIR`. `bin/monitor_cli.py health --deep` does the same from any computer.

## The official image

`ghcr.io/juanenrac/tools-github-actions-monitor` for `linux/amd64` and `linux/arm64`, with the tags `2.1.0`, `2.1` and `latest`, built by the release workflow with an attestation of its provenance. It is made in three stages (`deploy/Dockerfile`) and holds only Python, the GitHub CLI, the CA certificates and the code, read-only and owned by root. It runs as the user 10001 (never as root) and writes only in two volumes: `/config` (`actions_monitor.json`, made on the first start and never overwritten) and `/data` (`accounts/`, `state/` with the access token, `secrets/`, the login of `gh`). It listens in the network mode on port 8765 of the container, so every request needs the access token, and it publishes no port by itself.

```sh
docker run -d --name github-actions-monitor --restart unless-stopped \
  --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true \
  -e MONITOR_GITHUB_OWNER=my-org -e GH_TOKEN_FILE=/run/secrets/gh_token \
  -v "$PWD/gh_token.txt:/run/secrets/gh_token:ro" \
  -v monitor-config:/config -v monitor-data:/data \
  -p 127.0.0.1:8765:8765 \
  ghcr.io/juanenrac/tools-github-actions-monitor:latest

docker exec github-actions-monitor cat /data/state/access_token      # the access token, made on the first start
```

On the first start it makes the configuration, the first account (from `MONITOR_GITHUB_OWNER`; several with `MONITOR_ACCOUNTS=personal:me,work:my-org`) and, when `MONITOR_ACCESS_TOKEN` is not given, an access token that it keeps in `/data/state/access_token` (mode 600) and never prints. Open the session without putting the token in the address: send `POST /api/access` with `{"token": "..."}` (the cookie comes back in the answer) or the header `X-Monitor-Access`. To open it once from the address bar of a browser, start the container with `MONITOR_QUERY_ACCESS=1`, open `http://127.0.0.1:8765/?access=TOKEN` and turn the variable off again. With a bind mount instead of a named volume, give the folder to the user 10001 (`chown -R 10001:10001`). The lite edition is not in the image.

## Docker Compose, with an optional proxy and TLS

`deploy/compose.yaml` runs the monitor with the code read-only, no capabilities, the login as a Docker secret and the two volumes. The profile `proxy` adds Caddy (`deploy/Caddyfile`) in front: it gets and renews the certificate of a public name by itself (`tls internal` for a name of your own network, `http://name` for none). Copy `deploy/.env.example` to `deploy/.env`, fill it in and start:

```sh
cp deploy/.env.example deploy/.env                                   # fill in MONITOR_GITHUB_OWNER
printf '%s' "ghp_..." > deploy/gh_token.txt && sudo chown 10001:10001 deploy/gh_token.txt && chmod 600 deploy/gh_token.txt
docker compose -f deploy/compose.yaml up -d                          # on 127.0.0.1:8765
docker compose -f deploy/compose.yaml --profile proxy up -d          # behind Caddy (deploy/Caddyfile)
```

Behind the proxy the monitor must know its public name and that the session is HTTPS: `MONITOR_PROXY_PUBLIC_HOST` and `MONITOR_SECURE_COOKIE=1`. Nothing that arrives on the main port then counts as the computer of the monitor: use the second port (`MONITOR_LOCAL_PORT`, 8766 in the image, loopback only) with `docker compose exec monitor python bin/monitor_cli.py ...` (the image sets `MONITOR_URL` to it).

## A classic install with systemd

`deploy/github-actions-monitor.service` and `deploy/github-actions-monitor.env` run the unzipped release as the user `monitor` with the hardening of systemd (nothing writable but its own folder, no new privileges), restart it on failure, check the deep health after the start and read the credential files again on `systemctl reload`. The unit also opens only the network and its own local sockets, allows the system calls of an ordinary service, hides the processes of other users, the clock, the kernel log and real-time scheduling, and creates files for its user only (`UMask=0077`). It was written for a normal service and not run on every distribution: if a call of your system is refused, the journal says which, and a drop-in file can relax that one line. For a server, pin the image of Compose in `deploy/.env`: `MONITOR_IMAGE=ghcr.io/juanenrac/tools-github-actions-monitor:<version>@sha256:<digest>` (`latest` follows every release).

```sh
useradd --system --home-dir /var/lib/github-actions-monitor --create-home --shell /usr/sbin/nologin monitor
install -d -o monitor -g monitor -m 700 /etc/github-actions-monitor
install -m 600 -o monitor deploy/github-actions-monitor.env /etc/github-actions-monitor/env     # edit it
install -m 644 deploy/github-actions-monitor.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now github-actions-monitor
systemctl reload github-actions-monitor                              # SIGHUP: read the credential files again
```

The env file keeps the data in `/var/lib/github-actions-monitor` and the login in `/etc/github-actions-monitor/gh_token` (mode 600). It listens on `127.0.0.1` unless you turn the network mode on there.

launchd (macOS): `ProgramArguments` = `/usr/bin/python3`, `-m`, `github_actions_monitor.service`, the variables in `EnvironmentVariables`, `KeepAlive` and `RunAtLoad` true. Windows: `schtasks /Create /SC ONLOGON /TN GhaMonitor /TR "py -3 C:/path/to/bin/actions_monitor.py --no-browser"`.

## Environment variables

Only the names in this table are read. In the service a value that cannot be read is ignored with a notice and changes nothing. The ones that name a part of the configuration (`MONITOR_LISTEN_*`, `MONITOR_ALLOWED_HOSTS`, `MONITOR_PROXY_PUBLIC_HOST`, `MONITOR_SECURE_COOKIE`, `MONITOR_TRUSTED_PROXY`, `MONITOR_LOCAL_PORT`, `MONITOR_TLS_*`, `MONITOR_QUERY_ACCESS`, `MONITOR_TEAM_MODE`) are written into `listen` and `auth` at every start of the service, so the environment stays the authority for them; everything else in the file is yours. A variable of the proxy that is set but left empty (`MONITOR_TRUSTED_PROXY`, `MONITOR_TRUSTED_PROXIES`, `MONITOR_SECURE_COOKIE`, `MONITOR_PROXY_PUBLIC_HOST`, `MONITOR_ALLOWED_HOSTS`) switches its key off at the start, so a line of the `.env` file left empty never keeps an old declaration of the proxy alive; one that is not set at all changes nothing.

| Variable | What it does |
|---|---|
| `MONITOR_GITHUB_OWNER` | The user or organisation to watch; the first account is made from it on the first start. |
| `MONITOR_ACCOUNT` | The id of the first account (default `default`). |
| `MONITOR_ACCOUNTS` | Several accounts at once: `personal:me,work:my-org` (id:owner). Only when there is no account yet. |
| `MONITOR_LANG` | The language of the texts (`en es de fr it ja zh pt`). |
| `MONITOR_PORT` | The port inside the container or of the service (default 8765). |
| `MONITOR_CONFIG` | The configuration file (the image: `/config/actions_monitor.json`); made on the first start and never overwritten. |
| `MONITOR_ACCOUNTS_DIR` | The folder of the accounts, one folder each (the image: `/data/accounts`). |
| `MONITOR_STATE_DIR` | Files that would otherwise sit next to the code: the access token of the service, the audit of the logins (the image: `/data/state`). |
| `MONITOR_CONFIG_DIR` | The folder `config/`: the configuration files (`targets.json`, `quotas.json` ...) and `config_backups/` (the image: `/config`). |
| `MONITOR_DATA_DIR` | The folder `data/`: the state, the caches and the accounts; `logs/` and `ai/` go inside it unless `MONITOR_LOGS_DIR` / `MONITOR_AI_DIR` say otherwise (the image: `/data`). See LAYOUT. |
| `MONITOR_SECRET_DIR` | Where the token kept by the monitor itself lives, if you turn that on (the image: `/data/secrets`). |
| `GH_CONFIG_DIR` | The configuration folder of `gh` (the image: `/data/gh`). |
| `GH_TOKEN_FILE` | A file with the GitHub token on its first line (a Docker secret, a systemd credential). Read at the start and again on SIGHUP. |
| `GH_TOKEN` | A GitHub token in the environment; `gh` reads it. A file is better: the environment is visible to every process of the container. |
| `GH_HOST` | A GitHub Enterprise Server host name: every call and every link of the page then use it. |
| `MONITOR_ACCESS_TOKEN` | The access token of the network mode (at least 16 characters). Without it the service makes one and keeps it in `MONITOR_STATE_DIR`. |
| `MONITOR_ACCESS_TOKEN_FILE` | A file with the access token on its first line, instead of the variable. |
| `MONITOR_LISTEN_NETWORK` | `1` = the network mode (`listen.network`): it listens on `MONITOR_LISTEN_HOST` and every request needs the access token. The image sets it. |
| `MONITOR_LISTEN_HOST` | The address it listens on in the network mode (`0.0.0.0` in the image; a private address of the machine is better elsewhere). |
| `MONITOR_ALLOWED_HOSTS` | Host names the monitor accepts besides its own address, comma separated (`listen.allowed_hosts`). |
| `MONITOR_PROXY_PUBLIC_HOST` | The public name of the reverse proxy (`listen.proxy_public_host`); it declares the proxy. |
| `MONITOR_SECURE_COOKIE` | `1` = the session is HTTPS (a proxy terminates it): the cookie is marked Secure (`listen.secure_cookie`). |
| `MONITOR_TRUSTED_PROXY` | `1` = the proxy runs on the SAME machine and its `X-Forwarded-For` is believed (`listen.trusted_proxy`). |
| `MONITOR_TRUSTED_PROXIES` | Addresses or networks of the proxy when it is not on this machine, comma separated (`listen.trusted_proxies`); only with `MONITOR_TRUSTED_PROXY`. The Compose file gives Caddy the fixed address `MONITOR_PROXY_IP` (172.29.77.250 by default, inside `MONITOR_SUBNET`): name that one address. |
| `MONITOR_LOCAL_PORT` | A second port, loopback only, for the person at the computer when a proxy is declared (`listen.local_port`; 8766 in the image). |
| `MONITOR_TLS_CERT_FILE` | A certificate (PEM) to serve HTTPS directly (`listen.tls_cert_file`); with the key. If it cannot be used the monitor does not start on plain HTTP. |
| `MONITOR_TLS_KEY_FILE` | The private key of that certificate (`listen.tls_key_file`). |
| `MONITOR_QUERY_ACCESS` | `1` = the address with `?access=` may open a session (`listen.query_access`, off by default); the safe way is `POST /api/access`. |
| `MONITOR_TEAM_MODE` | `1` = the team mode (`auth.enabled`): users, roles and sessions. |
| `MONITOR_ADMIN_USER` | With `MONITOR_ADMIN_PASSWORD_FILE`: the first administrator the service creates when the team mode is on and there is no user yet. |
| `MONITOR_ADMIN_PASSWORD_FILE` | The file (for example a Docker secret) with the password of `MONITOR_ADMIN_USER` on its first line. |
| `MONITOR_WEBHOOK_SECRET_FILE` | The file (for example a Docker secret) with the shared secret of the incoming webhook on its first line, instead of `MONITOR_WEBHOOK_SECRET`. With Docker Compose add `deploy/compose.webhook.yaml` and put the secret in `deploy/webhook_secret.txt`. |
| `MONITOR_SERVICE` | `1` = it runs as a service: it does not give up on a login that is no good, and the doctor checks retention. The image and the service set it. |
| `MONITOR_URL` | For `bin/monitor_cli.py` and the health check: the address of the monitor (the image: the second port). |
| `MONITOR_CA_FILE` | For `bin/monitor_cli.py`: a PEM file with the authority that signed the HTTPS certificate of the monitor. |
| `MONITOR_USER` | For `bin/monitor_cli.py` in the team mode: the user to sign in as. |
| `MONITOR_PASSWORD_FILE` | For `bin/monitor_cli.py`: a file with the password of `MONITOR_USER` on its first line. |
| `MONITOR_RELEASE_TEST_TIMEOUT` | `tools/make_release.py`: seconds the ordinary suite may take before the gate fails (default 3600; 60 to 86400). |
| `MONITOR_RELEASE_CLEAN_TIMEOUT` | `tools/make_release.py`: seconds the suite of the extracted zip may take (default 3600; 60 to 86400). |
| `MONITOR_RELEASE_LOG_DIR` | `tools/make_release.py`: folder where the WHOLE output of a failed suite is saved (default: the temporary folder); the message of the gate names the failing tests and this file. The same folder keeps `make_release_suite_skips.json` and `make_release_clean_skips.json`: the tests that were SKIPPED, counted by cause (browser, outside the zip, optional tool, platform, this computer, other) and by reason, and the result line of each suite repeats the count, so that 24 skipped in the tree and more from the zip explain themselves. |
| `--accept-green-suite JSON --commit SHA [--skip-clean-suite]` | `tools/make_release.py`: instead of running the ordinary suite again, accept the record of a complete green run of that very commit (finished, no failure, no error, every test run); `--skip-clean-suite` also skips the suite of the extracted zip (its smoke checks still run) and says so. |
| `--progress` | `tools/make_release.py`: says how far the suites are, one line every 250 tests, also in the suite of the clean install. |

With `listen.script_policy` on (off by default) the main page is served with a Content-Security-Policy that lets only its own scripts run; turn it on, reload the page and check that everything works, and turn it off again if something does not.

## An outside heartbeat (off by default)

The monitor runs on a computer that can be switched off, put to sleep or restarted, and then nobody is told that nobody is watching. With `heartbeat.enabled` on, the monitor pings an address every `heartbeat.interval_seconds` (300 by default) and a service such as healthchecks.io, Cronitor or Uptime Kuma tells you when the pings stop.

- The address is a secret: put it in the environment variable named by `heartbeat.url_env` (`MONITOR_HEARTBEAT_URL` by default). It is never written in the configuration, shown or logged, and Settings only says whether one is defined. It must be `https` (`http` only with `notify.allow_private_targets`, for a service in your own network), carry no user name or password, and is opened with the same guard as the notifications.
- The ping carries at most `msg=<version> <ok|degraded>` (`heartbeat.send_state`): never a repository, an alert or a name.
- When the monitor is not fit to serve (its refresh loop is stuck or gone) the ping is not sent and the silence is the alarm. A service with a failure address (healthchecks.io: `/fail`) can be given `heartbeat.fail_suffix` and is then told at once.
- In the complete edition `GET /api/health` shows `heartbeat` (sent, failed, skipped and the last result).

## When GitHub revokes or expires the login

Every account is a process of its own, so a login that stops working touches only that account. After two refusals in a row that say the login itself is no good (a 401, `Bad credentials`, an expired or revoked token, a suspended account, no login at all) the account is **blind**: the page, the deep health check, `GET /api/accounts` (`state: blind`) and `bin/monitor_cli.py` say so, a **critical system alert** (`system.credential_blind`, sentinel `system`) opens in the Alerts tab, and the notification kinds `credential_blind` (on by default) and `credential_back` tell the channels once. A refusal of a single permission (a 403 for one repository) does not make an account blind. The other accounts go on and the deep health check stays green. The account keeps trying, and the first good cycle closes the alert.

A service that starts with a login that is already no good stays up and blind instead of giving up, so there is something to replace. The token of an account comes from, first match wins: the file `credential` in its folder (written by a replacement), the file named by `GH_TOKEN_FILE`, then what `gh` uses (`GH_TOKEN` or its own login). A replacement needs no restart of the supervisor or of the account, in three ways:

```sh
# 1. the command line (a token is read from a file or the standard input, never from a flag)
docker compose exec -T monitor python bin/monitor_cli.py credential replace --account default --new-token-file - < new_token.txt
python bin/monitor_cli.py credential replace --url https://monitor.example.org --user ann --password-file pw.txt --account default --new-token-file new_token.txt

# 2. the administrator endpoint (an administrator session in the team mode, or the computer of the monitor)
#    POST /api/accounts/<id>/credential   {"action": "replace", "token": "..."}   or   {"action": "reload"}
#    (a monitor without a supervisor: POST /api/credential, from its own computer)

# 3. replace the file and send SIGHUP: every account reads its credential files again
docker kill --signal HUP github-actions-monitor
systemctl reload github-actions-monitor
```

The new token is checked against GitHub (the `rate_limit` call, free) BEFORE it is kept: a token GitHub refuses changes nothing and answers 422 (`rejected`). A good one is written to the folder of that account only (mode 600), used at once, and the account reads again without waiting. In the team mode the endpoint is for an `admin` session (with the CSRF token of a cookie session) and the audit records who did it, never the token; without the team mode, while the network mode is on, only the computer of the monitor may. The token is never in an answer, a log, an alert or the page.

## The first administrator in a container

With `MONITOR_TEAM_MODE=1` the image listens on the network, and the monitor does not open the network before the first administrator exists (which can only be created from the computer of the monitor). Inside a container that cannot be done at `/login`, and the network mode cannot be turned off (the image sets it at every start), so the service would stop with exit code 1 on its first start. Create the first administrator once, on the same volumes, before starting the service (the password is asked on the console, never put in the command line):

```sh
docker compose run --rm --entrypoint python monitor -m github_actions_monitor.security.auth_cli create-admin NAME
docker compose up -d
```

Or let the service create it: set `MONITOR_ADMIN_USER` and `MONITOR_ADMIN_PASSWORD_FILE` (a file, for example a Docker secret, with the password on its first line); the first start creates that administrator when the team mode is on and no user exists yet, and never prints the password.

## First start, backup and upgrade

First start as a service: set the owner and the login (`GH_TOKEN_FILE`), start it, read the access token once (`/data/state/access_token`), open the page and run `bin/monitor_cli.py health --deep`. `python bin/actions_monitor.py --doctor` with `MONITOR_SERVICE=1` also warns about a missing retention block and about accounts that share one token.

Backup: everything to keep is in the two volumes. Make a consistent copy of the storage before an upgrade, and a copy of the volumes:

```sh
docker compose exec monitor python /app/tools/backup_storage.py backup /data/state/backup.zip --backend file
docker cp github-actions-monitor:/data/state/backup.zip .
docker run --rm -v monitor-data:/data -v "$PWD":/backup alpine tar czf /backup/monitor-data.tgz -C /data .
```

Upgrade: the data survive because they live in the volumes. Pin a version (`:2.1.0`) in production, pull, recreate and check the attestation of the image. A newer storage is never opened by an older monitor (see `STORAGE.md`), so keep the backup until the new version has run.

```sh
docker compose pull && docker compose up -d
gh attestation verify oci://ghcr.io/juanenrac/tools-github-actions-monitor:2.1.0 --owner JuanenRac
```

From 2.2.0 the image is also signed with Cosign without a key (the identity of the release workflow):

```sh
cosign verify ghcr.io/juanenrac/tools-github-actions-monitor:2.2.0 \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  --certificate-identity-regexp '^https://github\.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/\.github/workflows/release-image\.yml@refs/tags/v'
```

**What is tested where**: the container (user that is not root, read-only file system, volumes, secrets, webhook behind a proxy) by the workflow Docker audit; the service unit on a real systemd and a database of more than 1 GB by the workflow Cross-cutting, which also restores a backup and runs one cycle of an account with a double of GitHub. Network file systems (NFS) and other architectures of hardware are not tested.

## Behind a reverse proxy

By default the monitor only listens on `127.0.0.1`. If you must reach it from another machine, put a reverse proxy with TLS in front, turn the network mode on (`listen.network`: then every request must carry the access token) and DECLARE the proxy (`listen.proxy_public_host` with its public name, `listen.secure_cookie`, or `listen.trusted_proxy`). The monitor refuses any request whose `Host` is not its own address or that public name, so the proxy must send it, and it must add the real address of the client:

```nginx
location / {
    proxy_pass           http://127.0.0.1:8765;
    proxy_set_header     Host $host;                                  # the public name: set it in listen.proxy_public_host
    proxy_set_header     X-Forwarded-For $proxy_add_x_forwarded_for;  # APPENDS the real address of the client; never copy the one the client sent
    proxy_set_header     X-Forwarded-Proto $scheme;
}
```

Once a proxy is declared, nothing that arrives on the main port counts as "this computer", whatever its headers say (a proxy that forgets a header would otherwise make every client of the internet look local). The keys that decide exposure, the actions on GitHub and the tests of the channels therefore cannot be used from there. To use them, open a second port that only listens on `127.0.0.1` with `listen.local_port` (a number from 1024 to 65535) and use it from the computer of the monitor: it asks for the same access token.

`listen.trusted_proxy` assumes that the proxy runs on the SAME computer as the monitor (the monitor believes `X-Forwarded-For` on any connection that arrives over loopback): do not use it with a proxy on another machine. The wrong tokens of the requests that arrive without a usable `X-Forwarded-For` are also counted together (three times the limit of one address); that shared lock never stops a request that carries the right token. If the proxy is in another container or on another machine, list its address or network in `listen.trusted_proxies` (`MONITOR_TRUSTED_PROXIES`; in the Docker Compose file, the fixed address of Caddy `MONITOR_PROXY_IP`, not the whole network `MONITOR_SUBNET`: a container that skips Caddy would be believed too): a connection from those addresses, or from this computer, has its `X-Forwarded-For` believed to count the attempts; it never makes a request count as this computer.

## The command line against another computer

`bin/monitor_cli.py` works against a monitor on another machine: `--url https://monitor.example.org` (or `MONITOR_URL`), the access token from `MONITOR_ACCESS_TOKEN` or `--token-file`, `--ca-file` (or `MONITOR_CA_FILE`) to trust the authority that signed an HTTPS certificate of your own and, in the team mode, `--user NAME` with `--password-file FILE` (or `MONITOR_USER`, `MONITOR_PASSWORD_FILE`), which signs in with a Bearer session (`auth.allow_bearer`). `status`, `accounts`, `alerts`, `health` (`--deep`) and `credential` work the same way and the exit codes are the same (3 = refused, also for a blind account in `status` and `accounts`). Plain HTTP to another computer prints a warning.

## Minimum permissions of the login (`gh` or a fine-grained token)

- Run lists, jobs and issues: Actions (read), Issues (read), Metadata (read). Alerts: Code scanning, Dependabot and Secret scanning alerts (read). Pull requests and releases: Pull requests (read), Contents (read). Packages: `read:packages`.
- Only the optional AI actions write: re-running a workflow needs Actions (write) and closing an issue needs Issues (write). Leave them off and give the login read access only.

## Many repositories

Conditional reads (`cache.etag`) make an unchanged repository cost no quota; `mode: lite`, `ecosystems`, `exclude` and `max_workers` limit the work; the incoming webhook removes the polling of the repositories that send events. `discover_limit` is the most repositories listed for an account (default 1000).

## Running for months: storage and retention

Keep `accounts/` (or the database) on a volume that survives the container, and make a backup with `python tools/backup_storage.py backup FILE.zip --backend file` (or `sqlite`) before an update. Out of the box a short pass removes events older than 90 days and analytics older than 180 days; set `retention` in the configuration to change that, and `MONITOR_SERVICE=1` makes `--doctor` treat the monitor as a service (it then warns when there is no `retention` block or the events grow large). With SQLite, one database per account is the default; one shared file is possible and documented in [STORAGE.md](STORAGE.md).

## Backups, volumes and upgrades

For a service, `deploy/github-actions-monitor-backup.service` and `deploy/github-actions-monitor-backup.timer` make a complete backup every day (`monitor_cli.py backup create`); `deploy/compose.yaml` keeps the copies in a volume of their own (`monitor-backups`). Before an upgrade make a copy and verify it, after it run the doctor. The steps, the restore and the exit codes of the doctor are in [OPS.md](OPS.md).

## Checking the image in real containers

The repository holds a workflow, `docker-audit.yml`, that builds the image of any version (a tag or a commit) on GitHub and checks it in real containers: the start and the health check, the contract of the API, the team mode with its first administrator, Caddy as a trusted proxy with its own TLS, the hardening (no root, read-only file system, no capabilities), the volumes with a backup, a restore and the move from the previous version, the secrets, the shutdown and the incoming webhook behind the proxy. It runs nothing on your computer, publishes nothing and uses no secret. Start it by hand and read the table of the summary of the run and the artifact `docker-audit-<version>`:

```sh
gh workflow run docker-audit.yml -f ref=<tag>
```

The same scripts run on a Linux machine with Docker (`tools/docker_audit/run_all.sh`); `tools/docker_audit/LEEME.txt` explains how to read each result.

## The monitor on a phone

Everything in this section is off or harmless by default.

- **Installable app** (`pwa.enabled`): the page offers a manifest, two icons and a small service worker, so a browser can install the monitor as an app. The files are `/manifest.webmanifest`, `/sw.js`, `/pwa/offline`, `/pwa/icon-192.png` and `/pwa/icon-512.png`; in the network mode they are served behind the access token like every page. The worker keeps only the offline page and the icons: never the page, never an answer of the API. When the app comes back to the front, or the network returns, the page asks for fresh data at once (`pwa.refresh_on_return`).
- **Compact view** (`ui.compact`): `auto` uses it in a narrow window, `on` always, `off` never; `?compact=1` or `?compact=0` changes it for one window. The menu goes to the top as a row of tabs, the tables scroll sideways, a touch screen gets targets of at least 44 pixels and the dialogs follow the height that the on-screen keyboard leaves. On a phone, upright or sideways, the figures of the header are folded behind one button that opens them and this browser remembers the choice. In a short window the page scrolls down to the open tab instead of leaving it without height, and from 701 pixels of width the groups of Settings are a list on the left of their panel.
- **Figures folded in a low window, in German, Japanese and Chinese**: their labels are longer, so the figures of the header take several rows; in a desktop window lower than 900 px they are folded behind the same button as on a phone, and the choice is remembered in the browser. The other languages keep the figures open.
- **Pairing with a QR code** (`pairing.enabled`, network mode only): open the palette (Ctrl+K) and choose "Pair a phone", then "New QR code". The code works once and for `pairing.code_minutes` minutes; a new code cancels the previous one. The phone scans it, presses the button of the page that opens and gets a token of its own (a cookie), never the access token. The same window lists the paired devices and takes one away: its token stops working at once. At most `pairing.max_devices` devices; a device must be paired again after `pairing.device_days` days (0 = never). The monitor keeps only the hash of each token in `devices.json` of the data folder, a wrong code counts against the address like a wrong access token, and every pairing and every revocation leaves a line in the log of actions. Paired devices only read by default: a request that changes something with the token of a device is refused (403, with an explanation) unless `pairing.allow_actions` is on, which can only be changed from this computer. Phones paired before this change keep reading and need that setting to act again. The page that opens also has a link, `ghamon://pair`, that opens the Android app with the address and the code filled in; the app then asks the person to press Pair.

| Route | What it does |
|---|---|
| `GET /api/devices` | the paired devices and whether pairing is on (this computer only) |
| `POST /api/pair/start` | opens a one-use code and answers its address and QR code (this computer only, with the one-use token of the page) |
| `POST /api/pair/redeem` | the phone spends the code (`{"code": "..."}`) and gets its cookie; the Android app sends `"client": "api"` as well and the answer then carries the token of the device (`token`) |
| `POST /api/devices/revoke` | takes a device away (`{"id": "..."}`; this computer only) |

- **Palette and shortcuts** (`ui.palette`): Ctrl+K opens a search box for tabs, repositories and actions; `?` lists the shortcuts, `/` goes to the search box of the tab, `r` refreshes and `[` `]` change tab.
