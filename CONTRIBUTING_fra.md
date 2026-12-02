# Contribuer à GitHub Actions Monitor

## Pile technique
- **Langage** : Python 3.11 ou plus récent ; le cœur n'a besoin d'aucun paquet (la vue terminal, `bin/tui.py`, utilise Rich, optionnel ; les tests ignorent ce qui en dépend s'il manque).
- **Interface** : une page web locale (`monitor/assets/static/actions_monitor.html`) servie sur `127.0.0.1`, plus des outils en ligne de commande.
- **Source de données** : le client officiel en ligne de commande de GitHub, `gh` (appels en lecture seule par défaut).

## Consignes
1. **Les tests d'abord** : `python -m unittest discover -s monitor/tests` doit passer avant une pull request. Hors ligne : les tests n'appellent jamais GitHub. Pour essayer les services réels à la main, utilisez `python tools/manual_check_live.py`.
2. **Huit langues** : tout texte lisible par un utilisateur vit dans `monitor/assets/locales/<lang>.json` pour en, es, de, fr, it, ja, zh et pt (portugais européen). Une nouvelle clé va dans les huit fichiers ; les tests vérifient qu'ils ont les mêmes clés.
3. **Pas de secrets** : par défaut le moniteur ne stocke aucun jeton (il le demande à `gh`) ; l'unique jeton optionnel vit seulement dans le coffre sécurisé du système (`secretstore.py`). N'ajoutez pas de code qui lit, affiche, journalise ou écrit des identifiants ailleurs, et ne commitez jamais un vrai `actions_monitor.json`.
4. **Sûr par défaut** : tout ce qui écrit sur GitHub, lance un programme, ouvre un port réseau ou envoie des données à l'extérieur est désactivé par défaut, a son propre interrupteur dans Réglages > Avancé, demande une confirmation propre et écoute sur `127.0.0.1` sauf si le mode réseau est activé. Une telle fonction vient avec des tests qui prouvent qu'elle refuse sans l'interrupteur, sans la confirmation et sans le jeton, et que rien ne fuit dans un journal.
5. **Petits pas** : une modification par pull request, avec la ligne correspondante dans `CHANGELOG.md`.
6. **Images** : modifiez `docs/architecture.json` ou `docs/structure.json` et lancez `python tools/make_architecture.py` / `python tools/make_structure.py` ; ne modifiez jamais le SVG à la main.
7. **Journal des modifications en huit langues** : chaque nouvelle entrée de `monitor/CHANGELOG.md` reçoit sa traduction dans `monitor/docs/CHANGELOG_<spa|deu|fra|ita|jpn|zho|por>.md` (mêmes versions et sections ; une entrée pas encore traduite garde le texte anglais sous un avis traduit). `python tools/make_help_index.py --check` et la porte de version échouent si une version manque dans une traduction.
8. **Chaque version relit toute l'aide** : avant une publication (dans sa pull request de version), lisez TOUS les sujets de l'aide - le README du dépôt et ses traductions (En un coup d'œil, Ce qu'il fait, État du projet, Tests, Structure du dépôt, Documentation, Sécurité), chaque guide de `monitor/docs/`, les démarrages rapides et les README du paquet - et corrigez tout chiffre, version, commande, chemin, image ou liste de fonctions devenu périmé, dans les huit langues. Les générateurs et les tests de l'aide (`tools/make_glance.py`, `tools/make_help_index.py`, `tools/make_screenshots.py`, `monitor/tests/test_190_help_current.py`) n'en attrapent qu'une partie.
9. **Le nombre de tests est celui de l'exécuteur** : le badge et la ligne Tests des huit README donnent le nombre que collecte `pytest --collect-only` (avec l'étiquette exact ; le décompte du code source n'est que le secours et dit approximatif). Après avoir ajouté ou retiré des tests, lancez `python tools/count_tests.py record` puis `python tools/make_glance.py` ; le workflow `count-tests.yml` de la CI mesure la même chose sur GitHub et échoue quand un document ou `docs/test_counts.json` donne un autre nombre.

## Rafraîchir un tableau d'état après chaque version

`.github/workflows/dashboard-dispatch.yml` s'exécute quand le workflow `CI` se termine au vert sur `main` (événements push seulement). Si le mainteneur définit le secret optionnel du dépôt `ECOSYSTEM_DASHBOARD_DISPATCH_TOKEN`, il demande à un dépôt de tableau de bord de rafraîchir sa table de versions ; sans le secret il se termine en silence, n'a aucune permission et ne modifie ni ne retarde jamais la CI. La version de `electro-hobby-3d.project.json` doit être égale à `tool_version.py` à chaque version ; un test le vérifie.

- Liste de contrôle de l'aide : l'aide des Réglages (`cfg.h.<clé>`) de chaque nouveau réglage, l'aide de l'onglet modifié, les guides de `monitor/docs/`, les huit langues, l'index d'aide (`python tools/make_help_index.py`) et le journal des modifications.

## Contrôles de la CI qui protègent le processus

- **Tests sans réseau** : `sh tools/run_offline_tests.sh discover -s monitor/tests` exécute toute la suite dans un espace de noms réseau qui n'a que la boucle locale. Un test qui a besoin d'internet y échoue.
- **Audit des dépendances** : `python tools/audit_dependencies.py` lance `pip-audit` sur les paquets que la CI installe. Une suppression de `.github/audit-suppressions.json` demande `id`, `reason` et `expires` (180 jours au plus) ; une suppression expirée échoue, et une morte aussi (la vulnérabilité n'est plus trouvée).
- **Test de fumée des sources externes** : le workflow `sources-smoke.yml` (hebdomadaire) lance `tools/smoke_sources.py` contre la vraie page d'état, les avis de sécurité, la description de l'API REST et la dernière release, et échoue quand l'une a changé de format.
- **Limites** : `tools/limits_check.py` fait tourner le moniteur avec un compte de 120 workflows dans un conteneur d'un processeur et 512 Mo.
- **Ordre de la release** : créez la release GitHub en BROUILLON et poussez l'étiquette `vX.Y.Z` ; `release-image.yml` construit et publie l'image et ne publie le brouillon que lorsqu'elle répond sous son étiquette pour les deux plateformes. L'outil qui la publie crée la release en BROUILLON, téléverse `github_actions_monitor.zip`, `SHA256SUMS` et `monitor_updater.py`, vérifie que tout y est et seulement alors publie (les releases immuables n'acceptent plus de fichier ensuite) ; avec l'image d'abord, il pousse l'étiquette et `release-image.yml` publie le brouillon.

## Travailler avec un assistant IA

Un changement écrit avec un assistant IA suit les mêmes règles, et la personne qui l'envoie en répond : lisez chaque ligne, lancez les tests et ne collez jamais dans l'assistant un jeton, un journal avec des noms privés ou le contenu de `actions_monitor.json`. Les deux skills livrées avec le moniteur (`monitor/skills/external/SKILL.md` pour un outil qui parle à un moniteur en marche, `monitor/skills/internal/SKILL.md` pour l'IA intégrée) font partie du produit : un nouveau réglage, une nouvelle route ou commande les met à jour (`python tools/make_skill_refs.py`). À quoi sert le produit et ce qu'il ne doit jamais faire figure dans `PRODUCT_fra.md`.

## macOS : la marque de quarantaine

Les fichiers ne sont pas signés avec un certificat Apple. Un zip téléchargé avec un navigateur porte la marque de quarantaine et macOS peut refuser d'ouvrir les lanceurs `.command`. Vérifiez d'abord la version (voir `monitor/docs/UPDATE_fra.md`), puis retirez la marque du dossier décompressé. macOS n'est pas testé pour le moment.

```sh
xattr -dr com.apple.quarantine /path/to/github_actions_monitor
```
