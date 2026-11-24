# Notes orales — soutenance de 10 min

*Iyed Dammak · Melek Ben Amor*

Support : `presentation_Conv_TasNet_10min.html` (`S` : vue orateur avec minuteur). ★ = écoute à jouer (2–3 s, couper ensuite). Durée cible ≈ 9 min 30 s ; les annexes ne sont montrées qu'en réponse aux questions.

| # | Slide | Durée | Fin à |
|---|---|---|---|
| 1 | Titre | 10 s | 0:10 |
| 2 | Problème et objectifs | 30 s | 0:40 |
| 3 | Données et protocole | 20 s | 1:00 |
| 4 | Métriques : candidates et test A | 35 s | 1:35 |
| 5 | Métriques : SI-SDR, test C, décision | 25 s | 2:00 |
| 6 | Conv-TasNet : représentation apprise | 30 s | 2:30 |
| 7 | Dilatations, PIT, checkpoint | 25 s | 2:55 |
| 8 | Démonstration : cas médian | 30 s | 3:25 |
| 9 | C1 : performances et paires difficiles | 35 s | 4:00 |
| 10 | C2 : voix minoritaire | 35 s | 4:35 |
| 11 | C3 / C4 : voix seule et écho | 30 s | 5:05 |
| 12 | L1 : bruit | 30 s | 5:35 |
| 13 | L2 : trois voix, graphe de flux | 40 s | 6:15 |
| 14 | L2 : écouter regroupement et fragmentation | 25 s | 6:40 |
| 15 | L2.3 : séparation récursive | 40 s | 7:20 |
| 16 | L3 : généralisation | 20 s | 7:40 |
| 17 | Complexité | 30 s | 8:10 |
| 18 | NMF | 30 s | 8:40 |
| 19 | Conclusion | 30 s | 9:10 |
| 20 | Références | — | — |
| 21 | Annexe A1 — C5 réussite et échec | — | — |
| 22 | Annexe A2 — projection pour les 3 β | — | — |
| 23 | Annexe A3 — C4 détaillé | — | — |

**Total prévu : 9 min 10 s.**

## 1. Titre — 10 s (fin à 0:10)

★ Lancer le mélange (3 s) pendant la phrase d'accroche : « deux personnes, un seul micro : peut-on rendre à chacun sa voix ? » Annoncer les trois questions : performance, limites, coût.

## 2. Problème et objectifs — 30 s (fin à 0:40)

Pointer l'équation rouge : n'importe quelle part peut passer d'une voix à l'autre. D'où l'a priori appris. Annoncer les 4 objectifs = le plan.

## 3. Données et protocole — 20 s (fin à 1:00)

Aller vite : la clé est qu'on connaît les références, et qu'on ne change qu'un facteur à la fois.

## 4. Métriques : candidates et test A — 35 s (fin à 1:35)

C'est la démarche que je veux montrer : on n'a pas pris la SI-SDR par convention. Lire le test A : SNR rouge, SI-SDR verte.

## 5. Métriques : SI-SDR, test C, décision — 25 s (fin à 2:00)

Projection : p = bonne voix, e = erreur. ★ Écouter bruit blanc puis train à 5 dB : même SI-SDR, perception très différente. Décision.

## 6. Conv-TasNet : représentation apprise — 30 s (fin à 2:30)

Montrer la Fig. 1 puis nos vrais filtres : diagonale fréquentielle, très dense sous 1 kHz. Point technique honnête : pas de ReLU d'encodeur dans notre checkpoint.

## 7. Dilatations, PIT, checkpoint — 25 s (fin à 2:55)

Dilatations : contexte long pour suivre une voix. PIT : pas de 'voix 1 = sortie 1'. Montrer la carte des hypothèses : fil rouge de la suite.

## 8. Démonstration : cas médian — 30 s (fin à 3:25)

★ Mélange (2 s), puis estimation 1 et estimation 2 (2 s chacune). Résidus faibles.

## 9. C1 : performances et paires difficiles — 35 s (fin à 4:00)

Chiffres : 14,91 dB, IC [14,66 ; 15,15], 2 échecs sur 500. Analyse ajoutée : à partir de la F0 de chaque voix, les paires mixtes gagnent ~0,7 dB et l'effet croît avec l'écart de hauteur. Rester prudent : exploratoire.

## 10. C2 : voix minoritaire — 35 s (fin à 4:35)

Message central de la partie 5. Figure : l'écart vert (gain) grandit alors que la qualité (rouge) chute. ★ Écouter sortie 2 à 0 dB puis à +20 dB.

## 11. C3 / C4 : voix seule et écho — 30 s (fin à 5:05)

C3 : 32 dB de fidélité, mais jusqu'à 54 % de la voix dans la 2e sortie. C4 : le gain s'effondre avec α. ★ Écouter la sortie secondaire pour α = 0,2 (vide) puis α = 0,8 (contient la voix).

## 12. L1 : bruit — 30 s (fin à 5:35)

Train : 4,5–6 dB de gain, bruit blanc : 3,1–4,2 dB, à tous les SNR. ★ Écouter les deux sorties voix (16,7 contre 6,8 dB). Spectres = hypothèse explicative, pas une preuve.

## 13. L2 : trois voix, graphe de flux — 40 s (fin à 6:15)

Graphe de flux : épaisseur = part de la voix. La moyenne 50/50 de la voix 3 cache deux comportements (histogramme) : regroupement 58 %, fragmentation 34 %.

## 14. L2 : écouter regroupement et fragmentation — 25 s (fin à 6:40)

★ Écouter sortie 1 du 2+1 (deux voix), puis sortie 1 et 2 du fractionnaire (voix 3 dans les deux). Transition : pourquoi ne pas re-séparer ces sorties ?

## 15. L2.3 : séparation récursive — 40 s (fin à 7:20)

Contribution exploratoire. ★ Écouter u11 (moitié de la voix 3), u12 (voix 1 propre), puis voix 3 auto contre oracle. Oracle +4,3 dB en moyenne, +8 dB sur la voix 3 : le verrou est le regroupement (piste : embedding de locuteur).

## 16. L3 : généralisation — 20 s (fin à 7:40)

IC contient 0 : pas de différence nette. Phrase-clé de la partie 6 : données ≠ tâche.

## 17. Complexité — 30 s (fin à 8:10)

Poids petits (19 Mio) mais ≈ 5 GMACs/s. RTF 0,4 ≠ latence : le modèle attend 1,5 s de contexte.

## 18. NMF — 30 s (fin à 8:40)

Mêmes 3 mélanges : NMF −1,1 dB, Conv-TasNet +17,6 dB. ★ Écouter NMF puis Conv-TasNet. Nuance : NMF aveugle, petit échantillon.

## 19. Conclusion — 30 s (fin à 9:10)

Répondre à la question du début en trois blocs, montrer la carte finale. Phrase de fin : le bon modèle est celui qui respecte les contraintes de l'application. Merci.

## 20. Références

Hors chronomètre.

## 21. Annexe A1 — C5 réussite et échec

Pour une question sur la variabilité.

## 22. Annexe A2 — projection pour les 3 β

Pour une question sur la méthode de projection.

## 23. Annexe A3 — C4 détaillé

Pour une question sur le retard de l'écho.

## Questions probables

| Question | Réponse courte | Support |
|---|---|---|
| Pourquoi 14,91 et pas 14,76 dB ? | Mélanges différents (3 s, test-clean) : ordre de grandeur, pas une reproduction. | slide C1 |
| Pourquoi la SI-SDR ? | Invariante au gain (sorties à gain ≈ 2·10⁴), sensible aux interférences ; PESQ en complément. | slides métriques |
| Variabilité, échecs ? | 2 échecs / 500 ; voir meilleur et pire mélange. | Annexe A1 |
| Comment est faite la projection ? | Moindres carrés des sorties sur les 3 références, R² 0,84–0,87, 92 % de cas fiables. | Annexe A2 |
| Effet du retard de l'écho ? | Utile à α ≤ 0,5, plus à α = 0,8. | Annexe A3 |
| Comment séparer 3 voix ? | Modèle à 3 sorties (article : 12,7 dB sur WSJ0-3mix) ou regroupement par identité vocale. | slide récursion |
