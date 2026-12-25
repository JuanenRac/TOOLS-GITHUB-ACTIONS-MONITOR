<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](LITE.md) | [🇪🇸 Español](LITE_spa.md) | **🇫🇷 Français** | [🇮🇹 Italiano](LITE_ita.md) | [🇩🇪 Deutsch](LITE_deu.md) | [🇨🇳 简体中文](LITE_zho.md) | [🇯🇵 日本語](LITE_jpn.md) | [🇵🇹 Português](LITE_por.md)

# L'édition lite

Un second produit, plus simple, dans le même paquet : la page de ce qui tourne et de ce qui échoue, sans la sentinelle. Pour qui veut seulement surveiller ses runs.

|  | Complète | Lite |
|---|---|---|
| Démarrage | `MONITOR_GITHUB_ACTIONS` (`.bat` / `.sh` / `.command`) | `MONITOR_LITE_GITHUB_ACTIONS` (les trois mêmes) |
| Port | 8765 | 8766 |
| Onglets | Maintenant, Alertes, IA, Graphiques, Résumé, Sentinelle CI, Sentinelle collab, Sentinelle sécurité, Sentinelle de livraison, Sentinelle de chaîne d'approvisionnement, Tendance quotidienne, Hier vs aujourd'hui, Santé de l'équipe, Flotte, Dépôts, Rapports, Rapports planifiés, Leçons, Historique, Mises à jour, Réglages | Maintenant, Graphiques, Dépôts, Historique, des Réglages courts |
| En-tête | toutes les tuiles, préparation, signature | en cours, en file, échecs et succès de 24 h, minutes de calcul, issues, rouges sur main, dépôts, quota, connexion |
| Sentinelle (alertes, releases, file de signature, préparation, linter) | oui | non : elle n'est même pas importée |
| Analyses, notifications, webhook, IA, sorties Prometheus / Grafana | oui, désactivés tant que vous ne les activez pas | non : ces chemins répondent 404, sauf les canaux du flux pour un outil d'IA (`/api/ai/state`, `/api/ai/index`, `/api/ai/briefs`, `/api/ai/brief`, `/api/ai/alerts`, `/api/ai/stream`, `/api/ai/ack`, `/api/skills`) |
| Configuration | `actions_monitor.json` | `actions_monitor_lite.json` (créé au premier démarrage ; la sentinelle y est désactivée) |
| Fichiers d'état | `etag_cache.json`, `analytics_history.json`... | les mêmes noms avec le suffixe `_lite` |

Comment la démarrer : `MONITOR_LITE_GITHUB_ACTIONS.bat` sous Windows, `./MONITOR_LITE_GITHUB_ACTIONS.sh` sous Linux, double-clic sur `MONITOR_LITE_GITHUB_ACTIONS.command` sous macOS, ou `python bin/actions_monitor.py --lite` (aussi `MONITOR_MODE=lite`). Elle écoute sur `127.0.0.1:8766` ; la complète peut donc tourner en même temps.

Les Réglages courts contiennent le compte (`github_owner`), les dépôts et écosystèmes à surveiller (`repos`, `ecosystems`, `exclude`), le délai d'actualisation (`refresh_seconds`), la langue et le thème. « Rouges sur main » compte les workflows dont le dernier run terminé a échoué. Pour avoir ensuite la sentinelle et le reste, lancez la complète : rien à migrer. Au premier démarrage, `actions_monitor_lite.json` copie depuis `actions_monitor.json` (s'il existe) le compte, les dépôts et écosystèmes à surveiller, les fichiers de catalogue et la langue, et le dit dans la console ; il ne copie jamais la sentinelle, l'IA, le webhook, les sorties ni les notifications. Sans ce fichier, il surveille tous les écosystèmes (`"ecosystems": "all"`). Le navigateur retient le thème séparément pour chaque port. L'édition lite n'écrit ni `ci_red.json` ni file de signature et garde ses propres fichiers d'état ; si vous donnez un jour un `sentinel.ci_red_file` aux deux éditions, ne les pointez pas vers le même fichier.

## La ligne de commande

`python bin/monitor_cli.py status --lite`, `doctor --lite` et `health --lite` interrogent le moniteur lite sur le port 8766 (voir [CLI_fra.md](CLI_fra.md)) ; les commandes qui demandent des comptes ou des sentinelles sont refusées. La page a aussi la barre d'état au pied et les tableaux triables.

## Stockage

L'édition lite ne garde que de simples fichiers : pas de base de données, pas de tâche de conservation et aucune des options de [STORAGE_fra.md](STORAGE_fra.md).
