# Notes orales — version détaillée

*Iyed Dammak · Melek Ben Amor*

Support : `presentation_Conv_TasNet_detaillee.html` (`S` : vue orateur). Version sans contrainte de durée, qui suit le rapport partie par partie ; pour une soutenance de 10 min, sauter les slides marquées « détail » ou utiliser la version courte `../secondaire_10min/`.

## 1. Titre

Accroche : faire écouter le mélange. « Deux personnes parlent en même temps devant un seul micro : comment les séparer, et jusqu'où un réseau entraîné pour cela tient-il ? »

## 2. 0 · Contexte et objectifs

Présenter les 4 objectifs et le fil du plan : on comprend le modèle, on le valide là où il est censé marcher, puis on le pousse hors de ses hypothèses, et on termine par le coût et la comparaison.

## 3. 1 · Formulation

Insister sur l'équation avec h : n'importe quelle part peut être transférée d'une voix à l'autre sans changer l'observation. La seule façon de lever l'ambiguïté est un a priori sur ce qu'est une voix — c'est ce que Conv-TasNet apprend.

## 4. 1 · Objectif et méthode

Les trois critères (préserver, réduire, limiter) préparent le choix des métriques. L'ambiguïté de permutation reviendra deux fois : PIT pendant l'entraînement, appariement optimal pendant l'évaluation.

## 5. 2 · Bases de données

Justifier le choix : sans références, pas de métrique objective. Prévenir dès maintenant que nos mélanges ne sont pas ceux de Libri2Mix — cela explique plus tard l'écart 14,91 vs 14,76 dB.

## 6. 2 · Prétraitement et mélanges contrôlés

Le N = 24 000 échantillons fixe la dimension de tous les signaux. Le paramètre β (et plus tard α, SIR, SNR) permet de faire varier UN facteur à la fois — c'est la logique de toute l'étude.

## 7. 2 · Écouter avant de mesurer

Faire écouter 1, 3 et 5 (2 s chacun). Transition directe vers les métriques : on a besoin d'un critère objectif, et il faut le choisir avec soin.

## 8. 3 · Métriques candidates

C'est la démarche scientifique que je veux montrer : hypothèses sur ce qu'un bon critère doit faire, puis vérification expérimentale. MSE et SNR sont naturels mais dépendent du gain ; cosinus et SI-SDR non ; la PESQ apporte la perception.

## 9. 3 · SI-SDR, SI-SDRi et appariement

Pointer le dessin : p est la bonne voix, e est l'erreur. Le lien avec le cosinus est une identité (orthogonalité). Distinguer SI-SDR (qualité) et SI-SDRi (gain) : cette distinction sera cruciale en partie 5 pour la voix minoritaire.

## 10. 3 · Test A : gain et polarité

Lire le tableau colonne par colonne : MSE et SNR bougent avec le gain (rouge) alors que rien n'a changé dans le contenu ; la SI-SDR (vert) reste fixe, et ne baisse qu'avec l'interférence réelle. Valeurs : sorties enregistrées du rapport.

## 11. 3 · Tests B et C

B confirme la sensibilité monotone de toutes les métriques. C est la limite : à SI-SDR ≈ 5 dB, la PESQ va de 1,46 (bruit blanc) à 2,73 (train). Faire écouter bruit blanc vs train : la différence perceptive est évidente. D'où : SI-SDR comme critère principal, PESQ et écoute comme compléments.

## 12. 3 · Synthèse et choix

Conclure la partie 3 en une phrase : on a choisi la SI-SDR parce qu'on a vérifié qu'elle fait ce qu'on attend, pas par convention. Et on connaît sa limite perceptive.

## 13. 4.1 · Idée générale

Mettre en parallèle notre schéma et la figure originale. L'idée clé : on garde la logique du masquage, mais la 'transformée' est apprise.

## 14. 4.2 · Encodeur

Le schéma explique le découpage en fenêtres ; la figure de droite montre les VRAIS filtres de notre checkpoint (calculés pour cette présentation) : ils redécouvrent une analyse fréquentielle, très fine sous 1 kHz. Signaler honnêtement l'absence de ReLU dans notre checkpoint (le rapport écrit ReLU).

## 15. 4.3 · Séparateur TCN

Expliquer pourquoi un TCN : il faut du contexte pour suivre une voix. Résiduel = optimisation profonde ; skip = chaque bloc contribue aux masques.

## 16. 4.3 · Dilatations

Montrer la pile WaveNet, puis notre courbe : ×31 de contexte à coût égal. 1,5 s ≈ plusieurs syllabes, assez pour suivre un timbre. Garder ce chiffre en tête : non causal → limite pour le streaming (partie 7).

## 17. 4.4–4.5 · Masques et décodeur

Comparer la figure pédagogique (synthétique) et les vraies cartes : les zones actives alternent entre voix 1 et voix 2. Point technique : masques non bornés → gain des sorties ≈ 2·10⁴ (vu en partie 5 et 6), sans effet sur la SI-SDR.

## 18. 4.6–4.7 · PIT et checkpoint

PIT : on ne force pas 'voix 1 = sortie 1'. Le tableau du checkpoint donne les hypothèses d'entraînement : la carte de gauche sera notre fil rouge de la partie 6.

## 19. 4.8 · Mise en pratique

Écouter mélange puis les deux estimations. Lire le tableau : SI-SDR passe de ~0 à 14,4 dB. Transition : un seul exemple ne caractérise pas un modèle → partie 5, 500 mélanges.

## 20. 5 · Plan et protocole commun

Présenter les trois questions et le protocole commun : seul le facteur étudié change. Les mêmes 500 paires servent partout → comparaisons appariées.

## 21. 5.2 · C1 performances nominales

Chiffres clés : moyenne 14,91, IC [14,66 ; 15,15], 2/500 échecs. Préciser la portée du bootstrap (mélanges, pas locuteurs).

## 22. 5.2 · C1 intuition : qu’est-ce qui rend une paire difficile ?

Nouvelle analyse, faite pour la présentation à partir des scores existants : on n'a rien re-séparé, on a seulement estimé la F0 de chaque voix. Résultat : +0,7 dB pour les paires mixtes et une tendance monotone avec l'écart de F0. Rester prudent : estimation de genre approximative, effet modeste.

## 23. 5.3 · C2 déséquilibre

C'est un résultat important : l'hypothèse est confirmée. Lire la ligne +20 dB du tableau.

## 24. 5.3 · C2 intuition et écoutes

Montrer la figure : l'écart vert est le gain ; il grandit alors que la qualité absolue (rouge) chute. Faire écouter la même paire à 0 puis +20 dB : la sortie 2 devient mauvaise.

## 25. 5.4 · C5 réussite p0490 (21,38 dB)

Faire écouter mélange, puis estimation 1 et estimation 2. Le meilleur mélange : les résidus sont très faibles sur toute la bande ; les deux estimations sont presque indiscernables des références.

## 26. 5.4 · C5 médian p0191 (15,19 dB)

Faire écouter mélange, puis estimation 1 et estimation 2. Cas représentatif : les structures harmoniques sont retrouvées ; le résidu se concentre sur les attaques et les zones de recouvrement.

## 27. 5.4 · C5 difficile p0147 (−1,79 dB)

Faire écouter mélange, puis estimation 1 et estimation 2. Les résidus contiennent des harmoniques de l’autre locuteur : la séparation échoue sur ce mélange, sans cause générale établie (permutation locale, timbres proches ?).

## 28. 5.5 · Synthèse partie 5

Transition vers la partie 6 : maintenant qu'on sait que le modèle marche dans son domaine, on casse ses hypothèses une à une.

## 29. 6 · Plan des limites

Présenter la carte : chaque expérience modifie une hypothèse précise.

## 30. 6.2.1 · C3 voix seule

Faire écouter le pire cas : la sortie secondaire contient une partie de la voix. Le nuage montre que les rares fuites coïncident avec une faible fidélité. Rapport RMS sortie/entrée ≈ 22 000 : anomalie de gain.

## 31. 6.2.2 · C4 écho — protocole et mesures

Lire le tableau : la colonne gain chute quand α augmente.

## 32. 6.2.2 · C4 écho — écoutes et intuition

Écouter de haut en bas : à α = 0,2 la sortie secondaire est quasi vide ; à α = 0,8 elle contient une partie de la voix. Le boxplot montre que l'effet est général, pas propre à cet exemple.

## 33. 6.3 · L1 protocole et écoutes (train)

Écouter la sortie voix puis l'autre sortie : le modèle range assez bien le train dans la 2e sortie.

## 34. 6.3 · L1 résultats

Comparer la sortie voix bruit blanc (6,8 dB) à celle du train (16,7 dB).

## 35. 6.3 · L1 intuition spectrale

Graphe ajouté pour l'intuition. Bien dire que c'est une hypothèse explicative : on n'a testé qu'un bruit réel.

## 36. 6.4.1 · L2 trois voix — protocole

Présenter le protocole et le tableau des corrélations moyennes.

## 37. 6.4.1 · L2 écoutes pour les trois β

Faire écouter les sorties pour β = 0,5 puis β = 2 : la bascule est très audible.

## 38. 6.4.2 · L2.2 méthode

Méthode : on explique chaque sortie comme combinaison linéaire des trois références.

## 39. 6.4.2 · L2.2 projection pour les trois β

Parcourir les trois lignes de haut en bas : la 3e voix prend de plus en plus de place dans la composition des sorties.

## 40. 6.4.2 · L2.2 graphe de flux

Graphe nouveau, construit à partir des pourcentages « où va la voix j » du CSV L2.2. L'épaisseur des flèches = part de la voix. Insister : la moyenne 50/50 cache deux comportements bien distincts (histogramme).

## 41. 6.4.2 · L2.2 résultats

Chiffres du CSV L2.2. Insister : aucun cas où une voix disparaît — elle est regroupée ou coupée.

## 42. 6.4.2 · L2.2 exemples à écouter

Écouter les sorties des deux exemples ; les mini-graphes de flux disent où part chaque voix (pourcentages du CSV L2.2). Transition : si une sortie contient deux voix, pourquoi ne pas la re-séparer ?

## 43. 6.4.3 · L2.3 récursion — protocole

u12 et u22 ≈ voix 1 et 2 (0,98/0,97), u11 et u21 portent chacun ~0,67 de la voix 3 → il faudrait les fusionner.

## 44. 6.4.3 · L2.3 arbre de récursion à écouter

Parcourir l'arbre de gauche à droite en faisant écouter : mélange, ŷ1, puis u11 (morceau de voix 3), u12 (voix 1 propre), puis auto contre oracle voix 3.

## 45. 6.4.3 · L2.3 récursion — résultats

Résultats chiffrés et l'intuition sur l'identité vocale.

## 46. 6.5 · L3 généralisation

Écouter un mélange EN puis FR. Le contrôle par paires mixtes (exploratoire) réduit encore la question de la composition des paires.

## 47. 6.6 · Synthèse des limites

Récapituler avec la carte : deux hypothèses cassées, une partiellement, une qui tient.

## 48. 7.1 · Coût de l’architecture

Distinguer taille des poids (19 Mio, petit) et coût arithmétique (5 GMACs/s, important).

## 49. 7.2–7.3 · Temps CPU et RTF

Bien distinguer traitement hors ligne plus rapide que la durée (RTF < 1) et streaming causal faible latence (ce que demanderait une aide auditive).

## 50. 8.1 · Principe de la NMF

Expliquer W (spectres types) et H (quand ils sont actifs). Le point faible est le regroupement aveugle des bases en deux voix.

## 51. 8.2 · Comparaison sur les mêmes mélanges

Écouter NMF voix 1 contre Conv-TasNet voix 1. Insister : la comparaison porte sur une NMF aveugle ; avec des dictionnaires par locuteur, ce serait une autre expérience.

## 52. 8.3–8.4 · Bruit blanc et coût de la NMF

Deux idées : sous bruit blanc, la hiérarchie est la même (3,2 / 13,95 contre −0,19 / 3,51) ; la NMF est légère mais sa qualité de factorisation n'est pas une qualité de séparation.

## 53. 9 · Conclusion

Répondre à la problématique en trois blocs. Terminer sur le compromis qualité ↔ robustesse ↔ complexité.

## 54. Références

Slide de référence.

## 55. Annexe · résultats publiés

Annexe pour les questions (positionnement, modèle à 3 sorties).
