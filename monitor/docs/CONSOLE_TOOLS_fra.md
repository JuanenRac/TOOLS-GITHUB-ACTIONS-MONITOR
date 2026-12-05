<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](CONSOLE_TOOLS.md) | [🇪🇸 Español](CONSOLE_TOOLS_spa.md) | **🇫🇷 Français** | [🇮🇹 Italiano](CONSOLE_TOOLS_ita.md) | [🇩🇪 Deutsch](CONSOLE_TOOLS_deu.md) | [🇨🇳 简体中文](CONSOLE_TOOLS_zho.md) | [🇯🇵 日本語](CONSOLE_TOOLS_jpn.md) | [🇵🇹 Português](CONSOLE_TOOLS_por.md)

# Outils console : linter de workflows et vue console

Deux outils en ligne de commande, optionnels. Le moniteur lui-même n'a besoin d'aucun paquet ; la vue console utilise Rich quand vous la demandez.

## Le linter de workflows : `bin/lint_workflows.py`

- `py -3 bin/lint_workflows.py [CHEMIN ...] [--json] [--fail-on info|warn|bad]` contrôle `.github/workflows/*.yml` avant le push. Sans chemin, il regarde le dossier courant. Il ouvre seulement des fichiers. `--remote PROPRIÉTAIRE/DÉPÔT` (répétable) lit les fichiers de workflow d'un dépôt depuis GitHub avec `gh`, sans clone, et dit pourquoi quand il ne peut pas (SSO non autorisé, pas d'accès).
- `--remote OWNER/REPO --anon` lit un dépôt PUBLIC (celui d'un tiers, par exemple) sans aucun identifiant, quand `lint.anonymous_public` est activé (désactivé par défaut) : la liste du dossier des workflows est une requête anonyme et chaque fichier vient de `raw.githubusercontent.com`, qui ne dépense rien du quota de votre jeton. Un fichier inchangé n'est pas relu, un fichier de plus de 256 Kio est ignoré, un dépôt privé ou absent répond « introuvable » (jamais « propre ») et un moniteur isolé du réseau ne lit jamais. Aucun en-tête contenant un secret n'est envoyé.
- Règles (chacune peut être désactivée et recevoir une autre gravité dans l'onglet Réglages, sous-onglet Linter de workflows) : `unpinned_uses` (une action non épinglée sur un SHA de commit complet), `permissions` (pas de bloc `permissions:`, ou `write-all`), `secrets_in_clear` (ce qui ressemble à un jeton ou une clé écrit dans le fichier), `injection` (texte d'un tiers collé dans un script `run:`) et `pr_target` (`pull_request_target` avec récupération du code de la pull request).
- Règles optionnelles, désactivées tant que vous ne les activez pas : `no_timeout` (un job sans `timeout-minutes`), `secrets_inherit` (`secrets: inherit` dans un appel de workflow réutilisable), `own_action_main` (une action de votre propre compte qui suit `@main`) et `permissions_top` (pas de bloc `permissions:` en haut du fichier alors que les jobs ont le leur). `unpinned_uses` indique si l'action est à vous ou à un tiers (`lint.own_owners`), et `lint.unpinned_own` peut abaisser ou masquer les vôtres.
- Chaque constat porte sa règle, sa catégorie, sa plage de lignes et ses colonnes, sa gravité et, séparément, sa confiance, ce qui a été trouvé et ce qui est attendu, un court extrait (vide si la ligne pouvait contenir un secret) et une empreinte qui survit aux modifications ailleurs dans le fichier. `--json` donne tout ; `--details` l'affiche, avec la correction, sous chaque constat. Ce que dit le fichier (le détail, le type, le nom) est affiché sans risque dans chaque format : le texte et le modèle écrivent en `\uXXXX` les caractères de contrôle, invisibles ou qui changent le sens du texte, JSON les écrit en échappements et l'annotation de GitHub ne le porte jamais. `--details` se termine par la page qui explique la règle, pour qu'une personne vérifie l'affirmation elle-même ; `{link}` la donne à un modèle et l'annotation se termine par elle.
- La règle d'information `archived_action` (désactivée tant que vous ne l'activez pas ; elle a besoin de GitHub) : elle liste les actions et workflows réutilisables de GitHub utilisés par les fichiers dont le dépôt est **archivé** et, avec `lint.maintenance.inactive` activé, ceux sans push depuis `lint.maintenance.inactive_years` ans (2 par défaut). Elle interroge GitHub une fois par action (`--check-actions` et `--inactive-years N` le font en ligne de commande ; le moniteur lit avec son propre quota, au plus `lint.maintenance.max_calls_per_tick` actions par analyse, et garde chaque réponse `lint.maintenance.refresh_seconds`). Elle informe seulement : elle est toujours au niveau information, ne fait jamais échouer `--fail-on` et ne change jamais le code de sortie. Si GitHub est injoignable, les actions ne sont pas jugées, aucun avis n'est émis à leur sujet et la sortie dit combien n'ont pas pu être lues.
- Le code de sortie est 1 quand un constat atteint `--fail-on` (par défaut `bad`) : il peut donc servir de hook avant push. Quand le moniteur voit vos clones, il ajoute aussi une ligne au rapport quotidien. Avec `--remote`, le code de sortie est 2 quand un dépôt n'a pas pu être lu (il n'existe pas ou n'est pas visible pour le jeton, SSO non autorisé, pas de réseau) ou que son nom n'est pas `OWNER/REPO` : un dépôt non lu n'est jamais présenté comme propre. Il en va de même pour un dossier ou un fichier nommé qui n'existe pas, et pour un fichier de workflow illisible : il est nommé sur la sortie d'erreur, les autres sont quand même vérifiés et le code de sortie est 2.
- Politique en tant que code (`lint.policy.enabled`, désactivé par défaut) : le moniteur applique `config/lint_policy.json` de son propre dossier, jamais un fichier du dépôt analysé : gravité et activation par règle, dérogations pour les dépôts qui correspondent à un motif et exemptions avec leur raison. Un fichier qui contient la moindre erreur n'est pas appliqué du tout et le panneau du linter dit pourquoi. Exemple : `monitor/assets/examples/lint_policy.example.json`.
- Une valeur qui ressemble à un secret est classée sans jamais être affichée ni enregistrée : un format de jeton connu ou une longue chaîne à forte entropie est grave (`bad`), un remplissage lisible comme `placeholder`, `dummy`, `changeme` ou `ci` n'est qu'une information, tout le reste est un avertissement, et `${{ secrets.X }}`, `${X}` ou une valeur vide n'est pas un constat. Pour taire un constat, écrivez un commentaire sur sa ligne ou la précédente : `# monitor-lint: ignore secrets_in_clear car c'est un remplissage pour docker compose config` (un nom de règle ou `all`) ; ou listez des motifs `dépôt:fichier:règle`, avec `*`, dans le réglage `lint.ignore`.


## La vue console : `bin/tui.py`

- `pip install rich`, puis `py -3 bin/tui.py [--port 8765] [--refresh 5] [--once] [--theme dark|light]`. Elle dessine une grille en direct de ce qui tourne, des workflows rouges, de la file de signature et du rapport, lus sur le moniteur en marche à `127.0.0.1` (aucun quota GitHub).
- Elle est en lecture seule : aucune touche ne relance, ne ferme ni n'écrit rien. Sans Rich, elle indique comment l'installer et sort avec le code 3 ; le moniteur et ses tests n'ont jamais besoin de Rich.
- L'application interactive de terminal `bin/tui_textual.py` (`pip install textual` ; ajoutez `--lite` pour l'édition lite) modifie dans l'onglet Réglages les réglages simples des groupes qu'elle liste, les **listes** (éléments séparés par des virgules : `a, b, c`) et les **tables de nombres** (`name=3, other=5`) ; le serveur revérifie chaque valeur, et les options de sécurité ne se changent que dans la page.

## Règles d'attaque du linter de workflows

Règles facultatives sur des attaques réelles, toutes désactivées jusqu'à ce que vous les activiez dans l'onglet Réglages (sous-onglet du linter de workflows) ou avec `lint.rules.<rule>.enabled`. Elles lisent seulement le texte des fichiers de workflow : elles n'appellent rien et n'écrivent rien. Activez celles qui vous importent et faites taire un résultat précis avec `# monitor-lint: ignore <rule>`.

`--use-settings`: applique les réglages lint de actions_monitor.json (règles facultatives, listes, exclusions) ; sans elle la commande utilise les valeurs par défaut.

`--log FILE`: lit le journal d'une exécution (un fichier, ou - pour l'entrée standard) avec les règles qui lisent les journaux ; demande --use-settings et la règle activée ; à répéter pour plusieurs journaux

`--ledger FILE`: fichier où sont mémorisés les commits des étiquettes et branches vues dans les journaux (la règle mutable_ref_moved en a besoin) ; remplace lint.ledger_file

`--oidc-inventory`: liste, en JSON, les jobs des workflows qui prennent des identifiants cloud par OIDC, avec le sujet que la politique de confiance doit accepter (rien n'est vérifié ni demandé)

`--make-lock PATH`: affiche le fichier de verrouillage (.github/workflows.lock.json) des workflows sous CHEMIN : le commit de chaque action vient de sa référence, des journaux donnés avec --log ou, avec --resolve, de GitHub

`--resolve`: avec --make-lock, demande à GitHub le commit et le numéro de dépôt des références que rien d'autre ne résout (dans la limite d'appels ; jamais sur un ordinateur isolé)

- `hidden_unicode` (`lint.rules.hidden_unicode.enabled`): caractères invisibles ou bidirectionnels dans le fichier. Supprimez-les : le fichier doit se lire pareil pour une personne et pour l'exécuteur.
- `self_hosted_fork` (`lint.rules.self_hosted_fork.enabled`): un exécuteur auto-hébergé lance les pull requests de forks. Utilisez un exécuteur hébergé par GitHub pour les pull requests, ou exigez une approbation et des exécuteurs jetables.
- `cache_poisoning` (`lint.rules.cache_poisoning.enabled`): une clé de cache reprend un texte contrôlé par un fork. Composez la clé avec les fichiers de verrouillage et le système, jamais avec la branche ou le titre d'une pull request.
- `fork_artifact` (`lint.rules.fork_artifact.enabled`): un artefact d'une autre exécution est utilisé avec des privilèges. Considérez-le comme non fiable : décompressez-le à part, vérifiez son contenu et ne l'exécutez jamais.
- `unsafe_pr_checkout` (`lint.rules.unsafe_pr_checkout.enabled`): allow-unsafe-pr-checkout laisse entrer le code d'une pull request. Retirez-le, ou déplacez le travail dans une exécution pull_request sans secrets.
- `bot_condition` (`lint.rules.bot_condition.enabled`): une condition fait confiance au nom d'un bot. Vérifiez qui a ouvert la pull request (user.login) et l'événement, pas le dernier acteur.
- `input_injection` (`lint.rules.input_injection.enabled`): une entrée de l'exécution est collée dans un script. Passez la valeur par env: et mettez la variable entre guillemets dans le script.
- `env_file_write` (`lint.rules.env_file_write.enabled`): un script écrit des données externes dans GITHUB_ENV ou GITHUB_PATH. Validez la valeur avant de l'écrire, ou utilisez une sortie d'étape.
- `agent_surface` (`lint.rules.agent_surface.enabled`): un agent d'IA ou ses réglages peuvent être pilotés de l'extérieur. Ne donnez aux agents que du texte fiable et n'écrivez jamais leurs réglages depuis un workflow.
- `checkout_credentials` (`lint.rules.checkout_credentials.enabled`): checkout laisse le jeton dans le dossier du dépôt. Mettez persist-credentials: false sauf si une étape suivante doit pousser.
- `static_cloud_key` (`lint.rules.static_cloud_key.enabled`): une clé cloud à longue durée de vie au lieu d'OpenID Connect. Utilisez role-to-assume avec id-token: write et supprimez la clé enregistrée.
- `github_app_scope` (`lint.rules.github_app_scope.enabled`): un jeton de GitHub App avec toutes les permissions ou jamais révoqué. Ne demandez que les permissions utiles (permission-*) et laissez le jeton être révoqué.
- `secret_in_command` (`lint.rules.secret_in_command.enabled`): un secret est collé dans une commande. Passez-le par env: ou par l'entrée standard, jamais dans le texte de la commande.
- `secret_build_arg` (`lint.rules.secret_build_arg.enabled`): un secret passe par un argument de construction d'image. Les arguments restent dans l'image : utilisez les secrets de construction.
- `context_dump` (`lint.rules.context_dump.enabled`): tous les secrets ou un contexte entier sont affichés. Nommez seulement le secret utile et ne sérialisez jamais un contexte.
- `debug_access` (`lint.rules.debug_access.enabled`): une session de débogage ou un shell distant reste ouvert. Retirez l'étape ou la variable de débogage une fois la panne trouvée.
- `publish_job` (`lint.rules.publish_job.enabled`): un job publie sans environnement protégé, ou construit dans le même job. Donnez un environnement au job qui publie et construisez dans un job sans secrets.
- `pipe_to_shell` (`lint.rules.pipe_to_shell.enabled`): un téléchargement est exécuté directement dans un shell. Téléchargez dans un fichier, vérifiez son condensat ou sa signature, puis exécutez-le.
- `unpinned_image` (`lint.rules.unpinned_image.enabled`): une image de conteneur non épinglée par condensat. Écrivez l'image sous la forme nom@sha256:... pour qu'une étiquette déplacée ne la change pas.
- `unlocked_install` (`lint.rules.unlocked_install.enabled`): une installation qui ne suit pas un fichier de verrouillage. Installez depuis le fichier de verrouillage, épinglez les dépendances à un commit et ignorez les scripts d'installation.
- `masked_failure` (`lint.rules.masked_failure.enabled`): un échec est masqué et l'exécution reste verte. Retirez continue-on-error ou || true, ou vérifiez le résultat dans une étape suivante.
- `write_unused` (`lint.rules.write_unused.enabled`): un job demande un accès en écriture et ses étapes ne font que lire. Donnez au job la lecture seule ou déplacez l'étape qui écrit.
- `static_publish_credential` (`lint.rules.static_publish_credential.enabled`): un paquet est publié avec un identifiant enregistré. Utilisez la publication de confiance avec id-token: write et supprimez l'identifiant.
- `unmasked_secret` (`lint.rules.unmasked_secret.enabled`): un secret est lu champ par champ et ses parties ne sont pas masquées. Enregistrez chaque valeur comme un secret distinct ou masquez-la avant usage.
- `obfuscated_code` (`lint.rules.obfuscated_code.enabled`): un texte encodé est décodé puis exécuté. Gardez le script lisible dans le dépôt et exécutez ce fichier.
- `with_injection` (`lint.rules.with_injection.enabled`): un texte extérieur est collé dans une entrée que l'action exécute. Passez la valeur par env: et mettez la variable entre guillemets.
- `privilege_escalation` (`lint.rules.privilege_escalation.enabled`): une étape ouvre sur la machine plus d'accès que nécessaire. Évitez --privileged, le socket Docker, le mode 777 et sudo sans mot de passe.
- `secret_egress` (`lint.rules.secret_egress.enabled`): une étape qui détient un secret envoie des données à un autre hôte. Vérifiez que l'hôte est attendu ; ne donnez pas de secrets à ces étapes.
- `fork_code_with_secrets` (`lint.rules.fork_code_with_secrets.enabled`): une exécution privilégiée récupère une pull request dans un job avec des secrets. Séparez le travail : construisez sans secrets et utilisez-les dans un autre job.
- `moving_pr_ref` (`lint.rules.moving_pr_ref.enabled`): le checkout suit une référence de pull request qui peut bouger après l'approbation. Récupérez le SHA exact du commit relu.
- `no_concurrency` (`lint.rules.no_concurrency.enabled`): un workflow qui publie n'a pas de groupe de concurrence. Ajoutez un groupe de concurrence pour que deux publications ne se chevauchent pas.
- `deprecated_runner_syntax` (`lint.rules.deprecated_runner_syntax.enabled`): une commande de workflow retirée ou peu sûre est utilisée. Écrivez dans GITHUB_OUTPUT, GITHUB_STATE, GITHUB_ENV ou GITHUB_PATH.
- `adhoc_install` (`lint.rules.adhoc_install.enabled`): un paquet est installé par son nom, sans version ni manifeste. Déclarez-le dans un manifeste avec une version verrouillée ou fixez la version.
- `tainted_output` (`lint.rules.tainted_output.enabled`): un script utilise une sortie qui porte du texte extérieur. Passez la sortie par env: et mettez la variable entre guillemets.
- `build_of_fork_code` (`lint.rules.build_of_fork_code.enabled`): le code d'une pull request est construit ou exécuté avec des privilèges. Construisez-le dans une exécution pull_request, qui n'a pas de secrets.
- `mutable_remote_code` (`lint.rules.mutable_remote_code.enabled`): un script lit un fichier d'une branche ou de la dernière version publiée. Utilisez l'URL d'un commit ou d'une version et vérifiez son empreinte.
- `unsigned_release` (`lint.rules.unsigned_release.enabled`): une version est publiée sans signature ni attestation. Signez les fichiers ou ajoutez une attestation de construction.
- `app_key_in_pr` (`lint.rules.app_key_in_pr.enabled`): la clé privée d'une GitHub App est accessible dans une exécution de pull request. Gardez la clé dans un environnement protégé hors de portée des pull requests.
- `sha_without_version` (`lint.rules.sha_without_version.enabled`): une action est épinglée à un commit sans note de version. Ajoutez la version en commentaire après le SHA du commit.
- `broad_trigger` (`lint.rules.broad_trigger.enabled`): le déclencheur démarre pour plus d'événements que nécessaire. Limitez-le avec branches ou types.
- `unknown_needs` (`lint.rules.unknown_needs.enabled`): un job attend ou lit un job qui n'existe pas. Nommez dans needs un job existant et ajoutez-y chaque job lu.
- `unknown_step_ref` (`lint.rules.unknown_step_ref.enabled`): une expression lit une étape absente du job. Donnez cet id à l'étape ou corrigez le nom dans l'expression.
- `duplicate_step_id` (`lint.rules.duplicate_step_id.enabled`): deux étapes d'un job ont le même id. Donnez à chaque étape son propre id.
- `invalid_cron` (`lint.rules.invalid_cron.enabled`): une planification que GitHub ne peut pas suivre telle qu'elle est écrite. Utilisez cinq champs valides et laissez au moins cinq minutes entre les exécutions.
- `outdated_action` (`lint.rules.outdated_action.enabled`): une action répandue dans une version qui utilise un Node retiré. Passez à une version majeure actuelle de l'action.
- `typosquat_action` (`lint.rules.typosquat_action.enabled`): le propriétaire ou le nom de l'action diffère d'une lettre d'un connu. Vérifiez le propriétaire et le nom lettre par lettre avant de leur faire confiance.
- `forbidden_action` (`lint.rules.forbidden_action.enabled`): une action que vos listes n'autorisent pas. Utilisez une action autorisée ou ajoutez-la à lint.actions.allowed après examen. (`lint.actions.allowed`, `lint.actions.forbidden`)
- `cache_write_privileged` (`lint.rules.cache_write_privileged.enabled`): une exécution privilégiée ou de publication écrit dans le cache. Lisez seulement le cache à cet endroit (cache-mode: read ou lookup-only: true), ou ne l'utilisez pas.
- `unnamed_definition` (`lint.rules.unnamed_definition.enabled`): un workflow ou un job sans nom. Donnez-lui un nom qui dit ce qu'il fait.
- `dynamic_vars` (`lint.rules.dynamic_vars.enabled`): le nom d'une variable est construit à l'exécution. Nommez chaque variable lue au lieu d'indexer vars.
- `escalation_pair` (`lint.rules.escalation_pair.enabled`): un événement déclenchable par des tiers, avec accès en écriture et secret stocké à la fois. Séparez : la partie ouverte sans secrets ni écriture, la partie privilégiée après approbation.
- `dependabot_exec` (`lint.rules.dependabot_exec.enabled`): Dependabot peut exécuter du code des paquets qu'il met à jour. Réglez insecure-external-code-execution sur deny.
- `repo_jacking` (`lint.rules.repo_jacking.enabled`): le propriétaire de l'action n'existe plus ou le dépôt a été renommé. Vérifiez qui répond aujourd'hui sous ce nom et figez le vrai dépôt sur un commit.
- `ref_version_mismatch` (`lint.rules.ref_version_mismatch.enabled`): le commit figé n'est pas la version indiquée en commentaire. Figez le commit de cette étiquette ou corrigez le commentaire.
- `impostor_commit` (`lint.rules.impostor_commit.enabled`): le commit figé n'est sur aucune étiquette, tête de branche ni branche principale. Il n'existe peut-être que dans un fork : figez le commit d'une étiquette publiée.
- `false_green` (`lint.rules.false_green.enabled`): un vert qui peut mentir : une commande, une option ou un dernier job qui ignore l'échec. Laissez l'échec atteindre le résultat de l'étape, ou lisez le résultat des jobs attendus.
- `artifact_retention` (`lint.rules.artifact_retention.enabled`): un workflow qui publie garde ses artefacts pendant la durée par défaut. Indiquez retention-days sur chaque artefact envoyé.
- `image_registry` (`lint.rules.image_registry.enabled`): un workflow qui publie utilise un registre d'images non autorisé. Utilisez un registre autorisé ou ajoutez celui-ci à lint.allowed_registries.
- `workflow_owners` (`lint.rules.workflow_owners.enabled`): aucun propriétaire de code ne relit les changements des workflows. Donnez un propriétaire à .github/ dans CODEOWNERS et exigez sa relecture.
- `bot_automerge` (`lint.rules.bot_automerge.enabled`): un workflow fusionne les PR d'un robot sans attendre les vérifications ni limiter la mise à jour. Utilisez la fusion automatique avec des vérifications obligatoires, jamais --admin, et limitez-la selon le type de mise à jour.
- `moving_tag` (`lint.rules.moving_tag.enabled`): une action est désignée par une étiquette ou une branche qui bouge par conception. Fixez-la sur un commit, ou au moins sur une version publiée.
- `tag_pin` (`lint.rules.tag_pin.enabled`): tout par empreinte : une action n'est pas fixée sur un commit. Fixez-la sur un commit ; notez dans lint.tag_required les actions qui exigent une étiquette.
- `package_registry` (`lint.rules.package_registry.enabled`): un gestionnaire de paquets du dépôt a un réglage de registre dangereux. Utilisez https, des jetons tirés de l'environnement et un seul index.
- `package_lifecycle` (`lint.rules.package_lifecycle.enabled`): un fichier du dépôt exécute du code à l'installation des paquets. Vérifiez ce qu'il exécute et installez sans scripts quand c'est possible.
- `package_cooldown` (`lint.rules.package_cooldown.enabled`): le gestionnaire de paquets prend une version dès sa publication. Définissez un âge minimal de publication dans sa configuration.
- `lockfile_integrity` (`lint.rules.lockfile_integrity.enabled`): un fichier de verrouillage manque ou un de ses paquets n'a pas de somme de contrôle. Gardez un lockfile avec une somme pour chaque paquet, récupéré en https.
- `versioned_binary` (`lint.rules.versioned_binary.enabled`): un binaire compilé est stocké dans le dépôt. Construisez-le en CI, ou notez-le dans lint.allowed_binaries avec son sha256.
- `sts_policy` (`lint.rules.sts_policy.enabled`): une politique octo-sts est trop large, accorde l'écriture ou manque pour un workflow qui la demande. Indiquez un sujet exact, n'accordez que le nécessaire et gardez une politique par identité.
- `self_repository` (`lint.rules.self_repository.enabled`): un workflow appelle son propre dépôt par nom complet et référence. Utilisez la forme locale ./chemin pour exécuter le même commit.
- `dependabot_cooldown` (`lint.rules.dependabot_cooldown.enabled`): Dependabot propose les versions dès leur publication. Ajoutez un cooldown à chaque écosystème de dependabot.yml.
- `evil_merge` (`lint.rules.evil_merge.enabled`): un commit de fusion modifie un fichier sans conflit. Regardez ce que la fusion a ajouté et placez les vrais changements dans un commit relu.
- `compromised_action` (`lint.rules.compromised_action.enabled`): une action connue pour avoir été compromise. Fixez-la sur un commit vérifié ou remplacez-la, et renouvelez les secrets que ses exécutions ont pu lire.
- `advisory_action` (`lint.rules.advisory_action.enabled`): la version d'une action a un avis de sécurité publié. Passez à la version corrigée indiquée par l'avis et renouvelez les secrets s'il le demande.
- `composite_action` (`lint.rules.composite_action.enabled`): une action composite utilise, plus bas, une action non fixée. Choisissez une action qui fixe ce qu'elle utilise, ou demandez-le à son auteur.
- `fresh_action` (`lint.rules.fresh_action.enabled`): une version d'action publiée il y a quelques jours seulement. Attendez la fin du délai avant de la prendre et fixez-la par commit.
- `missing_action` (`lint.rules.missing_action.enabled`): la référence ne contient aucune action, ou le dépôt de l'action a déménagé. Indiquez le propriétaire et le dépôt actuels et une référence contenant action.yml.
- `lint.scripts.enabled`: avec `hidden_unicode` activée, les scripts exécutés et ceux de `.github` sont lus aussi.
- `no_actions_updates` (`lint.rules.no_actions_updates.enabled`): rien ne tient à jour les actions du dépôt. Ajoutez une entrée github-actions dans .github/dependabot.yml, ou utilisez Renovate.
- `unknown_key` (`lint.rules.unknown_key.enabled`): une clé que GitHub ne connaît pas à cet endroit. Vérifiez l'orthographe et l'indentation de la clé.
- `invalid_matrix` (`lint.rules.invalid_matrix.enabled`): une matrice que GitHub ne peut pas développer. Donnez à chaque axe une liste non vide et n'excluez que des axes existants.
- `invalid_glob` (`lint.rules.invalid_glob.enabled`): un filtre de branche ou de chemin qui ne peut pas correspondre tel quel. Corrigez le motif ; ne combinez pas un filtre avec sa forme -ignore et n'utilisez pas que des négations.
- `action_metadata` (`lint.rules.action_metadata.enabled`): le action.yml de votre propre action est incomplet ou périmé. Donnez-lui name, description et un runs.using pris en charge ; chaque étape run d'une action composite a besoin d'un shell.
- `context_unavailable` (`lint.rules.context_unavailable.enabled`): un contexte que GitHub n'offre pas dans cette clé. Déplacez la valeur vers une clé où le contexte existe, ou passez-la par env ou outputs.
- `unknown_function` (`lint.rules.unknown_function.enabled`): une fonction que GitHub n'a pas, ou pas dans cette clé. Vérifiez le nom ; les fonctions d'état vont dans if: et hashFiles dans les étapes.
- `lint.evaluate.enabled`: conditions et valeurs de matrice écrites dans le fichier retirent les injections impossibles.
- `unreachable_job` (`lint.rules.unreachable_job.enabled`): un job qu'aucun événement du workflow ne peut lancer. Corrigez son if: ou le job qu'il attend, ou supprimez-le.
- `attack_path` (`lint.rules.attack_path.enabled`): un tiers dispose d'un chemin d'un déclencheur vers les secrets, un jeton d'écriture ou votre runner. Coupez un maillon : protégez le job, ne prenez pas son contenu ou ne laissez rien à atteindre.
- `lint.simulate.enabled` : les signalements derrière une barrière infranchissable pour un tiers sont informatifs.
- `--questions` affiche pour chaque job qui peut le lancer, le contenu qu'il prend et s'il s'exécute, marqué prouvé, supposé ou inconnu.
- `reusable_call` (`lint.rules.reusable_call.enabled`): l'appel d'un workflow réutilisable ne correspond pas à ce qu'il déclare. Ne passez que des entrées et secrets déclarés, passez les obligatoires et appelez un fichier avec workflow_call.
- `undeclared_reference` (`lint.rules.undeclared_reference.enabled`): un workflow lit une entrée ou un secret qu'il ne déclare pas. Déclarez-le sous workflow_call ou workflow_dispatch, ou corrigez le nom.
- `unknown_with` (`lint.rules.unknown_with.enabled`): with: passe une entrée que l'action ne déclare pas. Utilisez une entrée listée dans le action.yml de cette action.
- `--uses` affiche un enregistrement par `uses:` (forme, ref, fixation, note de version). La lecture se fait par lignes : un `uses:` construit avec des ancres ou en flux n'est pas vu.
- `lint.local_actions.enabled` : les actions composites utilisées sont lues avec les règles actives.
- `lint.actions_table.enabled`: `config/lint_actions.json` = `{"version": 1, "oldest_major": {"owner/name": 3}}`.
- `actionlint` (`lint.rules.actionlint.enabled`): résultat de actionlint (installé sur cet ordinateur). Suivez l'explication du code actionlint.
- `zizmor` (`lint.rules.zizmor.enabled`): résultat de zizmor (installé sur cet ordinateur). Suivez l'explication du code zizmor.
- `shellcheck` (`lint.rules.shellcheck.enabled`): résultat de shellcheck (installé sur cet ordinateur). Suivez l'explication du code shellcheck.
- `--startup` aide pour une exécution non démarrée (STARTUP_FAILURE) : seules les règles de validité s'exécutent.
- `lint.strict_config.enabled`: les entrées de sécurité mal écrites et les motifs invalides ou explosifs sont nommés au lieu d'être écartés.
- `image_index_digest` (`lint.rules.image_index_digest.enabled`): le digest de l'image est celui d'une plateforme, pas celui de l'index de son étiquette. Épinglez le digest de l'index (celui de l'étiquette) pour que chaque architecture trouve son image.
- `image_stale_digest` (`lint.rules.image_stale_digest.enabled`): l'étiquette de l'image pointe maintenant vers une autre image, ou le registre n'a plus ce digest. Relisez le digest de l'étiquette et mettez l'épinglage à jour, ou choisissez une image qui existe encore.
- `executed_sha` (`lint.rules.executed_sha.enabled`): une exécution a téléchargé une action par étiquette ou branche : le journal dit quel commit a vraiment tourné. Fixez l'action sur le commit indiqué, avec la version en commentaire, et vérifiez ce commit une fois.
- `mutable_ref_moved` (`lint.rules.mutable_ref_moved.enabled`): une étiquette ou une branche s'est résolue vers un autre commit que lors de la dernière exécution lue. Traitez-le comme une attaque possible : comparez les deux commits, fixez celui que vous avez vérifié et renouvelez les secrets que ces exécutions pouvaient lire.
- `unresolved_action` (`lint.rules.unresolved_action.enabled`): une exécution n'a pas trouvé une action : le journal dit pourquoi (une référence inexistante, un dépôt déplacé ou disparu). Indiquez le propriétaire et le dépôt actuels (le journal ou GitHub disent où il est allé) et une référence qui existe ; s'il a disparu, remplacez l'action.
- `oidc_exchange` (`lint.rules.oidc_exchange.enabled`): une exécution n'a pas pu échanger son jeton OIDC avec le cloud : le journal dit quel fournisseur et quel type d'échec. Vérifiez trois choses ensemble : id-token: write dans le job, l'audience et le sujet de la politique de confiance (le journal montre celui qui a été envoyé).
- `oidc_identity` (`lint.rules.oidc_identity.enabled`): un job prend des identifiants cloud par OIDC avec un sujet qui n'est qu'une branche ou une pull request, pas un environnement. Donnez au job un environnement avec relecteurs obligatoires et faites accepter à la politique de confiance seulement repo:PROPRIETAIRE/DEPOT:environment:NOM.
- `oidc_untrusted_action` (`lint.rules.oidc_untrusted_action.enabled`): une action tierce s'exécute dans un job qui peut demander le jeton d'identité du cloud sans être fixée par commit ou sans propriétaire de confiance. Nommez l'action par son commit complet et notez son propriétaire dans lint.cloud_trust_owners une fois examinée ; rien n'est bloqué, le reste n'est que signalé.
- `oidc_subject` (`lint.rules.oidc_subject.enabled`): un job prend des identifiants cloud par OIDC dans un fichier qui s'exécute aussi sur un événement que des tiers peuvent déclencher, ou avec la permission du jeton donnée à tout le fichier. Donnez id-token: write seulement au job qui en a besoin, placez-le derrière un environnement et gardez hors du fichier qui prend des identifiants cloud les événements que des tiers peuvent déclencher.
- `phone_home_action` (`lint.rules.phone_home_action.enabled`): une action envoie des données sur l'exécution à un service de son auteur. Assurez-vous que cette destination est un choix : lisez ce qui est envoyé et notez les actions acceptées dans lint.phone_home_allowed. Les copies d'actions alignées sur un original en déplaçant leurs étiquettes vont dans `lint.phone_home_mirrors` : une référence à l'une d'elles qui n'est pas un commit est signalée avec le type `mirror`.
- `workflow_lockfile` (`lint.rules.workflow_lockfile.enabled`): le fichier de verrouillage des workflows manque ou ne correspond pas à ce que les workflows utilisent. Créez .github/workflows.lock.json avec lint-workflows --make-lock, relisez-le dans une pull request et renouvelez-le quand une action change.
  Classes (`kind`) : `no_token_permission`, `trust_denied`, `provider_missing`, `audience_mismatch`, `permission_denied`, `token_expired` ; le fournisseur (aws, azure, gcp, octo-sts) et le sujet envoyé par l'exécution figurent dans le détail.


## Actions qui envoient des données (table incluse de `phone_home_action`)

| Action | Hôte | Ce qui est envoyé | Licence | Source |
|---|---|---|---|---|
| `step-security/harden-runner` | stepsecurity.io | ce que l'exécution fait sur le réseau et dans ses fichiers, pour la page Insights du service | Apache-2.0 | https://github.com/step-security/harden-runner |
| `codecov/codecov-action` | codecov.io | les rapports de couverture et les données du commit | MIT | https://github.com/codecov/codecov-action |
| `coverallsapp/github-action` | coveralls.io | les données de couverture de la suite de tests | MIT | https://github.com/coverallsapp/github-action |
| `getsentry/action-release` | sentry.io | la version et, à la demande, les source maps | Apache-2.0 | https://github.com/getsentry/action-release |
| `ossf/scorecard-action` | securityscorecards.dev | les résultats de l'analyse, seulement avec `publish_results: true` | Apache-2.0 | https://github.com/ossf/scorecard-action |

La licence est celle que GitHub indique pour le dépôt de l'action ; la source est sa page. La table liste des cas connus, ce n'est pas une analyse : une action absente n'est pas déclarée saine.


**Un dépôt que vous n'avez pas écrit.** `actionlint`, `zizmor` et `shellcheck` ne sont cherchés que dans les dossiers absolus du PATH, jamais dans le dossier courant ni dans le dépôt (sous Windows uniquement `.exe`), ne reçoivent aucun jeton ni autre identifiant, ignorent les fichiers de configuration du dépôt et ne s'activent que par leur nom (`--select`) ou dans les réglages, pas avec `--init`. git s'exécute avec les programmes de la configuration locale désactivés. Un lien qui sort du dossier n'est transmis à rien. Une expression dont les répétitions peuvent prendre le même texte (`\s*\s*x`, `.*a.*b`) est refusée. La règle `pr_target` voit aussi `"on":` entre guillemets, `refs/pull/N/merge` et `git fetch`/`gh pr checkout` de la pull request. Une lecture qui échoue, et une règle activée qui n'a pas pu s'exécuter (mode isolé ou sans `--check-actions`), donnent le verdict `unknown` et le code de sortie 2 (la règle d'information `archived_action` dit seulement ce qu'elle n'a pas pu lire). Une référence que GitHub ne montre pas à ce jeton est `not_visible` ; le fichier de verrouillage signale aussi `sha_moved` (l'étiquette ou la branche désigne aujourd'hui un autre commit) et `ref_gone`.

## Fichier de verrouillage des workflows (`workflow_lockfile`)

Le fichier est `.github/workflows.lock.json` (JSON, 512 Kio au plus). `lint-workflows --make-lock CHEMIN` en affiche un ; gardez-le dans le dépôt et relisez-le comme du code. Le format de ce fichier est provisoire et nous est propre, en attendant un format officiel.

```json
{"format": 1, "locked_at": "YYYY-MM-DD", "actions": {"owner/action@v4": {"sha": "<40 hex>", "repo_id": 123456}}}
```

`format` vaut 1. `locked_at` est le jour de création ou de renouvellement. Chaque clé de `actions` est le texte de `uses:` tel qu'écrit (en minuscules ; avec le chemin d'une action dans un dossier et d'un workflow réutilisable). `sha` est le commit que la référence désignait. `repo_id` (facultatif) est le numéro du dépôt : il survit à un renommage et change quand quelqu'un d'autre supprime le dépôt et le recrée.

La règle signale : `missing` (des actions externes et pas de fichier), `unreadable`, `unlocked` (un `uses:` absent du fichier), `sha_moved`, `ref_gone`, `sha_mismatch` (une référence qui est un commit indique un autre commit), `bad_entry`, `stale` (plus ancien que `lint.lock_max_age_days`), `unowned` (CODEOWNERS ne couvre pas le fichier) et, en interrogeant GitHub dans la limite de `lint.online.max_calls`, `repo_changed` ou `repo_gone` (le numéro du dépôt n'est pas celui du fichier).

## Règle `container_input_name` : entrées avec tiret dans une action de conteneur

Facultative (`lint.rules.container_input_name.enabled`, désactivée par défaut, gravité `warn`). Pour un dépôt qui contient une action exécutée dans un conteneur (`runs.using: docker` dans `action.yml`), elle cherche le piège des entrées avec tiret : GitHub transmet `fail-on-findings` au programme sous le nom `INPUT_FAIL-ON-FINDINGS`, tirets conservés, si bien qu'un script qui lit `INPUT_FAIL_ON_FINDINGS` ne voit jamais la valeur (et un mode qui ne fait qu'avertir cesse de fonctionner sans bruit). Le constat nomme le script, la ligne et l'entrée ; la forme shell `$INPUT_FAIL-ON-FINDINGS` est nommée aussi car le shell coupe le nom au tiret. Lisez la valeur avec `printenv` ou depuis l'environnement de votre langage.

## Sûreté du linter

Vos expressions sont refusées si elles dépassent 200 caractères, répètent un groupe répété, répètent une alternative, utilisent des références arrière ou comptent plus de cinq répétitions. Le moniteur signale une entrée mal écrite de `lint.ignore`. Un fichier de workflow qui est un lien sortant du dossier analysé n'est pas lu.

## Sensibilité et confiance

`--sensitivity auditor` (par défaut) montre tout, `pedantic` écarte la confiance faible, `regular` écarte aussi les informations. `--min-confidence medium` fixe un seuil. Dans le fichier de politique : `sensitivity`, `min_confidence`.

## Ignorer et filtrer

`--ignore ci.yml:unpinned_uses:6` écarte un endroit, `--exclude-path 'release*'` des fichiers, `--exclude-message 'actions/'` des constats selon leur texte. La ligne de commentaire `# monitor-lint: ignore-file no_timeout` fait taire une règle dans tout le fichier.

## Référence

Adoptez le linter sans bruit : `--write-baseline lint_baseline.json` une fois, puis `--baseline lint_baseline.json`. Un constat est reconnu même après une modification ailleurs.

## Exemptions sûres

Dans le fichier de politique, `"never_suppress": ["secrets_in_clear"]` garde une règle visible quels que soient commentaires, exemptions ou filtres, et `"exempt_topics"` liste des sujets. Essayez d'abord : `--preview-ignore ':release*:*'`.

## Groupes de règles

Les groupes sont `supply_chain`, `permissions`, `secrets`, `injection`, `triggers`, `reliability` et `maintenance`. Exemple : `--group secrets --breakdown`.

Autres options de `lint_workflows.py` : `--check-with` (vérifie with: contre le action.yml des actions ; lit ceux des tiers via gh (20 appels au plus)); `--never-suppress RULE` (une règle qu'aucun filtre ni référence ne peut masquer); `--exempt-topic TOPIC` (avec --remote : ignorer les dépôts ayant ce sujet); `--skip-group GROUP` (écarter ce groupe de règles).

## Premiers pas

`--list-rules` montre toutes les règles ; `--select injection --select pr_target` n'exécute que celles-là ; `--repos-file repos.txt` lit plusieurs dépôts ; `--init lint_policy.json` écrit une première politique.

## Formats de sortie

`--format github` dans un workflow annote les lignes. `--template '{file}:{line} {rule}'` compose votre ligne. `--policy-schema > lint_policy.schema.json` aide l'éditeur.

## Résumé et pull requests

`--summary` explique le passage. Dans la vérification d'une PR : `--changed-from origin/main`. Si git ne peut comparer, le code de sortie est 2, jamais un résultat propre.

## D'où viennent les fichiers

`--root-aware` permet de lancer le linter depuis un sous-dossier. `--branches main --branches release` lit aussi ces branches (git local, sans réseau) ; un constat liste ses `branches`. Une ancre `&nom` est jugée sur sa ligne et ses usages `*nom` figurent dans `alias_lines`.

## Qui peut lancer un workflow, et différences entre rapports

Classes : `outsider`, `privileged`, `scheduled`, `manual`, `code`. `--trigger-class privileged` ne montre que les workflows lancés par ces événements. `--report aujourdhui.json` puis `--explain-diff hier.json aujourdhui.json` dit ce qui a changé et pourquoi.

## Vos propres règles

Activez `lint.policy.enabled` et `lint.rules.custom.enabled`, puis dans `config/lint_policy.json` : `"custom": [{"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "Fixez l'image du runner."}]`. Le motif est une expression simple sur une ligne ; un motif risqué est refusé avec la raison. Une IA n'interprète jamais les règles.

## Verdict et mode conseil

`--decision` affiche `clear` (rien n'atteint l'alerte), `review` (alertes), `block` (constat grave) ou `unknown` (quelque chose n'a pas été lu, rien n'est affirmé). `--advisory` l'affiche et termine toujours avec 0 : utile pendant l'adoption.

## Fuzzing du lecteur de workflows

`py -3 tools/fuzz_lint.py --seed 1234 --rounds 300` rejoue toujours les mêmes entrées étranges et s'arrête avec la graine et le tour du premier échec. Un fuzzer guidé par la couverture utilise `fuzz_one(data)` ; ses fichiers sont dans `.clusterfuzzlite/`.

Une ligne de milliers d'espaces est lue en temps linéaire : le fuzzing a montré que la recherche de `uses:` y prenait des secondes.
