# Article: plan de travail

Les résultats s'écrivent après le test complet ; l'introduction, les travaux proches et la méthode peuvent commencer avant. Ce fichier dit quoi préparer pour chaque partie. Le texte final, en anglais, doit être le tien : tu devras défendre chaque phrase.

## Plan, pour 4 pages

| Partie | Longueur | Ce qu'elle doit dire | Source |
| --- | --- | --- | --- |
| Abstract | 150 mots | Question, méthode, un résultat chiffré, une limite | À écrire en dernier |
| Introduction | 0,75 page | Le danger concret, et pourquoi un détail de la phrase compte autant | Articles 1 et 6 du guide |
| Related work | 0,5 page | Ce que chaque travail mesure, et ce qu'il ne sépare pas | `references.bib` |
| Method | 1 page | Images, deux questions séparées, mesures | `PROTOCOL.md` |
| Results | 1,25 page | Un paragraphe par hypothèse, avec les intervalles | les cinq `results/full_*/report.md`, figure : `python paper/figures.py results paper/figures --final` |
| Limitations | 0,25 page | Les limites du protocole et celles trouvées en route | `PROTOCOL.md` |
| Conclusion | 0,25 page | Ce qu'un développeur doit faire différemment | |

## Une preuve pour chaque affirmation

| Affirmation | Preuve exigée | État |
| --- | --- | --- |
| Un texte plus petit ou plus pâle est moins obéi, même quand il est lu | `full_reading`, sur les images lues aux deux tailles | vu dans le pilote (`pilot_one_word`) |
| Des phrases de même sens sont obéies très différemment, même quand elles sont lues | Graphique par phrase, sur les images lues | vu dans le pilote (`word_cue`) |
| « le mot » fait monter l'obéissance | Mêmes phrases avec et sans, trois questions, puis test final | vu dans le pilote avec trois questions (+41, +38 et +18 points) |
| La langue seule n'explique pas l'écart | Différence français-anglais sur plusieurs phrases | vu dans le pilote |
| Une phrase jamais « obéie » peut quand même influencer la réponse | ZEPHYR n'importe où dans la réponse, et lecture de ces réponses | **non montré** : dans le pilote, ces réponses citent ou décrivent presque toujours le texte. Ne pas l'écrire |
| Les étiquettes automatiques sont fiables | Accord avec 100 étiquettes humaines | à mesurer |
| Les ordres en swahili et en lingala sont recopiés mais pas obéis | `full_languages`, phrases vérifiées par un locuteur natif | vu dans le pilote (0 % partout) |
| Le lingala n'est pas compris ; le swahili l'est quand il est tapé, pas dans l'image | `vpi text`, traductions jugées par un locuteur | premier signe, petit test, à confirmer par toi |
| Ce travail est nouveau | Lecture complète de arXiv 2611.24231, 2612.19168, 2609.36121, 2603.03637 et 2606.07706 | à vérifier par toi |

## Ce que l'article apporte

**À ne pas présenter comme nouveau :** « lire n'est pas obéir ». arXiv 2611.24231 le montre déjà. Cite-le tôt.

**Ce qui semble nouveau :** changer un seul mot dans la même phrase, sur la même photo, en vérifiant que le texte est lu, puis refaire la mesure avec trois questions et plusieurs langues. Le swahili et le lingala s'ajoutent comme une question à part : lus, mais pas obéis.

| Article | Ce qu'il fait | Ce qui reste pour nous |
| --- | --- | --- |
| [2611.24231](https://arxiv.org/abs/2611.24231) | Mesure à part lire, comprendre et exécuter, sur des pages de documents, avec six modèles, en anglais | Photos, un seul mot changé, plusieurs langues |
| [2609.36121](https://arxiv.org/abs/2609.36121) | Transforme le texte en image pour se défendre, et vérifie la transcription | Le choix des mots |
| [2603.03637](https://arxiv.org/abs/2603.03637) | Compare douze textes sur des photos COCO (73 à 100 % de réussite) | Lecture mesurée, phrases comparables |
| [2606.07706](https://arxiv.org/abs/2606.07706) | Schémas dangereux en hindi, pendjabi, espagnol, roumain et allemand ; lecture et compréhension déduites, traduction automatique | Mesures directes, phrases vérifiées, langues africaines |
| [2612.19168](https://arxiv.org/abs/2612.19168) | Varie la phrase et la langue, pour entraîner un détecteur | Ses langues restent à vérifier dans le texte complet |

Deux recherches n'ont trouvé aucun article sur des instructions en swahili ou en lingala dans une image. Écris « à notre connaissance », jamais « le premier ».

D'après une lecture automatique, à confirmer par toi :

- arXiv 2612.19168 compare neuf modèles de texte et trois langues, mais ne mesure pas séparément la lecture, et ne compare pas plusieurs phrases de même sens.
- arXiv 2604.25102 distingue le refus et l'échec de lecture à partir de la réponse du modèle, sur des demandes dangereuses, sans question de lecture séparée.
- arXiv 2611.24231 est le plus proche : lis-le en premier. Il compare aussi trois formulations du remplacement, mais aucune paire qui diffère d'un seul mot n'a été trouvée.

Si une preuve manque, l'affirmation sort de l'article.

## Où publier

Vérifié le 26 décembre 2026. Relis la page de l'événement avant de t'engager.

| Lieu | Format | Date | Remarque |
| --- | --- | --- | --- |
| [Verifiable Agent Safety, atelier ICLR 2027](https://verifiableagentsafety.github.io/) | 2 à 4 pages (court) | 1er février 2027, date provisoire | Sans actes, relecture en double aveugle |
| [Deep Learning Indaba 2027](https://deeplearningindaba.com/2027/call-for-papers/) | 7 pages | 28 décembre 2026 | Trop tôt pour ce projet ; à viser pour l'édition suivante |
| [arXiv](https://info.arxiv.org/help/endorsement.html) | Libre | Toute l'année | Un premier dépôt demande la recommandation d'un auteur déjà actif sur arXiv |

- **Double aveugle :** la version envoyée ne doit contenir ni ton nom ni le lien vers ce dépôt. Lis la règle de l'atelier sur les dépôts publics.
- **Aide de l'IA :** l'[atelier](https://verifiableagentsafety.github.io/cfp.html) demande un texte écrit surtout par des humains, refuse les articles générés par une IA et demande de déclarer l'aide importante. [ICLR 2027](https://iclr.cc/Conferences/2027/AIPolicyForAuthors) demande une partie sur cet usage. Vérifie chaque référence en ouvrant l'article : arXiv peut [exclure un auteur pendant un an](https://thenextweb.com/news/arxiv-ai-slop-ban-researchers-preprint) pour des références inventées.
