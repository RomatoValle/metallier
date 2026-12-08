# Appli Métallier : Entraxes, Escaliers & Perçages

Petite application de bureau en français, 3 onglets. Les calculs se mettent à jour pendant la saisie. Toutes les cotes sont en mm (virgule ou point acceptés).

## Obtenir l'exécutable Windows (une seule fois)

1. Installer Python 3.12 ou plus récent depuis https://www.python.org/downloads/ en cochant **« Add python.exe to PATH »**.
2. Dézipper le dossier, puis double-cliquer sur **`build_exe.bat`**.
3. Au bout d'une minute environ, **`Metallier.exe`** apparaît dans le dossier. Ce fichier unique fonctionne seul : on peut le copier sur n'importe quel PC Windows, sans Python.

Pour tester sans construire l'exe : double-cliquer sur `lancer_sans_exe.bat`.

## Onglet Entraxes

- Saisir la longueur libre entre montants, la largeur du barreau et le vide maxi (110 mm par défaut, garde-corps NF P01-012).
- Les vides sont tous égaux, extrémités comprises.
- **Calcul automatique** : nombre de barreaux mini pour respecter le vide maxi.
- **Nombre imposé** : on choisit le nombre de barreaux ; le calcul se fait même si le vide dépasse le maxi, avec un avertissement en rouge.
- Résultat : nombre de barreaux, entraxe, vide et schéma.

## Onglet Escaliers

- Saisir la hauteur à monter (sol fini à sol fini).
- Sans reculement : pour chaque nombre de marches possible, le giron est calculé pour viser Blondel = 630 mm (2h + g).
- Avec **reculement imposé** : le giron = reculement / nombre de marches, et seules les solutions qui respectent Blondel sont gardées.
- Réglages par défaut : hauteur de marche 160 à 200, giron 210 à 320, Blondel 600 à 640. Tout est modifiable.
- La ligne ★ est la solution recommandée (Blondel le plus proche de la cible, hauteur proche de 175 mm). Cliquer une ligne pour voir son profil.
- Nombre de marches (girons) = nombre de hauteurs − 1 : la dernière hauteur arrive sur le plancher.

## Onglet Perçages

- Saisir la longueur (X) et la largeur (Y) de la tôle, et le diamètre des trous.
- Pour chaque direction : distance du bord à l'axe du 1er trou (la même des deux côtés), puis soit un **entraxe approximatif** (le nombre de trous est arrondi au plus proche et l'entraxe réel est ajusté pour tomber juste), soit un **nombre de trous** imposé.
- Seuls les trous du tour de la tôle sont percés (pas de trous au milieu).
- Résultat : nombre de trous, entraxes réels, et schéma coté (distance au bord, nombre × entraxe, cote totale). Une alerte apparaît si un trou est trop près du bord ou si les trous se touchent.

## Fichiers

- `app.py` : interface (Tkinter, inclus dans Python).
- `calculs.py` : formules, faciles à relire et ajuster.
- `test_calculs.py` : vérifications (`python test_calculs.py`).
