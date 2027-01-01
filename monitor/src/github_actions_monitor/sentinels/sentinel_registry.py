# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The sentinels of the complete edition, by name (1.7.1): `ci` and, since 1.7.3, `collab` (off until `sentinels.collab.enabled` is true), `security` and, since 2.1.1, `supply` and `delivery` (all off until their `enabled` is true). The next ones are added to `_registry()` and nothing else of the monitor changes.

`config["sentinels"][name]["enabled"]` switches one on or off. Without it the old setting decides: the CI sentinel follows `sentinel.enabled` exactly as before. The options of
`config["sentinels"]["ci"]` are the same ones as `sentinel.*` (the old block keeps working; where both say something, the new block wins).

The lite edition does not load this module.
"""
import time

from github_actions_monitor import i18n
from github_actions_monitor.sentinels import sentinel_base
from github_actions_monitor.app import degraded


def _registry():
    from github_actions_monitor.sentinels import sentinel_ci
    from github_actions_monitor.sentinels import sentinel_collab
    from github_actions_monitor.sentinels import sentinel_security
    from github_actions_monitor.sentinels import sentinel_supply
    from github_actions_monitor.sentinels import sentinel_delivery
    return {sentinel_ci.SentinelCI.name: sentinel_ci.SentinelCI, sentinel_collab.SentinelCollab.name: sentinel_collab.SentinelCollab,
            sentinel_security.SentinelSecurity.name: sentinel_security.SentinelSecurity,
            sentinel_supply.SentinelSupply.name: sentinel_supply.SentinelSupply,
            sentinel_delivery.SentinelDelivery.name: sentinel_delivery.SentinelDelivery}


def section(config, name):
    value = ((config or {}).get("sentinels") or {}).get(name) if isinstance((config or {}).get("sentinels"), dict) else None
    return value if isinstance(value, dict) else {}


def is_enabled(config, name):
    """True when the sentinel `name` must run: the new block first, then the old one (only the CI sentinel has one)."""
    flag = section(config, name).get("enabled")
    if isinstance(flag, bool):
        return flag
    if name == "ci":
        old = (config or {}).get("sentinel")
        return not (isinstance(old, dict) and old.get("enabled") is False)
    return False


def effective_config(config, name):
    """The configuration a sentinel is built with: the old block of the CI sentinel under `sentinel`, overridden by what `sentinels.<name>` says."""
    merged = dict(config or {})
    if name == "ci":
        block = dict(merged.get("sentinel")) if isinstance(merged.get("sentinel"), dict) else {}
        block.update(section(config, name))
        block["enabled"] = is_enabled(config, name)
        merged["sentinel"] = block
    return merged


class SentinelRegistry:
    def __init__(self):
        self.items = {}

    @classmethod
    def build(cls, ctx, config):
        """One instance of every registered sentinel, switched on or off by the configuration."""
        registry = cls()
        for name, kind in _registry().items():
            registry.items[name] = kind(ctx, effective_config(config, name))      # each one reads its own `enabled` from the configuration it is given
        return registry

    def get(self, name):
        return self.items.get(name)

    def names(self):
        return sorted(self.items)

    def start(self):
        for sentinel in self.items.values():
            if getattr(sentinel, "enabled", True):
                sentinel.start()

    def stop(self):
        for sentinel in self.items.values():
            sentinel.stop()

    def tick_due(self, now=None):
        """Runs `tick()` of every enabled sentinel whose time has come, each on its own clock; returns the names that ran. A failing one is skipped and the others still run."""
        now = time.time() if now is None else now
        ran = []
        for name in self.names():
            sentinel = self.items[name]
            if not getattr(sentinel, "enabled", True) or not sentinel.due(now):
                continue
            try:
                sentinel.tick()
            except Exception:   # noqa: BLE001
                pass
            sentinel.last_tick = now
            ran.append(name)
        return ran

    def status(self):
        """The status of every sentinel, each with its `lifecycle` (see `sentinel_base.lifecycle`)."""
        out = {}
        for name in self.names():
            status = self.items[name].get_status()
            out[name] = {**status, "lifecycle": sentinel_base.lifecycle(status)} if isinstance(status, dict) and "lifecycle" not in status else status
        return out

    def alerts(self):
        """The alerts of every enabled sentinel in one list, the worst first."""
        out, failed = [], []
        for name in self.names():
            if getattr(self.items[name], "enabled", True):
                try:
                    out.extend(self.items[name].get_alerts())
                except Exception as error:   # noqa: BLE001 - the others still answer, and the list says which one did not
                    degraded.note("loop.extra", error)
                    failed.append(name)
                    out.append({"id": f"system.sentinel_failed:{name}", "code": "system.sentinel_failed", "level": "warning", "sentinel": "system", "repo": None, "title": i18n.t("alerts.sentinel_failed", name=name),
                                "details": {}, "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "account_id": ""})
        self.failed = failed
        order = {level: i for i, level in enumerate(reversed(sentinel_base.LEVELS))}
        return sorted(out, key=lambda a: (order.get(a["level"], 9), a["sentinel"], a["id"]))

    def metrics(self):
        return {name: self.items[name].get_metrics() for name in self.names()}
