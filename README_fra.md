<!-- =============================================================================
TOOLS-GITHUB-ACTIONS-MONITOR
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/GITHUB_ACTIONS_MONITOR_BANNER.svg" alt="GitHub Actions Monitor" width="100%">
</p>

# GitHub Actions Monitor

<p align="center">
  <a href="README.md">🇺🇸 English</a> |
  <a href="README_spa.md">🇪🇸 Español</a> |
  <b>🇫🇷 Français</b> |
  <a href="README_ita.md">🇮🇹 Italiano</a> |
  <a href="README_deu.md">🇩🇪 Deutsch</a> |
  <a href="README_zho.md">🇨🇳 简体中文</a> |
  <a href="README_jpn.md">🇯🇵 日本語</a> |
  <a href="README_por.md">🇵🇹 Português</a>
</p>

<p align="center">
  <a href="https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases/latest"><img src="https://img.shields.io/github/v/release/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR?label=version&color=2EE6A6" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL-3.0-or-later">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB.svg" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Dependencies-none-2EE6A6.svg" alt="No dependencies">
  <img src="https://img.shields.io/badge/Languages-8-FFB300.svg" alt="8 languages">
  <img src="https://img.shields.io/badge/Tests-7107_passing-brightgreen.svg" alt="7107 tests (exact)">
</p>

> Surveille les workflows de tous vos dépôts et vous dit, sur une page locale, ce qui est rouge, ce qui est bloqué et ce qui vous attend.

**GitHub Actions Monitor** est un petit programme qui tourne sur votre propre ordinateur. Il interroge GitHub, avec votre propre connexion `gh`, sur les dernières exécutions de chaque workflow de vos dépôts, décide ce qui est vraiment rouge, signale l'important (sécurité, hygiène, versions prêtes, quota) et affiche tout sur une page web que seul votre ordinateur peut ouvrir. Il ne demande que Python et `gh`, par défaut ne stocke aucun jeton et ne fait que lire.

## Ce que c'est

- **Un surveillant qui tourne sur votre ordinateur** : il lit vos dépôts avec votre propre accès `gh` et dit ce qui est rouge, bloqué ou vous attend.
- **Une page locale** sur `127.0.0.1`, plus une ligne de commande et une vue terminal. Il ne faut que Python et `gh`.
- **Deux éditions** : *Lite* ne regarde que les exécutions. *Complete* a tout le reste de cette page.
- **Lecture seule sauf décision contraire** : les sentinelles ne font que lire. Les façons d'écrire sont dans [Ce qui peut écrire sur GitHub](#writes).
- **À vous** : les données restent sur votre ordinateur. Tout ce qui les envoie ailleurs (notifications, IA, exports), c'est vous qui l'activez.

## Ce qu'il fait

Comment lire : tout est **réservé à Complete** sauf mention *les deux éditions*. **Désactivé** signifie que rien ne se passe tant que vous ne l'activez pas.

### Surveiller

- **Rouge ou non, une seule règle** (les deux éditions) : la dernière exécution terminée de chaque workflow sur la branche par défaut. Les exécutions annulées ou ignorées ne masquent jamais un échec antérieur.
- **La page** (les deux éditions) : en cours, en file, historique et graphiques, du téléphone à la 4K, en huit langues, avec À propos et Aide hors ligne.
- **Écrans muraux (désactivés) et mode borne (désactivé)** : vue générale, flotte, en ce moment et sentinelles ; jusqu'à trois écrans de la page ([SCREENS](monitor/docs/SCREENS_fra.md)).
- **Quotas** (les deux éditions) : minutes facturables, quota de l'API, concurrence et jobs proches de la limite de 6 heures.
- **Ligne de commande** (quelques commandes aussi en Lite) : `bin/monitor_cli.py` (`status`, `alerts`, `doctor`, `score`) avec `--json` et des codes de sortie stables ([CLI](monitor/docs/CLI_fra.md)).

### Sentinelles et alertes

- **CI** (activée) : les contrôles des exécutions et des workflows, alertes de sécurité, hygiène, versions prêtes à publier et builds en attente de signature.
- **Collab, Security, chaîne d'approvisionnement et Delivery** (chacune désactivée) : tickets et pull requests qui ont besoin d'une personne ; Dependabot, analyse de code et de secrets et règles de branche ([guide](monitor/docs/SENTINEL_SECURITY_fra.md)) ; actions non figées et permissions larges ([guide](monitor/docs/SENTINEL_SUPPLY_fra.md)) ; versions et tags. Ce qui n'a pas pu être lu est nommé, jamais compté comme correct.
- **Analyseur de workflows** : versions épinglées et permissions, plus des règles facultatives sur de vraies attaques, chacune désactivée tant que vous ne l'activez pas ; un constat peut être mis en silence dans le fichier ([guide](monitor/docs/CONSOLE_TOOLS_fra.md)).
- **Une seule liste d'alertes** avec un filtre par origine et des mises en sourdine qui s'arrêtent seules.
- **CI externe** (désactivée, lecture seule) : Buildbot, GitLab CI, Jenkins et Azure Pipelines. Testée seulement contre des serveurs simulés ; Jenkins et Azure sont expérimentaux et ont leur propre interrupteur ([guide](monitor/docs/EXTERNAL_CI_fra.md)).
- **Posture** (désactivée, lecture seule) : comment les dépôts et l'organisation sont protégés, rapporté à OWASP et CIS. Ce n'est pas une certification ; les contrôles d'organisation n'ont été testés qu'avec des réponses inventées ([guide](monitor/docs/POSTURE_fra.md)).

### Comprendre

- **Score** (activé) : de 0 à 100 avec une lettre et une tendance, ou « données insuffisantes » ([SCORE](monitor/docs/SCORE_fra.md)).
- **Santé** de chaque dépôt et de l'équipe, d'abord ceux qui ont besoin d'une personne ([HEALTH](monitor/docs/HEALTH_fra.md)).
- **Analytique** (activée) : durées, attente, étapes, workflows instables ou ralentis. **Comparaison de périodes** (désactivée).
- **Rapports** à la demande, ou planifiés (désactivé) ([guide](monitor/docs/REPORT_SCHEDULE_fra.md)). TXT, PDF ou JSON d'un onglet.
- **Échecs et leçons** (activé, local) : un livre des échecs et un résumé avant de pousser ([LESSONS](monitor/docs/LESSONS_fra.md)).
- **Téléchargements et trafic** (désactivé) : un historique local avec CSV ; visites et clones exigent le droit de pousser ([TRAFFIC](monitor/docs/TRAFFIC_fra.md)).
- **Exécutions en cours en direct** (désactivé) : arbre exécution, tâches et étapes avec chronomètres, dépendances et file d'attente ; journaux à la fin d'une tâche ([FOLLOW](monitor/docs/FOLLOW_fra.md)).
- **Flotte par rôle et par groupe** ; API de lecture CCTray et sécurité (désactivées) ([guide](monitor/docs/FLEET_APIS_fra.md)).

<a name="writes"></a>

### Ce qui peut écrire sur GitHub

Les sentinelles et les vues ne font que lire. Ceci écrit :

- **Actions de la page** (désactivées) : relancer, annuler, fermer, fusionner, approuver, activer ou lancer un workflow. Seulement les actions que vous autorisez, et **chacune est confirmée** après affichage de ce qui sera envoyé ([guide](monitor/docs/COLLABORATION_fra.md)).
- **Commandes proposées par l'IA** (désactivé) : une personne approuve chacune.
- **Commandes par lots que vous tapez** : `dispatch --go`, `dispatch --real` et `finalize --execute`.
- **Automatiques, sans confirmation à chaque fois** (chacune désactivée) : une relance d'une exécution arrêtée par l'infrastructure (`teamwork.auto_rerun`, exige aussi les actions activées) ; demander à GitHub de renvoyer les livraisons de webhook perdues (`webhook.redeliver.enabled`) ; les webhooks temporaires du transport WebSocket.
- **Garder les planifications en vie** (désactivé) ne fait que proposer ; rien n'est envoyé sans votre confirmation. Non essayé sur un vrai dépôt.

Les nouvelles actions des vues de collaboration n'ont été testées qu'avec des réponses inventées.

### Prévenir

- **Notifications** (désactivées) : Telegram, Discord, Slack, Matrix, MQTT, ntfy, Teams, courriel, Apprise ou une adresse locale ; par utilisateur en mode équipe. Testées contre des serveurs simulés ([guide](monitor/docs/NOTIFICATIONS_fra.md)).
- **Sorties** (désactivées) : `ci_red.json`, métriques Prometheus et JSON pour Grafana.
- **Webhook entrant** (désactivé) : des événements signés mettent un dépôt à jour aussitôt.
- **API de lecture v1** : ouverte d'elle-même quand le moniteur tourne en service, fermée pour une personne ([guide](monitor/docs/API_V1_fra.md)).

### IA (facultative)

- **Assistant, résumés et discussion** (désactivés) : un modèle local ou l'API d'un fournisseur. La clé reste dans une variable d'environnement.
- **Analyse des nouveaux échecs** et **conseiller** (chacun désactivé) : le modèle donne la cause, l'endroit et quoi faire pour chaque nouvel échec réel et conseille sur ce que trouvent les sentinelles, dans ses propres plafonds ; il n'écarte ni ne modifie jamais rien ([guide](monitor/docs/AI_fra.md)).
- **Panneau de l'IA** (désactivé) : un onglet avec ce que dit l'IA (échecs, conseils, résumés, réponses) et sa dépense face aux plafonds, au besoin sur un écran mural, où l'écriture a son propre interrupteur ([guide](monitor/docs/AI_fra.md)).
- **Propositions** : l'IA suggère, les personnes décident ; elle n'exécute jamais une commande seule ([guide](monitor/docs/ASSISTANT_fra.md)).
- **Pour les outils d'IA externes** : un serveur MCP que vous lancez (lecture seule par défaut ; préparer une action par MCP est désactivé et une personne la confirme quand même dans le moniteur), un flux d'alertes, un flux en direct et deux skills ([SKILLS](monitor/docs/SKILLS_fra.md)).

### Équipes, téléphones et service

- **Plusieurs comptes**, un processus chacun ; fichiers ou SQLite ([ACCOUNTS](monitor/docs/ACCOUNTS_fra.md), [STORAGE](monitor/docs/STORAGE_fra.md)).
- **Mode équipe** (désactivé) : utilisateurs et rôles. **Mode réseau** (désactivé) : accès depuis un autre appareil, avec un jeton.
- **Téléphone** (désactivé) : installer la page comme application et l'appairer par QR code. Une application Android native **n'est pas disponible** : son dépôt ne contient qu'une ébauche.
- **Service** : image Docker officielle, Compose et une unité systemd ([guide](monitor/docs/DEPLOYMENT_fra.md)).
- **Démo publique** : une copie statique aux données inventées que vous pouvez construire ; rien ne la publie tout seul.

### Étendre, vérifier et se conformer

- **Extensions** (désactivées) : deux officielles, et celles signées par d'autres. Une signature n'est pas un bac à sable, et sous Windows et macOS une extension garde l'accès au réseau ([guide](monitor/docs/PLUGINS_fra.md)).
- **Secrets** (désactivé) : le jeton GitHub dans le trousseau du système, ou lu depuis Vault, SOPS, Bitwarden ou un coffre dans le nuage. Testé seulement contre des serveurs simulés et un Vault de développement.
- **Conformité** (désactivée) : mode strict en lecture seule (refuse toute écriture sur GitHub), politique réseau, rapport, rétention, conservation légale et journal des actions signé ou exporté. Le journal lui-même est activé. Ce n'est pas une certification ([guide](monitor/docs/COMPLIANCE_fra.md)).
- **Versions signées** : depuis la 2.2.0 le programme de mise à jour vérifie la signature. Une 2.1.x installée ne la vérifie pas pour ce premier saut ([UPDATE](monitor/docs/UPDATE_fra.md)).
- **Avis de nouvelle version** (activé) : il n'installe jamais seul.

## Ce qu'il fait gagner

Utiliser le moniteur plutôt que de consulter Actions à la main fait gagner du temps. C'est une **estimation, pas une mesure** : environ **85-95 % du temps passé à surveiller la CI et à trier les échecs** et, par conséquent, environ **15-25 % de la productivité globale d'une équipe** qui travaille sur de nombreux dépôts. Elle suppose que, sans le moniteur, quelqu'un ouvre l'onglet Actions de chaque dépôt pour voir ce qui est rouge et lit chaque journal en échec pour trouver la cause, que des échecs surviennent chaque semaine et que la surveillance et le tri occupent environ un sixième à un tiers du temps de travail (les deux chiffres ne concordent que sous cette hypothèse). Avec peu de dépôts, ou si personne ne surveille à la main aujourd'hui, le gain est bien plus faible.

| Tâche | Sans le moniteur | Avec le moniteur | Gain estimé |
| --- | --- | --- | --- |
| Surveiller chaque workflow de chaque dépôt | Ouvrir sans cesse l'onglet Actions de chaque dépôt | Une page et une liste d'alertes qui se mettent à jour seules | 85-95 % |
| Décider ce qui est vraiment rouge | Comparer les exécutions à l'œil (les exécutions annulées et ignorées cachent des échecs) | Une règle : la dernière exécution terminée de chaque workflow sur la branche par défaut | 85-95 % |
| Trouver la cause d'une exécution en échec | Ouvrir l'exécution, le job et le journal | L'alerte nomme déjà le workflow et l'échec, avec les leçons qui correspondent | 85-95 % |
| Apprendre un échec à temps | S'en apercevoir plus tard, ou quand quelqu'un le dit | Alertes, notifications et un résumé pour les outils d'IA | 85-95 % |
| Ne pas répéter une erreur connue, sécurité, hygiène et versions prêtes | Dépend de la mémoire et de revues manuelles | Bibliothèque de leçons et sentinelles | Non chiffré |

Méthode, hypothèses et comment le mesurer dans votre propre usage: [`monitor/docs/PRODUCTIVITY_fra.md`](monitor/docs/PRODUCTIVITY_fra.md).

## En un coup d'œil

| | |
|---|---|
| **Version** | **2.2.6** · [toutes les versions](https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases) |
| **Prérequis** | Python 3.11+ et la CLI GitHub (`gh auth login`) ; rien d'autre (la vue console utilise le paquet optionnel `rich`) |
| **S'ouvre** | sur une page `127.0.0.1` uniquement, en huit langues |
| **Écrit sur GitHub** | jamais depuis une sentinelle ; actions de la page et de l'IA et commandes par lots demandent votre confirmation ; quelques automatismes existent, tous désactivés ([liste](#writes)) |
| **Exporte** | `ci_red.json`, des métriques Prometheus et du JSON pour Grafana (tout désactivé tant que vous ne l'activez pas) |

<!-- glance:begin -->

**Mesuré aujourd'hui** (v2.2.6)

| | |
|---|---|
| **Maturité** | functional |
| **Tests** | 7107 tests, exact, compté par l'exécuteur de tests (`python -m unittest discover -s monitor/tests`) |
| **Réglages** | 1366 réglages, tous avec aide |
| **Langues** | 8 (anglais, espagnol, allemand, français, italien, japonais, chinois et portugais) |
| **Testé dans le CI sur** | ubuntu, windows, Python 3.11, 3.13 |

## État du projet

Chaque ligne est une partie de ce dépôt et le voyant dit où elle en est aujourd'hui : ce que les tests et le CI peuvent montrer et ce qui a tourné pour de vrai, pas ce qui est prévu.

🟢 Fait et vérifié · 🟡 Fonctionne, avec des limites connues · 🟠 En partie fait ou pas encore vérifié · 🔴 Pas fait ou ne fonctionne pas

| Domaine | État | Ce que cela veut dire ici |
|---|---|---|
| Moniteur et page | 🟢 | Tourne chaque jour sur un vrai compte ; les tests tournent dans le CI sous Ubuntu et Windows. |
| Sentinelle (A1..A13) | 🟢 | Tourne chaque jour sur un vrai compte ; ses niveaux et lignes sont testés avec des fixtures. |
| Notifications | 🟡 | Testées contre des serveurs simulés ; tous les canaux n'ont pas été essayés avec le vrai service. |
| Connexion à un outil d'IA et MCP | 🟡 | Le flux, l'état, le flux en direct, le hook et les outils MCP sont testés avec un vrai serveur et un client simulé ; aucun utilisateur indépendant ne les a encore utilisés. |
| Édition lite | 🟡 | Testée dans le CI et partage les canaux et réglages de la complète ; peu d'usage réel jusqu'ici. |
| GitHub App, panneau central et mode économe | 🟠 | Nouveau : testé avec des serveurs et fichiers simulés ; pas encore tourné longtemps avec le vrai service. |
| Score de chaque compte | 🟡 | Testé avec des séries synthétiques, des jeux d'essai et des serveurs simulés ; il n'a pas encore été observé pendant des semaines sur de vrais comptes. |
| Image Docker et mode service | 🟡 | L'image est construite et testée dans la CI (sans root, en lecture seule, avec une connexion révoquée) ; encore peu de temps comme service de longue durée. |
| Mode équipe et plusieurs comptes | 🟡 | Testé avec de vrais processus et des utilisateurs simulés ; une vraie équipe ne l'a pas utilisé longtemps. |
| Stockage (fichiers et SQLite) | 🟡 | Testé avec les deux supports et les migrations entre eux ; une base de données de plusieurs mois n'a pas encore connu de mise à jour. |
| Linux et macOS | 🟠 | Linux n'est testé que dans le CI ; macOS n'est pas testé dans le CI pour l'instant ; l'usage quotidien est sous Windows. |

<!-- glance:end -->

## Architecture

<p align="center"><img src="images/architecture.svg" alt="Architecture" width="640"></p>

## Commencez ici : quelle édition ?

| Si vous voulez... | Démarrage | Port |
|---|---|---|
| voir ce qui tourne et ce qui échoue, rien de plus (**commencez ici**) | `MONITOR_LITE_GITHUB_ACTIONS` | 8766 |
| tout le compte surveillé pour vous : alertes, releases, signature, préparation, analytique | `MONITOR_GITHUB_ACTIONS` (avec la [sentinelle](monitor/docs/SENTINEL_fra.md)) | 8765 |

La fenêtre de console indique laquelle tourne, dans son titre et sa première ligne. Encore un doute ? `python bin/actions_monitor.py --demo` ouvre la page avec des données inventées et `--doctor` vérifie votre installation. [Vos cinq premières minutes](monitor/docs/FIRST_STEPS_fra.md)

## Démarrage rapide

1. Installez Python 3.11 ou plus récent et la [CLI GitHub](https://cli.github.com/), puis lancez `gh auth login`.
2. Téléchargez ce dépôt (ou le zip de la dernière release) et ouvrez le dossier `monitor`.
3. Démarrez-le : Windows `MONITOR_GITHUB_ACTIONS.bat`, Linux `./MONITOR_GITHUB_ACTIONS.sh`, macOS double-clic sur `MONITOR_GITHUB_ACTIONS.command`, ou `python bin/actions_monitor.py` partout.
4. Ouvrez l'adresse affichée (`http://127.0.0.1:<port>`). Au premier démarrage, il crée `actions_monitor.json` à partir de l'exemple.
5. Ouvrez **Réglages** pour indiquer votre compte GitHub, les écosystèmes (groupes de dépôts par préfixe de nom) et le reste.

> Vous mettez à jour depuis une version antérieure à la 1.5.0 ? [`monitor/docs/MIGRATING_fra.md`](monitor/docs/MIGRATING_fra.md)

## L'édition lite

Un second produit, plus simple, dans le même paquet : la page de ce qui tourne et de ce qui échoue, sans la sentinelle. Pour qui veut seulement surveiller ses runs.

|  | Complète | Lite |
|---|---|---|
| Démarrage | `MONITOR_GITHUB_ACTIONS` (`.bat` / `.sh` / `.command`) | `MONITOR_LITE_GITHUB_ACTIONS` (les trois mêmes) |
| Port | 8765 | 8766 |
| Onglets | Maintenant, Sentinelle, Graphiques, Dépôts, Historique, Réglages | Maintenant, Graphiques, Dépôts, Historique, des Réglages courts |
| En-tête | toutes les tuiles, préparation, signature | en cours, en file, échecs et succès de 24 h, minutes de calcul, issues, rouges sur main, dépôts, quota, connexion |
| Sentinelle (alertes, releases, file de signature, préparation, linter) | oui | non : elle n'est même pas importée |
| Analytique, notifications, webhook, IA, sorties Prometheus / Grafana | oui ; analytique activée, le reste désactivé tant que vous ne l'activez pas | non : ces chemins répondent 404 |
| Configuration | `actions_monitor.json` | `actions_monitor_lite.json` (créé au premier démarrage ; la sentinelle y est désactivée) |
| Fichiers d'état | `etag_cache.json`, `analytics_history.json`... | les mêmes noms avec le suffixe `_lite` |

[`monitor/docs/LITE_fra.md`](monitor/docs/LITE_fra.md)

## Captures d'écran

### La page

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_now_light.png"><img src="docs/screenshots/web_now_dark.png" alt="Maintenant" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_menu_groups_light.png"><img src="docs/screenshots/web_menu_groups_dark.png" alt="Le menu en groupes : Surveiller, Sentinelles, Équipe, Rapports et apprentissage" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_palette_light.png"><img src="docs/screenshots/web_palette_dark.png" alt="La palette Ctrl+K : une zone de recherche pour tout onglet, dépôt ou action" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_update_notice_light.png"><img src="docs/screenshots/web_update_notice_dark.png" alt="La fenêtre qui annonce une nouvelle version" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_ci_light.png"><img src="docs/screenshots/web_sentinel_ci_dark.png" alt="Sentinelle : CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_external_ci_light.png"><img src="docs/screenshots/web_external_ci_dark.png" alt="Sources CI externes : ce que dit chacune et pourquoi l'une n'a pas pu être lue" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_collab_light.png"><img src="docs/screenshots/web_sentinel_collab_dark.png" alt="Sentinelle : collaboration" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_delivery_light.png"><img src="docs/screenshots/web_sentinel_delivery_dark.png" alt="Sentinelle de livraison : ce qui est construit mais pas encore livré" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_supply_light.png"><img src="docs/screenshots/web_sentinel_supply_dark.png" alt="Sentinelle de la chaîne d'approvisionnement : actions non épinglées et permissions larges" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_security_light.png"><img src="docs/screenshots/web_sentinel_security_dark.png" alt="Sentinelle de sécurité avec des constats" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_posture_light.png"><img src="docs/screenshots/web_posture_dark.png" alt="Rapport de posture des dépôts et de l'organisation face à OWASP et CIS" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compliance_light.png"><img src="docs/screenshots/web_compliance_dark.png" alt="Rapport de conformité de l'installation : chaque ligne vérifiée ou déclarée" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_collaboration_light.png"><img src="docs/screenshots/web_collaboration_dark.png" alt="Vues de collaboration : ce qui attend une personne et ce qui pourrait être fait" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_roles_groups_light.png"><img src="docs/screenshots/web_roles_groups_dark.png" alt="Flotte par rôle de workflow et par groupe" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_traffic_light.png"><img src="docs/screenshots/web_traffic_dark.png" alt="Téléchargements et trafic : trente jours de téléchargements, de visites et de clones de chaque dépôt" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_follow_light.png"><img src="docs/screenshots/web_follow_dark.png" alt="Vue en temps réel : les exécutions en cours, tâche par tâche et étape par étape, avec leur chronomètre" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_screen_group.png" alt="Écran mural d'un groupe" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_proposals_light.png"><img src="docs/screenshots/web_proposals_dark.png" alt="Propositions de l'IA décidées par une personne" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_assistant_chat_light.png"><img src="docs/screenshots/web_assistant_chat_dark.png" alt="Discussion avec l'IA, avec des outils en lecture seule et les sources lues" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_extensions_light.png"><img src="docs/screenshots/web_extensions_dark.png" alt="Extensions : ce qui tourne, avec quelles autorisations et ce qui est isolé" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_trend_light.png"><img src="docs/screenshots/web_sentinel_trend_dark.png" alt="Tendance quotidienne : une ligne pour chaque chiffre" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_fleet_light.png"><img src="docs/screenshots/web_fleet_dark.png" alt="Flotte : tous les dépôts d'un coup d'œil" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_reports_light.png"><img src="docs/screenshots/web_reports_dark.png" alt="Rapports" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_report_dialog_light.png"><img src="docs/screenshots/web_report_dialog_dark.png" alt="Enregistrer le rapport d'un onglet : TXT, PDF ou JSON, avec la fenêtre Enregistrer sous du navigateur" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_theme_midnight.png" alt="Toute la page dans un autre thème (Midnight)" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_1080p.png" alt="Écran mural : vue d'ensemble" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_now_1080p.png" alt="Écran mural : en ce moment" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_sentinels_1080p.png" alt="Écran mural : sentinelles" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_rotate.png" alt="Écran mural qui tourne tout seul entre les trois écrans" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_midnight.png" alt="Écran mural avec le logo de l'organisation et son propre thème" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_alerts_light.png"><img src="docs/screenshots/web_alerts_dark.png" alt="Alertes : toutes les sentinelles dans une liste, avec des sourdines locales" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_light.png"><img src="docs/screenshots/web_sentinel_dark.png" alt="Sentinelle" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_queue_light.png"><img src="docs/screenshots/web_sentinel_queue_dark.png" alt="File de signature (le plus urgent d'abord)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_analytics_light.png"><img src="docs/screenshots/web_sentinel_analytics_dark.png" alt="A12 · Analyses : durées, temps en file, étapes et workflows instables" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_saved_light.png"><img src="docs/screenshots/web_sentinel_saved_dark.png" alt="Temps gagné : une estimation en minutes par semaine, tâche par tâche, dans l'analyse de la sentinelle CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_charts_light.png"><img src="docs/screenshots/web_charts_dark.png" alt="Graphiques" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compare_light.png"><img src="docs/screenshots/web_compare_dark.png" alt="Comparer les périodes : cette période face à la précédente" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_repositories_light.png"><img src="docs/screenshots/web_repositories_dark.png" alt="Dépôts" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_team_light.png"><img src="docs/screenshots/web_team_dark.png" alt="Équipe : la santé des dépôts, classée" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_history_light.png"><img src="docs/screenshots/web_history_dark.png" alt="Historique" width="92%"></picture></p>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_about_light.png"><img src="docs/screenshots/web_about_dark.png" alt="À propos" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_updater.png" alt="L'outil de mise à jour : toutes les versions publiées, pour passer à n'importe laquelle" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_updates_light.png"><img src="docs/screenshots/web_updates_dark.png" alt="Menu Système, Mises à jour : version installée et disponible" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_help_light.png"><img src="docs/screenshots/web_help_dark.png" alt="Aide, avec recherche et hors ligne" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_basic_light.png"><img src="docs/screenshots/web_settings_basic_dark.png" alt="Réglages · Essentiel : offre, quotas et découverte" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_now_light.png"><img src="docs/screenshots/web_network_now_dark.png" alt="Le mode réseau : la barre rouge persistante" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_notices_light.png"><img src="docs/screenshots/web_network_notices_dark.png" alt="La barre du pied : l'avis le plus important et la fenêtre avec tous" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_settings_light.png"><img src="docs/screenshots/web_network_settings_dark.png" alt="Réglages · le mode réseau avec son avertissement et le nom du proxy HTTPS" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_all_light.png"><img src="docs/screenshots/web_accounts_all_dark.png" alt="Tous les comptes : une carte par compte" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_one_light.png"><img src="docs/screenshots/web_accounts_one_dark.png" alt="La page d'un compte, avec le sélecteur" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_live_light.png"><img src="docs/screenshots/web_accounts_live_dark.png" alt="Vue En direct : le récepteur de webhook et le mode de travail" width="92%"></picture></p>

<details><summary><b>Réglages, sous-onglet par sous-onglet</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_interface_light.png"><img src="docs/screenshots/web_settings_interface_dark.png" alt="Réglages · Ce navigateur" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_general_light.png"><img src="docs/screenshots/web_settings_general_dark.png" alt="Réglages · Général" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_polling_light.png"><img src="docs/screenshots/web_settings_polling_dark.png" alt="Réglages · Actualisation et limites" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_cache_light.png"><img src="docs/screenshots/web_settings_cache_dark.png" alt="Réglages · Lectures et cache" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_quota_light.png"><img src="docs/screenshots/web_settings_quota_dark.png" alt="Réglages · Quota" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_sentinel_light.png"><img src="docs/screenshots/web_settings_sentinel_dark.png" alt="Réglages · Sentinelle" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_surface_light.png"><img src="docs/screenshots/web_settings_surface_dark.png" alt="Réglages · Contrôles de surface (A10)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_readiness_light.png"><img src="docs/screenshots/web_settings_readiness_dark.png" alt="Réglages · Préparation (A11)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_paths_light.png"><img src="docs/screenshots/web_settings_paths_dark.png" alt="Réglages · Dossiers et fichiers" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_outputs_light.png"><img src="docs/screenshots/web_settings_outputs_dark.png" alt="Réglages · Sorties pour d'autres outils" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_ai_light.png"><img src="docs/screenshots/web_settings_ai_dark.png" alt="Réglages · IA externe pour la sentinelle" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_webhook_light.png"><img src="docs/screenshots/web_settings_webhook_dark.png" alt="Réglages · Webhook entrant" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_notify_light.png"><img src="docs/screenshots/web_settings_notify_dark.png" alt="Réglages · Notifications" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_analytics_light.png"><img src="docs/screenshots/web_settings_analytics_dark.png" alt="Réglages · Analyses" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_lint_light.png"><img src="docs/screenshots/web_settings_lint_dark.png" alt="Réglages · Linter de workflows" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_console_light.png"><img src="docs/screenshots/web_settings_console_dark.png" alt="Réglages · Vue console" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_advanced_light.png"><img src="docs/screenshots/web_settings_advanced_dark.png" alt="Réglages · Avancé (optionnel)" width="92%"></picture></p>

</details>

<details><summary><b>Outils console</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_read_report_light.png"><img src="docs/screenshots/console_read_report_dark.png" alt="read_report.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_migrate_state_light.png"><img src="docs/screenshots/console_migrate_state_dark.png" alt="migrate_state.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_plan_light.png"><img src="docs/screenshots/console_plan_dark.png" alt="gha_dispatch_all.py plan" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_lint_light.png"><img src="docs/screenshots/console_lint_dark.png" alt="lint_workflows.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_tui_light.png"><img src="docs/screenshots/console_tui_dark.png" alt="tui.py" width="92%"></picture></p>

</details>

<details><summary><b>L'édition lite</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_now_light.png"><img src="docs/screenshots/web_lite_now_dark.png" alt="lite · Maintenant" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_charts_light.png"><img src="docs/screenshots/web_lite_charts_dark.png" alt="lite · Graphiques" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_history_light.png"><img src="docs/screenshots/web_lite_history_dark.png" alt="lite · Historique" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_settings_light.png"><img src="docs/screenshots/web_lite_settings_dark.png" alt="lite · Réglages" width="92%"></picture></p>

</details>

Chaque image suit le thème clair ou sombre de votre page GitHub.

*Données de démonstration : les dépôts et noms des images sont inventés.*

## Réglages

Tout se trouve dans `actions_monitor.json` (créé à partir de `monitor/assets/examples/actions_monitor.example.json`). L'onglet **Réglages** ne modifie qu'une liste fixe de clés, validées, avec une sauvegarde avant chaque enregistrement ; jetons et secrets ne sont jamais affichés ni écrits dans ce fichier. Écosystèmes, cibles de build et profils de lots sont des fichiers séparés que vous désignez (`ecosystems_file`, `targets_file`, `profiles_file`), avec des modèles neutres `*.example.json`. Référence complète : [`monitor/docs/SETTINGS_fra.md`](monitor/docs/SETTINGS_fra.md).

## Sorties pour Grafana et tableaux de bord

Tout est désactivé par défaut, local uniquement (`127.0.0.1`) et sans jeton supplémentaire. Une fois activé dans les réglages : `/metrics` (format Prometheus), `/api/outputs/grafana.json` et `/api/outputs/dashboard.json`, plus un tableau Grafana importable dans [`monitor/docs/grafana`](monitor/docs/grafana). Détails : [`monitor/docs/OUTPUTS_fra.md`](monitor/docs/OUTPUTS_fra.md). Le format de `ci_red.json` : [`monitor/docs/CI_RED_SCHEMA_fra.md`](monitor/docs/CI_RED_SCHEMA_fra.md).

## Sécurité

- **Cet ordinateur seulement** par défaut : écoute sur `127.0.0.1` et refuse tout autre `Host` ou `Origin`. Le mode réseau (désactivé) exige un jeton d'accès à chaque requête ; c'est du HTTP en clair sauf si vous ajoutez TLS, ne l'exposez donc jamais à Internet.
- **Aucun jeton stocké** par défaut : il utilise votre propre `gh`. Garder un jeton dans le moniteur est facultatif et désactivé.
- **Écriture sur GitHub** : exactement les cas de [Ce qui peut écrire sur GitHub](#writes). Le mode strict en lecture seule les refuse tous.
- **Mode équipe** (désactivé) : connexion, rôles, blocages et audit des accès ([DEPLOYMENT](monitor/docs/DEPLOYMENT_fra.md), [ACCOUNTS](monitor/docs/ACCOUNTS_fra.md)).
- **Limites** : les extensions d'autrui sont des programmes auxquels vous faites confiance ; le masquage ne reconnaît pas tous les secrets ; il n'y a pas de chiffrement au repos.

## Tests

Ils n'ont besoin ni de réseau ni de paquet supplémentaire :

```
python -m unittest discover -s monitor/tests
```

## Structure du dépôt

<p align="center"><img src="images/repository-structure.svg" alt="Structure du dépôt" width="100%"></p>

```
TOOLS-GITHUB-ACTIONS-MONITOR/
├── monitor/                            le programme
├── docs/                               architecture, captures, feuille de route
├── tools/                              images, guides et démo
├── deploy/                             image, compose, systemd
├── images/                             bannière et images
├── .github/                            CI et formulaires
├── CHANGELOG.md                        changements par version
├── LICENSE NOTICE AUTHORS              licences et auteur
├── CONTRIBUTING.md SECURITY.md         aider, signaler
├── SUPPORT.md CODE_OF_CONDUCT.md       aide et conduite
└── monitor/
    ├── MONITOR_GITHUB_ACTIONS.*        les lanceurs (double clic)
    ├── MONITOR_LITE_GITHUB_ACTIONS.*   l'édition lite
    ├── BATCH_GITHUB_ACTIONS.*          le menu des builds par lots
    ├── src/                            le paquet importable
    ├── assets/                         exemples, page, langues
    ├── bin/                            les commandes courtes (read_report, monitor_cli ...)
    ├── tests/                          tests hors ligne
    ├── docs/                           guides, démarrages rapides, schémas, Grafana
    ├── skills/                         les deux skills pour les IA
    └── tools/                          scripts de version et de migration
```

## Documentation

- [`monitor/docs/SETTINGS_fra.md`](monitor/docs/SETTINGS_fra.md): tous les réglages
- [`monitor/docs/OUTPUTS_fra.md`](monitor/docs/OUTPUTS_fra.md): métriques, Grafana et exports
- [`monitor/docs/CI_RED_SCHEMA_fra.md`](monitor/docs/CI_RED_SCHEMA_fra.md): le format de ci_red.json
- [`monitor/docs/CI_RED_BRIDGE_fra.md`](monitor/docs/CI_RED_BRIDGE_fra.md): amener ci_red.json vers un tableau de bord
- [`monitor/docs/WEBHOOK_fra.md`](monitor/docs/WEBHOOK_fra.md): le webhook entrant
- [`monitor/docs/CHATOPS_fra.md`](monitor/docs/CHATOPS_fra.md): commandes de chat en lecture seule pour Slack et Discord
- [`monitor/docs/SOUNDS_fra.md`](monitor/docs/SOUNDS_fra.md): un son pour chaque type d'événement
- [`monitor/docs/UPDATE_fra.md`](monitor/docs/UPDATE_fra.md): l'outil de mise à jour : passer à une autre version et migrer la configuration
- [`monitor/docs/OPS_fra.md`](monitor/docs/OPS_fra.md): Exploiter l'installation : sauvegarde complète, restauration, sauvegarde planifiée, purge à la demande, le doctor et ses codes de sortie, appliance avec systemd et Docker
- [`monitor/docs/LITE_fra.md`](monitor/docs/LITE_fra.md): L'édition lite
- [`monitor/docs/COMPLETE_INDIVIDUAL_fra.md`](monitor/docs/COMPLETE_INDIVIDUAL_fra.md): Édition complète pour une personne
- [`monitor/docs/COMPLETE_SERVICE_fra.md`](monitor/docs/COMPLETE_SERVICE_fra.md): Édition complète en service
- [`monitor/docs/COMPLETE_TEAM_fra.md`](monitor/docs/COMPLETE_TEAM_fra.md): Édition complète pour une équipe
- [`monitor/docs/API_fra.md`](monitor/docs/API_fra.md): L'API pour les clients
- [`monitor/docs/API_V1_fra.md`](monitor/docs/API_V1_fra.md): L'API de lecture v1, pas à pas
- [`monitor/docs/ASSISTANT_fra.md`](monitor/docs/ASSISTANT_fra.md): L'assistant : des questions fixes en lecture seule à votre IA
- [`monitor/docs/NOTIFICATIONS_fra.md`](monitor/docs/NOTIFICATIONS_fra.md): notifications et contrat des adaptateurs

- [`monitor/docs/SKILLS_fra.md`](monitor/docs/SKILLS_fra.md): les deux skills pour les IA, comment elles sont faites et comment les installer
- [`monitor/docs/SCREENS_fra.md`](monitor/docs/SCREENS_fra.md): tailles, orientation et plusieurs écrans
- [`monitor/docs/LESSONS_fra.md`](monitor/docs/LESSONS_fra.md): le livre des échecs, la bibliothèque de leçons et le résumé avant un push
- [`monitor/docs/AI_fra.md`](monitor/docs/AI_fra.md): l'assistant IA : fournisseurs, sécurité et actions
- [`monitor/docs/ANALYTICS_fra.md`](monitor/docs/ANALYTICS_fra.md): analyses, lectures conditionnelles et connexion perdue
- [`monitor/docs/CONSOLE_TOOLS_fra.md`](monitor/docs/CONSOLE_TOOLS_fra.md): le linter de workflows et la vue console
- [`monitor/docs/DEPLOYMENT_fra.md`](monitor/docs/DEPLOYMENT_fra.md): l'exécuter comme service (l'image officielle, Compose, systemd), derrière un proxy, quand GitHub révoque l'accès, permissions
- [`monitor/docs/LAYOUT_fra.md`](monitor/docs/LAYOUT_fra.md): les dossiers du moniteur, le passage depuis la 1.8.1 et la carte pour les IA
- [`monitor/docs/QUICKSTART_fr.txt`](monitor/docs/QUICKSTART_fr.txt): premiers pas, en huit langues
- [`monitor/docs/FIRST_STEPS_fra.md`](monitor/docs/FIRST_STEPS_fra.md) : vos cinq premières minutes
- [`monitor/docs/SENTINEL_fra.md`](monitor/docs/SENTINEL_fra.md) : la sentinelle et ses contrôles A1-A13
- [`monitor/docs/COLLAB_fra.md`](monitor/docs/COLLAB_fra.md) : la sentinelle Collab, l'onglet Alertes et les sourdines
- [`monitor/docs/SENTINEL_SECURITY_fra.md`](monitor/docs/SENTINEL_SECURITY_fra.md): La sentinelle de sécurité : Dependabot, analyse de code, secrets, protection des branches, permissions des workflows et CODEOWNERS, et ce qu'elle n'a pas pu vérifier
- [`monitor/docs/SENTINEL_SUPPLY_fra.md`](monitor/docs/SENTINEL_SUPPLY_fra.md): La sentinelle de chaîne d'approvisionnement : actions non épinglées, branches mobiles, permissions de workflow larges ou absentes et pull_request_target avec récupération, et ce qu'elle n'a pas pu lire
- [`monitor/docs/SENTINEL_DELIVERY_fra.md`](monitor/docs/SENTINEL_DELIVERY_fra.md): La sentinelle de livraison : entrées non publiées, étiquettes sans version, versions sans notes ni fichiers, versions qui ne concordent pas et épinglages en retard sur un contrat partagé, et ce qu'elle n'a pas pu lire
- [`monitor/docs/AUDIT_LOG_fra.md`](monitor/docs/AUDIT_LOG_fra.md): Le journal des actions : qui a changé quoi, la chaîne de hachages, qui le lit et les réglages
- [`monitor/docs/HEALTH_fra.md`](monitor/docs/HEALTH_fra.md): La santé d'un dépôt et de l'équipe : de quoi elle est faite, l'onglet Équipe, les liens directs et l'API
- [`monitor/docs/REPORT_SCHEDULE_fra.md`](monitor/docs/REPORT_SCHEDULE_fra.md): Rapports planifiés : le score, ce qui a changé, les dépôts qui demandent une personne et les alertes ouvertes en HTML et Markdown, l'horaire et les fichiers
- [`monitor/docs/CLI_fra.md`](monitor/docs/CLI_fra.md) : la ligne de commande comme client du moniteur
- [`monitor/docs/CLI_OPERATOR_fra.md`](monitor/docs/CLI_OPERATOR_fra.md) : la ligne de commande pour l'opérateur : formats, watch, completions et codes de sortie
- [`monitor/docs/KIOSK_fra.md`](monitor/docs/KIOSK_fra.md) : le moniteur sur une télévision ou un mur
- [`monitor/docs/ACCOUNTS_fra.md`](monitor/docs/ACCOUNTS_fra.md) : plusieurs comptes, un processus chacun
- [`monitor/docs/QUOTAS_fra.md`](monitor/docs/QUOTAS_fra.md) : quotas et offres de GitHub
- [`monitor/docs/MODES_fra.md`](monitor/docs/MODES_fra.md) : modes de travail : normal, rapide et turbo
- [`monitor/docs/EXTERNAL_CI_fra.md`](monitor/docs/EXTERNAL_CI_fra.md): Sources CI externes, lecture seule : Buildbot, GitLab CI, Jenkins, Azure Pipelines
- [`monitor/docs/PLUGINS_fra.md`](monitor/docs/PLUGINS_fra.md): Greffons (désactivés par défaut), leurs paquets, l'isolation et la lecture du jeton dans un coffre
- [`monitor/docs/POSTURE_fra.md`](monitor/docs/POSTURE_fra.md): Posture des dépôts et de l'organisation, lecture seule
- [`monitor/docs/COMPLIANCE_fra.md`](monitor/docs/COMPLIANCE_fra.md): Conformité : lecture seule stricte, politique réseau, rapport, conservation et conservation légale, journal des actions signé et exporté
- [`monitor/docs/TRAFFIC_fra.md`](monitor/docs/TRAFFIC_fra.md): Téléchargements et trafic
- [`monitor/docs/FOLLOW_fra.md`](monitor/docs/FOLLOW_fra.md): Exécutions en cours, suivies en direct
- [`monitor/docs/ECOSYSTEM_TOOLS_fra.md`](monitor/docs/ECOSYSTEM_TOOLS_fra.md): Les outils autour du moniteur et leur niveau de prise en charge
- [`monitor/docs/EDITIONS_fra.md`](monitor/docs/EDITIONS_fra.md): Complète et Lite : le contenu de chaque édition
- [`monitor/docs/COLLABORATION_fra.md`](monitor/docs/COLLABORATION_fra.md): Vues de collaboration et actions GitHub facultatives
- [`monitor/docs/FLEET_APIS_fra.md`](monitor/docs/FLEET_APIS_fra.md): Flotte par rôle et groupe, API CCTray et de sécurité, empreinte des rapports, site de démonstration
- [`monitor/docs/AI_CONNECTION_fra.md`](monitor/docs/AI_CONNECTION_fra.md): Connecter un outil d'IA : tout ce que dit le moniteur, en signaux, dans le résumé, le point d'accès, les outils MCP et le hook
- [`monitor/docs/AI_SETUP_PROMPT_fra.md`](monitor/docs/AI_SETUP_PROMPT_fra.md): Configurer le moniteur avec une IA : un prompt à coller dans votre assistant IA qui l'installe, vous demande ce que vous voulez et écrit la configuration
- [`monitor/docs/QUOTA_fra.md`](monitor/docs/QUOTA_fra.md): Plus de quota, moins de dépense : mode économe, le panneau central, une GitHub App et comment partager le quota
- [`monitor/docs/EXTRAS_fra.md`](monitor/docs/EXTRAS_fra.md): Extras facultatifs : le journal de l'étape en échec et un jeton en lecture seule de la GitHub App
- [`monitor/docs/SCORE_fra.md`](monitor/docs/SCORE_fra.md): Le score d'un compte : parties, états, API, la pastille de l'en-tête, l'alerte et les réglages
- [`monitor/docs/COMPARE_fra.md`](monitor/docs/COMPARE_fra.md): Comparer les périodes : cette période contre la précédente, les chiffres, le filtre de calendrier, les états sans nombre, l'API, la commande et les réglages
- [`monitor/docs/STORAGE_fra.md`](monitor/docs/STORAGE_fra.md): Stockage et conservation : fichiers ou SQLite, sauvegarde, migration et ce qui est gardé
- [`monitor/docs/ADVANCED_fra.md`](monitor/docs/ADVANCED_fra.md): Fonctions avancées (toutes désactivées par défaut)
- [`monitor/docs/AI_ALERTS_fra.md`](monitor/docs/AI_ALERTS_fra.md): Alertes pour les IA : le flux, le résumé, le hook et le stream
- [`monitor/docs/AUDIT_PACKAGE_fra.md`](monitor/docs/AUDIT_PACKAGE_fra.md): Dossier pour l'auditeur
- [`monitor/docs/LARGE_ACCOUNTS_fra.md`](monitor/docs/LARGE_ACCOUNTS_fra.md): Grands comptes : des centaines de dépôts
- [`monitor/docs/ORGANIZATIONS_fra.md`](monitor/docs/ORGANIZATIONS_fra.md): Organisations et grands comptes
- [`monitor/docs/PRODUCTIVITY_fra.md`](monitor/docs/PRODUCTIVITY_fra.md): ce que le moniteur fait gagner : une estimation, ses hypothèses et comment la mesurer

## Contribuer

Lisez [CONTRIBUTING.md](CONTRIBUTING.md). Signalez bogues et idées avec les formulaires d'issues ; les problèmes de sécurité comme décrit dans [SECURITY.md](SECURITY.md).

## Auteur

Écrit par **JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## Licence

Le code est sous GPL-3.0-or-later ; la documentation sous CC BY-SA 4.0. Voir [LICENSE](LICENSE) et [NOTICE](NOTICE).
