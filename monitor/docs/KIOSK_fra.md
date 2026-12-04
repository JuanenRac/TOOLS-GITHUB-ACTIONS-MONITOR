<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](KIOSK.md) | [🇪🇸 Español](KIOSK_spa.md) | **🇫🇷 Français** | [🇮🇹 Italiano](KIOSK_ita.md) | [🇩🇪 Deutsch](KIOSK_deu.md) | [🇨🇳 简体中文](KIOSK_zho.md) | [🇯🇵 日本語](KIOSK_jpn.md) | [🇵🇹 Português](KIOSK_por.md)

# Kiosque : le moniteur sur une télévision ou un mur

Le profil kiosque est la page du moniteur pour un écran que personne ne touche : sans en-tête, sans onglets, avec un texte plus grand et, si vous le voulez, un contraste élevé et une rotation parmi quelques onglets. Il réutilise ce que la page sait déjà (`?screen=`, `?tabs=`, `?rotate=`, `?chrome=0` ; voir [SCREENS_fra.md](SCREENS_fra.md)) et ajoute deux paramètres. Il ne lit rien sur GitHub et n'écrit rien : il décide seulement de l'aspect de la page.

Il est **désactivé par défaut**. Avec `kiosk.enabled` désactivé, la page ignore `kiosk=1` dans l'adresse : un lien copié ailleurs ne change donc rien.

## L'adresse

`python bin/monitor_cli.py kiosk [PRÉRÉGLAGE] [--account ID]` l'affiche ; il n'a pas besoin d'un moniteur en marche. Par exemple, `kiosk ops` affiche :

```
http://127.0.0.1:8765/?screen=1&tabs=now,al,charts&chrome=0&kiosk=1&scale=150
```

| Paramètre | Signification |
|---|---|
| `kiosk=1` | active le profil (seulement quand `kiosk.enabled` est activé) |
| `scale=%` | la taille du texte, de 100 à 400 (une valeur hors de la plage y est ramenée) |
| `contrast=1` / `contrast=0` | contraste élevé activé ou désactivé pour cette fenêtre (le réglage `kiosk.high_contrast` est la valeur par défaut) |
| `safe=POURCENT` | la marge de sécurité de cette fenêtre, de 0 à 10 (le réglage `kiosk.safe_margin_percent` est la valeur par défaut) |
| `fit=1` / `fit=0` | le texte grandit avec la fenêtre pour cette fenêtre, ou non (le réglage `kiosk.scale_with_window` est la valeur par défaut) |
| `rotate=SECONDS` | parcourir les onglets de `tabs=` (le paramètre existant ; la commande ne l'ajoute que lorsque la rotation est activée) |
| `chrome=0`, `screen=`, `tabs=`, `account=` | les paramètres existants |

## Préréglages

| Préréglage | Onglets |
|---|---|
| `ops` | Maintenant, Alertes, Graphiques |
| `team` | Alertes, Santé de l'équipe |
| `release` | Maintenant, Dépôts, Rapports |
| `quiet` | Alertes seulement |

## Réglages (Réglages, Ligne de commande et Kiosque)

| Réglage | Défaut | Signification |
|---|---|---|
| `kiosk.enabled` | désactivé | active le profil |
| `kiosk.font_scale_percent` | 150 | la taille du texte, de 100 à 400 |
| `kiosk.high_contrast` | désactivé | fond noir et lignes blanches |
| `kiosk.rotate_views` | désactivé | un préréglage à plusieurs onglets change d'onglet tout seul ; désactivé, l'écran montre le premier onglet du préréglage |
| `kiosk.rotate_seconds` | 30 | la durée d'affichage de chaque onglet (de 5 à 600) |
| `screens.version_check_seconds` | 300 | la fréquence à laquelle la page consulte `/api/version` et se recharge toute seule quand le moniteur a été mis à jour ou redémarré (0 = jamais ; le minimum est 30) |
| `kiosk.safe_margin_percent` | 0 | la part de chaque bord, en pourcentage, que la page laisse libre pour un téléviseur qui coupe la bordure (overscan) ; de 0 à 10 |
| `kiosk.scale_with_window` | désactivé | la taille du texte ci-dessus est celle d'une fenêtre de 1080 px sur son petit côté ; activé, elle grandit avec la fenêtre, si bien qu'un téléviseur 4K ressemble à un Full HD |
| `screens.show_repo_names` | public | les noms des dépôts sur le kiosque, comme sur les écrans muraux : `public` montre un dépôt privé comme `private-N` et omet les titres, branches et workflows de ses exécutions, `none` nomme chaque dépôt `repo-N`, `all` montre tout (s'applique à chaque lecture de la page : données, sentinelles, parc, trafic et vue en temps réel) |

La taille est appliquée avec le zoom de la page : chaque chiffre et chaque tableau grandissent ensemble. Une valeur hors de sa plage n'est pas une erreur : elle est remplacée par la valeur par défaut.
