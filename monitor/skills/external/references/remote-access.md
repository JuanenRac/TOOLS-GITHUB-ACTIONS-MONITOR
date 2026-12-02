<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

# A monitor that is reached from another machine

By default the monitor answers only the computer it runs on. A person may open it to a phone, a tablet or another computer in four ways, from the safest to the least safe: a private network (VPN) between the two machines, a tunnel with its own login, an open port behind a proxy that speaks HTTPS (the last resort), or only notifications with no connection at all. All of the first three use the same network mode: `listen.network` on, the access token on every request, and `listen.host` set to the address of this computer on that network (the addresses of a VPN such as 100.64.0.0/10 are accepted). You never set this up yourself: a change of the network settings is made by a person, at the computer of the monitor.

## What you may rely on

- Without a valid access token a request is refused, and a wrong token locks its address after `listen.max_failed_attempts`. The token must be long and random: the monitor ignores one shorter than 16 characters and calls one shorter than 32 weak. Never ask for it, print it, put it in an address or keep it in a file you write; if you need it, read it from the file the person named, send it as a header, and do not log it.
- `listen.allowed_networks` (empty = any address) limits which addresses may reach the monitor; any other address is refused before its token is even looked at, and the person at the computer itself is never refused. Behind a proxy on the same machine it needs `listen.trusted_proxy`, or every visitor looks like the proxy.
- A refused request (wrong token, locked address, address outside the list) leaves one line in the audit of the accesses, at most one a minute per address, with the address, the route and the kind and never the token.
- A phone or tablet paired with a QR code (`pairing.enabled`, off) only READS by default: its token cannot acknowledge, change or ask the assistant to act unless `pairing.allow_actions` is on, and a device that tries is told so. Anything that acknowledges or approves still has to happen at the computer of the monitor.
- A user with the role `viewer` can be kept away from private repositories (`auth.hide_private_from_viewers`, off); with it on, absent means hidden, not clean.

## The exposure verdict

`python bin/monitor_cli.py doctor` ends its exposure line with `verdict: OK` or `verdict: RISK` and the codes that apply; the monitor says the same when it starts. It never prints the token, it only measures it, and it changes nothing by itself.

| code | meaning |
| --- | --- |
| `network_no_tls` | the network mode without a certificate or a declared proxy: the token and the data travel in clear text |
| `token_short_ignored` | the token of the environment has fewer than 16 characters; it is ignored and a new one is made at each start |
| `token_weak` | fewer than 32 characters, or very few different ones |
| `lockout_loose` | more than 20 wrong attempts allowed |
| `query_access_on` | the token may travel in an address (`listen.query_access`) |
| `indexable` | search engines may list the page (`listen.noindex` off) |
| `ip_list_needs_proxy` | `listen.allowed_networks` is set behind a proxy but `listen.trusted_proxy` is off |

There is no second factor in the monitor itself: the second factor is the private network (the phone must be on it) or the login of the tunnel.

## What you do

- If a person asks you to check their setup, run `doctor`, read the verdict and the codes, and say in plain words what each means and which setting it names. Propose the change; do not make it.
- On `RISK`, say so first, before the work you were asked for. `network_no_tls` is the one that matters most.
- If you find the token, an address of a person or a VPN name in a log or a file, do not repeat it.
- Do not open a port, install a VPN or edit the network settings of the monitor on your own, and do not call a monitor that is reachable from the internet a safe one because it has a token.
