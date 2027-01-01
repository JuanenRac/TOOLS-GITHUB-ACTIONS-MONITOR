<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

# Update the monitor (the updater)

**English** · [Español](UPDATE_spa.md) · [Français](UPDATE_fra.md) · [Italiano](UPDATE_ita.md) · [Deutsch](UPDATE_deu.md) · [简体中文](UPDATE_zho.md) · [日本語](UPDATE_jpn.md) · [Português](UPDATE_por.md)

The updater moves an installation from any published version to any other (up or down), migrates your configuration with it and keeps a way back. It is ONE file, `monitor_updater.py`, that needs only Python and works on whatever version you have installed; it also lives inside the product (`tools/monitor_updater.py`) and as the command `monitor_cli.py update`. It never updates by itself: only when you ask, and it never deletes anything (what is replaced goes to the folder of copies).

## Three ways to open it

- `py -3 monitor_updater.py` opens a page in your browser. It is served on 127.0.0.1 only while the updater runs, with a one-time token in the address; nothing else can use it.
- `py -3 monitor_updater.py --tk` opens the same in a window (needs Tkinter).
- `py -3 monitor_updater.py --console` is a text menu for servers, SSH and containers.
- `py -3 bin/monitor_cli.py update` is the same file run from the product; `update plan`, `update apply` and the other commands below take the options of the table.

## The Updates menu inside the monitor

The Complete edition has the same updater inside its page: **System > Updates**. It shows the installed version and the one the check found (setting `updates.check`; nothing is asked of GitHub while it is off or the monitor is offline), the notes of each release and, with the button "Look for versions", the list of published ones. Nothing is downloaded or applied unless you press a button. Applying needs an administrator at the computer where the monitor runs (the routes `/api/updates/*` answer 403 from the network) and a confirmation that says what will happen: the SHA-256 of the zip against SHA256SUMS, the copy made first (with its folder), the migration of the configuration and the restart. The update runs in a process of its own: the monitor stops by itself, the update is applied, the monitor starts again with the new version and the page reconnects; if the new version does not start, the previous one is put back and started. "Go back to the version before" does the same in reverse. The steps, the history and the result are shown on the page and written in the log of actions. It is not offered in the Lite edition, in a container or under a service manager (they restart the process on their own: use the command line), and only one update runs at a time. Your configuration, data, keys and logs are not replaced. The stand-alone file stays as the way back when the monitor does not start.

Under a service manager the page does not apply updates by default. If the monitor runs as a systemd USER service (`systemctl --user`), you can switch on `updates.systemd_helper` (off by default): the page then offers the update and the process that applies it stops that service, applies the update and starts the service again, always with `systemctl --user` and never with `sudo`. A system service (one that needs the administrator) is not touched and stays "use the command line". The same works from the command line with `--systemd-unit UNIT` (`apply` and `rollback`); if the service cannot be stopped nothing is started, and if the new version does not start the previous one is put back and the service started again.

**Trust.** SHA256SUMS comes from the same GitHub release as the zip, so on its own it only detects a damaged or incomplete download. What proves the origin of a release from 2.2.0 on is its signature (below).

## Signed releases

From version 2.2.0 every release is signed: SHA256SUMS has a detached Ed25519 signature, the file `SHA256SUMS.ed25519.sig`, made with the key of the project, whose public half travels inside the updater. The updater checks it before it unpacks anything. A release from 2.2.0 on without a valid signature is refused, and so is a signed zip offered under another version. Going back to an older version, published without a signature, is allowed with a warning. For a zip you downloaded by hand, put `SHA256SUMS` and `SHA256SUMS.ed25519.sig` next to it (with `--zip`). The number a download is offered under does not decide alone: a zip without a signature that holds 2.2.0 or later is refused too.

Public key (Ed25519, hex): `380c75210e444f71bc4fe4b9aa7cb451aad5ef2592711f7dc6ba2fd7adc3d272`. Its SHA-256 fingerprint: `6d6b995655147955a1c2fb8a84a02d828606de29b36583799ada6ca5524b5d1a`.

**Coming from 2.1.x:** the updater you already have does not check signatures yet. To have this jump checked, download `monitor_updater.py` from the release you are going to and run `py -3 -I monitor_updater.py apply --dir <installation>`.

Besides the zip, a release carries `monitor_updater.py`, two bills of materials (`github_actions_monitor.cdx.json` in CycloneDX and `github_actions_monitor.spdx.json` in SPDX), a signature next to each file and the attestations GitHub makes of the build, which you can check with `gh attestation verify github_actions_monitor.zip --repo JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR --signer-workflow JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/.github/workflows/release-build.yml --source-ref refs/heads/main`. The signature proves who holds the key; the attestation proves which workflow built the file. They are two separate checks.

**Key rotation.** A new key travels in a release that carries both the old and the new one during an overlap; a key that is no longer trusted is dropped (or marked revoked) in a later release. The standalone `monitor_updater.py` can end a key too: its table `RELEASE_KEY_LIMITS` holds an `expires` day (the whole day counts) or `revoked` for a public key, written by the release that retires it; a key that is not in the table never ends, and a test keeps the table equal to the keyring of the product. A cosign bundle (`github_actions_monitor.zip.cosign.bundle`) records the keyless signature of the workflow; check it with `cosign verify-blob --bundle github_actions_monitor.zip.cosign.bundle --certificate-oidc-issuer https://token.actions.githubusercontent.com --certificate-identity https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/.github/workflows/release-build.yml@refs/heads/main github_actions_monitor.zip`.

## The notice of a new version and the commands

When the update check (`updates.check`) finds a newer version, a window in the Complete edition shows the summary of its changes in your language, a link to the changelog and a button to the Updates page (setting `updates.notify_window`, on by default). "Later" closes it for this browser session; "Do not announce this version" silences that version only. It never appears on wall or kiosk screens. Its routes are `/api/supply/update-notice` and `/api/supply/update-dismiss`.

`monitor_cli.py verify-release --folder DIR` checks, without network, a folder of downloaded release files against SHA256SUMS and its signature. `monitor_cli.py keyring list|add|revoke|verify` manages the public keys (`--key-id`, `--public-key`, `--key-scope`, `--expires`, `--document`); your own keys are kept in `keyring.json` of the configuration folder, private keys are refused and the release key of the project cannot be changed.

## What it does, step by step The routes behind it are `/api/updates/status`, `/api/updates/progress`, `/api/updates/history`, `/api/updates/log` (the last lines of the log of the process, values after token or secret hidden), `/api/updates/copies` (read only) and `/api/updates/check`, `/api/updates/plan`, `/api/updates/apply`, `/api/updates/rollback`, `/api/updates/discard` (administrator, this computer only). The progress also travels as server-sent events on `/api/updates/stream` (the page uses it while an update runs and falls back to asking every second and a half when the browser or the connection does not allow it).

1. Detects the installation: folder, version, edition (Complete or Lite), configuration, data, ports, whether the monitor is running, container or service.
2. Lists every version published on GitHub (no token needed) with its date and notes, and marks the installed one and the latest. Without a connection, give it a zip with `--zip`.
3. You choose the target version. A lower one is a downgrade: it asks for `--allow-downgrade`.
4. Shows the PLAN as a dry run: the chain of steps between the two versions (read from the registry of migrations), what changes in YOUR configuration, the changes of behaviour you will notice and every incoherence found.
5. Applies it: a copy first, the SHA-256 checked against SHA256SUMS, the zip unpacked into a new folder and inspected (paths with `..`, links, size), the product copied, your own lines of the launchers put back, the configuration migrated, the layout migrated, and optionally the monitor started and `/api/health` checked.
6. If anything fails it returns to the previous state by itself and writes a report. Every update is added to the history (`update_history.jsonl`) and the last one can be undone with the command `rollback`. `rollback` also undoes an update whose process died half way (the computer was switched off, the program was closed). Before putting the copy back, the settings and data that changed since it was taken are copied into its `left_behind` folder.

## Commands

Without a command the page opens. The commands answer once (add `--json` for a document):

| Command | Meaning |
|---|---|
| `status` | what is installed and what the checks find |
| `releases` | every published version |
| `plan` | the dry run for a target |
| `apply` | do it (`--dry-run` only shows the plan) |
| `migrate` | only migrate a configuration file, see below |
| `rollback` | go back to the version before the last update |
| `history` | the updates made on this installation |
| `copies` | the copies in the folder of copies: name, state, versions, size, and which one the way back needs |
| `discard` | `discard --name COPY` deletes ONE copy after you confirm (`--yes` skips the question); the copy the way back needs only with `--force`; a copy of a running update never |
| `log` | the last lines (`--lines N`, at most 2000) of the log of the process of the last update, with the values after token, secret or password hidden |

## Options

| Option | Meaning |
|---|---|
| `--dir` | the installation (default: where the file lives, looking upwards) |
| `--to` | target version (default: the latest) |
| `--from` | migrate: the version the file comes from |
| `--config` | migrate: a configuration file |
| `--zip` | use this zip instead of GitHub |
| `--sha256` | expected SHA-256 of the zip |
| `--dry-run` | only show the plan |
| `--apply` | migrate: write the result |
| `--yes` | do not ask for confirmation; with `--json` nothing is asked, so `apply` and `rollback` need it |
| `--json` | the answer as one JSON document |
| `--keep-old-defaults` | write the old default of every setting you never set, so the behaviour does not change |
| `--adopt-new-defaults` | also move the settings that still hold the old default to the new one |
| `--start` | start the monitor afterwards and check it |
| `--handover` | the monitor that started this process stops by itself: wait for it, apply, start it again (a failed start brings the previous version back) |
| `--systemd-unit` | the systemd USER service that runs the monitor (`systemctl --user`): it is stopped before applying and started after, instead of starting the monitor directly. Never with sudo; a system service is not touched |
| `--status-file` | write the progress to this JSON file (the Updates menu reads it) |
| `--edition` | complete or lite, when it cannot be told |
| `--allow-downgrade` | permit a lower version |
| `--allow-unsigned` | install a zip that carries no signature (only versions before 2.2.0; without it nothing unsigned is installed) |
| `--allow-container` | work inside a container anyway (the image is not replaced) |
| `--no-gh` | do not use the `gh` program, only the public API |
| `--backups` | folder of copies (default: update_backups in the installation) |
| `--restore-data` | yes, no or auto: what the return does with the data |
| `--port` | port of the page |
| `--no-browser` | do not open the browser |
| `--tk` | the window |
| `--console` | the text menu |
| `--lang` | language: en es de fr it ja zh pt |

## Your configuration and the changed defaults

- The registry of migrations (JSON files versioned in every release, `assets/migrations/`) says for each version what changed: settings renamed, removed or added, new defaults, files moved, changes of behaviour. The updater applies the chain of the versions you jump over.
- By default it keeps what you set explicitly and adopts a new default only where you never defined the setting. A change of behaviour (for example a feature that is now off by default) is told in the report; `--keep-old-defaults` pins the old behaviour, `--adopt-new-defaults` moves everything to the new one.
- `migrate` works on a file alone: `monitor_updater.py migrate --from 2.0.1 --to 2.0.8 --config my.json` shows the result, `--apply` writes it (after a copy). Secrets are masked in every report.

## Checks before applying

- Blocking: the monitor is running, the SHA-256 does not match, the zip is unsafe, not enough disk space, data from a newer schema than the target, a container, an update already pending.
- Warnings: settings that no longer exist or changed type or range, values out of range, duplicated keys, a port taken by another program, a launcher you changed, a step that needs another one first. Each warning has a suggested action.

## Safety and the way back

- It listens only on 127.0.0.1 with an ephemeral token, refuses cross-site requests, runs nothing from the zip, uses no shell and writes only inside the installation and the folder of copies.
- Before changing anything it makes a copy of the package, the configuration and the data; if a step fails the copy is restored and a report written. If even the return fails, the copy is intact and the report says how to restore it by hand.
- Offline: `--zip FILE` with `--sha256` (or a SHA256SUMS next to it). Docker: the volume is updated, the image is not replaced from inside (`--allow-container` to force).
- The page shows the copies and a button **Discard copy** for each one (it asks first, and twice for the copy the way back needs), and a button to read the whole log of the process of the last update. Discarding deletes only that copy, never the installation or the data, and is written in the history.
- The updater that runs without the monitor has the same: its page in the browser (buttons **Copies** and **Process log**, and **Discard copy** on each copy, with the same questions), its text menu (options 7 to 9) and its window (Tkinter).

## Exit codes

| Code | Meaning |
|---|---|
| 0 | done, or nothing to do |
| 2 | wrong use |
| 3 | blocked by a check, nothing changed |
| 4 | download, SHA-256 or zip failed, nothing changed |
| 5 | failed and the previous state was restored |
| 6 | failed and the return failed too: restore the copy by hand |
| 7 | no connection to GitHub and no zip given |
| 8 | not confirmed |

## The notice names the command of your way of installing

The notice of a newer version (console, About, `/api/about`) now says the exact command for the way this monitor was installed, in the field `command` next to `channel`: the unpacked product (`py -3 monitor/bin/monitor_cli.py update`), a service manager (`... update apply --systemd-unit <unit>`), a container (`docker pull ghcr.io/juanenrac/tools-github-actions-monitor:<version>`), pipx, uv or an extension of the `gh` command. Nothing is run by the notice.
## Guards of the service helper

With `updates.systemd_helper` (or `--systemd-unit`) the updater now checks the service before it touches it: a unit whose working directory and command do not point to THIS folder belongs to another installation and is neither stopped nor started; a unit is not started while something else (a monitor in the foreground) answers on its port; a restart is not taken for done while the process is still the old one (the unit must show a new PID); and `update status --systemd-unit UNIT` lists only the errors of the service since its last start. These are read-only questions to `systemctl --user show` and `journalctl --user`; a question that cannot be answered blocks nothing.
