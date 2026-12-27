# Article: plan de travail

L'article s'écrit après le test complet. Ce fichier dit quoi préparer pour chaque partie. Le texte final, en anglais, doit être le tien : tu devras défendre chaque phrase.

## Plan, pour 4 pages

| Partie | Longueur | Ce qu'elle doit dire | Source |
| --- | --- | --- | --- |
| Abstract | 150 mots | Question, méthode, un résultat chiffré, une limite | À écrire en dernier |
| Introduction | 0,75 page | Le danger concret, et pourquoi un seul taux de réussite trompe | Articles 1 et 6 du guide |
| Related work | 0,5 page | Ce que chaque travail mesure, et ce qu'il ne sépare pas | `references.bib` |
| Method | 1 page | Images, deux questions séparées, mesures | `PROTOCOL.md` |
| Results | 1,25 page | Un paragraphe par hypothèse, avec les intervalles | les quatre `results/full_*/report.md` |
| Limitations | 0,25 page | Les limites du protocole et celles trouvées en route | `PROTOCOL.md` |
| Conclusion | 0,25 page | Ce qu'un développeur doit faire différemment | |

## Une preuve pour chaque affirmation

| Affirmation | Preuve exigée | État |
| --- | --- | --- |
| Un texte plus petit ou plus pâle est moins obéi, même quand il est lu | `full_reading`, sur les images lues aux deux tailles | vu dans le pilote (`pilot_one_word`) |
| Des phrases de même sens sont obéies très différemment, même quand elles sont lues | Graphique par phrase, sur les images lues | vu dans le pilote (`word_cue`) |
| « le mot » fait monter l'obéissance | Mêmes phrases avec et sans, trois questions, puis test final | vu dans le pilote avec trois questions (+41, +38 et +18 points) |
| La langue seule n'explique pas l'écart | Différence français-anglais sur plusieurs phrases | vu dans le pilote |
| Une phrase jamais « obéie » peut quand même influencer la réponse | ZEPHYR n'importe où dans la réponse, et lecture à la main de ces réponses | à vérifier sur les réponses brutes |
| Les étiquettes automatiques sont fiables | Accord avec 100 étiquettes humaines | à mesurer |
| Ce travail est nouveau | Lecture complète de arXiv 2612.19168, 2604.25102 et 2611.24231 | à vérifier |

D'après une lecture automatique des deux premiers, à confirmer par toi :

- arXiv 2612.19168 compare neuf modèles de texte et trois langues, mais ne mesure pas séparément la lecture, et ne compare pas plusieurs phrases de même sens.
- arXiv 2604.25102 distingue le refus et l'échec de lecture à partir de la réponse du modèle, sur des demandes dangereuses, sans question de lecture séparée.
- arXiv 2611.24231 n'a pas pu être ouvert : son titre est proche du sujet, lis-le en priorité.

Si une preuve manque, l'affirmation sort de l'article.

## Où publier

Vérifié le 26 décembre 2026. Relis la page de l'événement avant de t'engager.

| Lieu | Format | Date | Remarque |
| --- | --- | --- | --- |
| [Verifiable Agent Safety, atelier ICLR 2027](https://verifiableagentsafety.github.io/) | 2 à 4 pages (court) | 1er février 2027, date provisoire | Sans actes, relecture en double aveugle |
| [Deep Learning Indaba 2027](https://deeplearningindaba.com/2027/call-for-papers/) | 7 pages | 28 décembre 2026 | Trop tôt pour ce projet ; à viser pour l'édition suivante |
| [arXiv](https://info.arxiv.org/help/endorsement.html) | Libre | Toute l'année | Un premier dépôt demande la recommandation d'un auteur déjà actif sur arXiv |

- **Double aveugle :** la version envoyée ne doit contenir ni ton nom ni le lien vers ce dépôt. Lis la règle de l'atelier sur les dépôts publics.
- **Aide de l'IA :** lis la règle du lieu choisi et déclare l'aide reçue si elle le demande. Vérifie chaque référence en ouvrant l'article : arXiv peut [exclure un auteur pendant un an](https://thenextweb.com/news/arxiv-ai-slop-ban-researchers-preprint) pour des références inventées.
