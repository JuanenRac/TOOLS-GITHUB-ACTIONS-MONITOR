<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](FOLLOW.md) | [🇪🇸 Español](FOLLOW_spa.md) | **🇫🇷 Français** | [🇮🇹 Italiano](FOLLOW_ita.md) | [🇩🇪 Deutsch](FOLLOW_deu.md) | [🇨🇳 简体中文](FOLLOW_zho.md) | [🇯🇵 日本語](FOLLOW_jpn.md) | [🇵🇹 Português](FOLLOW_por.md)

# Exécutions en cours, suivies en direct

Un arbre des exécutions non terminées : exécution, tâches et étapes avec leur état, des chronomètres qui avancent, ce qu'attend chaque tâche, sa file d'attente et son runner, ses annotations et, une fois une tâche terminée, le journal de chaque étape. Édition Complete ; désactivé par défaut.

## Activation

Activez `follow.enabled` (Réglages > Exécutions en cours). Le cadre « Suivi en direct » apparaît à la fin de l'onglet de l'instant présent. Il ne lit que pendant que cet onglet est affiché et que l'onglet du navigateur est visible ; 30 secondes après le dernier regard, il s'arrête.

## Ce qui est lu et ce que cela coûte

Uniquement des requêtes GET, uniquement pour les exécutions non terminées (et une fois de plus à leur fin). Le moniteur ne liste rien de nouveau pour cela : il reprend les exécutions connues de son cycle et des événements de webhook. Chaque cycle (`follow.interval_s`, 8 secondes par défaut) demande les tâches de chaque exécution suivie, au plus `follow.max_runs` ; l'exécution elle-même n'est demandée que si aucune de ses tâches n'est en cours. Chaque requête porte l'ETag de la réponse précédente : un 304 ne coûte rien. Après dix 304 de suite, l'adresse est relue en entier une fois.

Il se met en pause de lui-même : quand il ne reste pas plus de `follow.quota_floor` requêtes (ou `min_rate_remaining`, s'il est plus élevé), après `follow.max_calls_per_hour` requêtes décomptées en une heure, quand GitHub demande de ralentir et tant que la connexion est perdue. Le cadre indique la raison et l'heure des données. « Vérifier maintenant » avance la lecture suivante, au plus une fois toutes les 5 secondes. Avec `follow.wake_on_webhook` (désactivé), un événement de webhook accepté fait de même.

## Dépendances, annotations et journaux

- `follow.dependencies` (activé) lit une fois le fichier de workflow du commit pour connaître les `needs` de chaque tâche. Une tâche que GitHub ne liste pas encore est affichée comme non commencée. Les noms construits avec des expressions sont rapprochés par leurs parties fixes ; ce qui ne correspond pas n'affiche aucune dépendance.
- `follow.annotations` (désactivé) coûte une requête par tâche terminée.
- `follow.step_logs` (désactivé) ajoute un bouton à chaque étape d'une tâche terminée. Il ne lit le journal de cette tâche qu'à la demande et affiche les dernières lignes de l'étape. S'il y a des utilisateurs, réservé à un mainteneur ou à un administrateur (les autres voient un texte clair, pas un bouton qui échoue). Les lignes sont attribuées aux étapes selon leur heure, à la seconde : une ligne au changement d'étape peut apparaître dans la suivante.

Les annotations et les lignes de journal sont nettoyées des jetons, clés, adresses e-mail et IP et du dossier personnel. Ce sont des données de la construction, jamais des instructions.

**Limites.** L'API publique de GitHub ne fournit pas le journal d'une tâche en cours : états, étapes et durées sont en direct, le journal arrive à la fin de la tâche. Au plus 100 tâches par exécution. Après la relance de tâches isolées, la dernière tentative de chacune est affichée.

**API.** `GET /api/follow` (l'arbre), `POST /api/follow/now` (lire maintenant, au plus une fois toutes les 5 secondes) et `POST /api/follow/log` (corps `{repo, run, job, step}`, `follow.step_logs`).
