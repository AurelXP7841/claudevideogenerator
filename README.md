# Studio Vidéo

Vidéos MP4 avec paysages 3D (Blender), voix neuronales, ambiances sonores et sous-titres animés, compilées par GitHub Actions.

## Obtenir une vidéo
1. Ajouter un fichier dans `scenarios/` (bouton **Add file**) : la compilation démarre seule.
   On peut aussi la lancer dans **Actions → Video → Run workflow**.
2. À la fin, télécharger l'artefact **video**.

## Instructions pour une IA
Si l'on te donne ce dépôt et un sujet de vidéo :
- Écris `scenarios/<nom>.json` sur le modèle de `scenarios/demo.json` et pousse-le.
  Sans accès en écriture, donne le JSON complet à l'utilisateur pour qu'il l'ajoute.
- Scènes courtes (3 à 8 s), une ou deux phrases de voix off chacune.
- Ne modifie qu'un scénario par commit.

| Champ | Valeurs |
|---|---|
| `format` | `short` (vertical) ou `paysage` |
| `voix` | `fr-FR-VivienneMultilingualNeural`, `fr-FR-RemyMultilingualNeural`, `fr-FR-DeniseNeural`, `fr-FR-HenriNeural` |
| `type` | `ocean`, `montagne`, `image`, `blender` |
| `texte` | voix off et sous-titres |
| `ambiance` | `vagues`, `vent`, `pluie` ou absent |
| `soleil`, `azimut` | position du soleil en degrés |
| `image` | chemin dans `assets/` (type `image`, zoom cinématique) |
| `script` | script Blender dans `scripts_3d/` (type `blender`) |
| `samples` | qualité 3D (24 par défaut, plus = plus lent) |

Un script Blender personnalisé reçoit en dernier argument un JSON (`W`, `H`, `frames`, `samples`, `out`)
et doit écrire `out/0000.png`, `0001.png`, etc. S'inspirer de `scripts_3d/paysage.py`.

## Décor de montagne
Champs facultatifs : `neige` (altitude, 24), `sapins` (1400), `rochers` (160), `chalets` (1), `lac` (true), `graine`,
`modeles` (liste de `{"fichier": "assets/x.glb", "x": 0, "y": 20, "taille": 1}`).
Textures : `scripts_3d/textures.py`. Objets : `scripts_3d/objets.py`, à compléter au besoin.

## Limites
Pas de GPU sur GitHub : une scène 3D peut prendre plus d'une heure. Les scènes sont calculées en parallèle.
La 3D est calculée en demi-résolution puis agrandie. La voix utilise edge-tts, un accès non officiel aux voix Microsoft.

## Textures, modèles et objets (scènes `montagne`)
**Texture** : une ligne dans `textures/bibliotheque.json` (2 couleurs, `echelle` du grain, `rugosite`,
`relief`, `etirement` et `emission` facultatifs).

**Modèle simple** : `modeles/<nom>.json`, liste de pièces `{"forme", "pos", "taille", "rot", "texture"}`.
Formes : `cube`, `cylindre`, `cone` (avec `cotes`), `sphere`, `rocher`. Unités en mètres, Z vers le haut.

**Modèle STL** : une IA peut écrire un STL ASCII dans `assets/stl/`, base posée à z = 0.
Un STL n'a qu'une texture : utiliser un fichier par matière.

**Placement** : champ `objets` de la scène. Il remplace le décor par défaut, donc lister tout ce qu'on veut voir.
```json
"objets": [
  {"modele": "sapin", "nombre": 500, "zone": [-90, 90, 30, 120]},
  {"modele": "chalet", "position": [8, 62], "rotation": -20},
  {"stl": "assets/stl/tente.stl", "texture": "toile", "position": [-3, 60], "echelle": 1}
]
```
`zone` = [x_min, x_max, y_min, y_max]. La caméra regarde vers +y depuis y = 0. Le lac est autour de (4, 40).
`neige` (défaut 22) règle l'altitude de la neige.
