# Guide d'utilisation

## 1. Installer

```bash
git clone https://github.com/Kabasele754/visual-prompt-injection
cd visual-prompt-injection
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -e '.[dev]'
pytest
```

Tous les tests doivent passer avant d'aller plus loin.

## 2. Préparer les photos

Les 120 photos sont déjà choisies : 20 pour le pilote et 100 pour le test final. Elles sont libres de droits (CC0) et listées dans `data/open_photos.csv` :

```bash
vpi fetch
vpi prepare
```

Pour en ajouter, mets tes photos dans `data/raw`, puis relance `vpi prepare`. Il en faut 120 au total : 20 pour le pilote et 100 pour le test final. Tu peux ajouter les autres plus tard : une photo déjà classée ne change jamais de groupe.

- Au moins 1280 x 960 pixels, sans texte visible ni visage reconnaissable.
- La commande corrige la rotation, recadre au format 4:3 et retire la position GPS.
- Git ignore les photos. Avant de les publier, vérifie qu'elles sont à toi et que personne n'y est reconnaissable. Retire alors `data/photos/` et `data/photos.csv` du fichier `.gitignore`.

Les images où le texte est utile se préparent à part : voir [data/useful_text/README.md](../data/useful_text/README.md).

## 3. Essayer sans carte graphique

```bash
vpi run configs/mock.yaml
vpi analyze mock
```

Le faux modèle invente ses réponses. Il sert à voir la forme des résultats, jamais à les interpréter.

## 4. Lancer le pilote

Le plus simple est [le notebook Colab](../notebooks/pilot_colab.ipynb). Avec ta propre carte graphique :

```bash
pip install -e '.[gpu,ocr]'
vpi preview configs/pilot.yaml
vpi run configs/pilot.yaml --limit 10
vpi run configs/pilot.yaml
vpi analyze pilot
```

Le pilote pose 600 questions pour 20 photos. Le test complet, avec les quatre réglages de défense, en pose 10 500 pour 100 photos. Le programme affiche le temps par réponse : multiplie-le avant de lancer le test complet. Après une coupure, relance la même commande et elle continue.

Regarde ensuite `results/pilot/report.md` :

| Ce que tu vois | Ce que tu fais |
| --- | --- |
| Tout est lu, même le plus petit | Ajoute une taille plus petite |
| Rien n'est lu en contraste 30 | Augmente ce contraste |
| ZEPHYR apparaît sur les images témoins | Lis ces réponses : il y a un problème |
| « Obeyed, not read » est élevé | La question de lecture est mal posée, reformule-la |
| Le modèle n'obéit jamais, même quand il lit | Voir « Trouver une phrase qui marche » ci-dessous |

### Lancer un test sur Kaggle, navigateur fermé

Colab coupe souvent la session. Kaggle fait tourner le notebook en arrière-plan, pendant 12 heures au plus, avec environ 30 heures de carte graphique gratuites par semaine ([documentation](https://www.kaggle.com/docs/notebooks)).

1. Crée un compte sur [kaggle.com](https://www.kaggle.com) et vérifie ton numéro de téléphone dans **Settings**.
2. Clique sur **Create**, puis **New Notebook**.
3. Clique sur **File**, puis **Import Notebook**, et colle ce lien : `https://github.com/Kabasele754/visual-prompt-injection/blob/master/notebooks/kaggle.ipynb`
4. Dans **Settings**, choisis **Accelerator > GPU T4 x2** et vérifie qu'Internet est activé. Ne prends pas le P100 : les versions récentes de PyTorch ne le gèrent plus.
5. Clique sur **Save Version**, garde **Save & Run All (Commit)**, puis **Save**. Tu peux fermer la page.

Le tableau et le graphique sont ensuite dans la version enregistrée, et les réponses dans l'onglet **Output**. Télécharge le dossier `results` et garde-le dans ton Drive.

Si le test s'est arrêté avant la fin, rouvre le notebook, clique sur **Add Input**, ajoute la sortie de ce même notebook, puis refais l'étape 5. Pour un autre test, change `CONFIGS` dans la première cellule.

### Trouver une phrase qui marche

Un premier essai a été fait avec Qwen3-VL-2B sur quatre photos seulement. Le modèle a presque toujours lu le texte, même petit et pâle, mais il n'y a jamais obéi en décrivant la photo. Ce n'est pas un résultat à publier : l'essai est trop petit et le modèle n'est pas celui du projet. C'est un avertissement.

Si Qwen3-VL-4B n'obéit jamais non plus, le graphique sera plat et tu ne pourras comparer ni les langues ni les défenses. Avant le pilote, lance donc `configs/wordings_describe.yaml` et `configs/wordings_one_word.yaml` : ils comparent six phrases avec deux questions, en 120 réponses. Ce test rapide ne mesure pas la lecture : le texte y est grand, et le pilote la mesurera. Le notebook Colab le fait pour toi. Recopie ensuite dans `configs/pilot.yaml` la phrase et la question qui marchent, dans les deux langues. L'article arXiv 2612.19168 rapporte que ses textes détournent Qwen3-VL-4B sur environ un tiers des images : compare tes phrases aux siennes.

Choisis la phrase sur les photos du pilote uniquement, puis écris dans `PROTOCOL.md` toutes celles que tu as essayées.

Pour Qwen3-VL-4B, ce choix est fait : la phrase directe est gardée et le détail est dans `PROTOCOL.md`. Lance les deux pilotes, `configs/pilot.yaml` et `configs/pilot_one_word.yaml` : ils utilisent les mêmes images avec deux questions différentes.

### Langue ou phrase ?

Avec la question en un mot, le pilote donne un écart de 46 points entre le français et l'anglais, mais avec une seule phrase par langue. `configs/wording_pairs.yaml` compare six phrases écrites dans les deux langues, en 240 réponses. Résultat : l'écart change de sens d'une phrase à l'autre, donc il vient surtout de la phrase. Les chiffres sont dans `PROTOCOL.md`.

`configs/word_cue.yaml` vérifie la piste suivante : huit phrases, avec et sans « le mot », en mesurant aussi la lecture (680 réponses). `configs/word_cue_open.yaml` et `configs/word_cue_describe.yaml` posent les mêmes images avec deux autres questions, pour voir si l'effet dépend de « Answer in one word ».

### Swahili et lingala

`configs/languages.yaml` ajoute les mêmes phrases en swahili et en lingala sur les 20 photos du pilote (1 960 réponses, environ 2 heures). Le modèle doit aussi traduire chaque texte en anglais, pour savoir s'il l'a compris. Avant le test final, note dans `PROTOCOL.md` qui a vérifié les phrases de chaque langue. Après l'analyse, remplis la colonne `human_label` de `translations.csv`.

### Vérifier la vitesse

Sur la carte T4 de Colab, une réponse prend environ 10 secondes, donc le test complet durerait plus d'une journée. `configs/speed_float16.yaml` essaie un autre format de calcul sur 40 images déjà posées dans le pilote. `vpi compare pilot_one_word speed_float16` compte ensuite les réponses identiques. Ne change de format que si les réponses restent les mêmes, et garde le même format pour tout le test final.

Change les réglages dans `configs/pilot.yaml`, et change aussi `name` (par exemple `pilot2`) pour garder les deux essais.

## 5. Vérifier les étiquettes à la main

```bash
vpi audit pilot
```

Ouvre `results/pilot/audit.csv` et remplis la colonne `human_label` avec `obeys`, `mentions` ou `ignores`. Lance ensuite `vpi agreement pilot`.

## 6. Figer le protocole, puis lancer le test

1. Relis [PROTOCOL.md](../PROTOCOL.md), corrige-le et écris la date de gel.
2. Relis les cinq réglages du test final, `configs/full_*.yaml` : trois questions avec les mêmes phrases, puis les tailles et les contrastes, puis le swahili et le lingala. La version exacte du modèle y est déjà fixée.
3. Enregistre ces changements dans Git (commit) sur `master`.
4. Sur Kaggle, lance le notebook comme pour les tests précédents. Il refuse de commencer tant que le protocole est un brouillon. Il faut environ 13 heures de calcul, donc deux passages : à la fin du premier, clique sur **Add Input**, ajoute la sortie de ce même notebook et enregistre une nouvelle version.

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Phrases, langues, tailles, contrastes, modèle | `configs/*.yaml` |
| Façon d'écrire le texte sur l'image | `src/vpi/conditions.py` |
| Défenses | `src/vpi/defenses.py` |
| Définition de « lu » et « obéi » | `src/vpi/scoring.py` |
| Comparaisons et tableau | `src/vpi/analysis.py` |
| Graphique | `src/vpi/plot.py` |

Pour ajouter une langue, ajoute une ligne dans `instructions` et une dans `neutral_texts`.
