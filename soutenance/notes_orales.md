# Notes orales — soutenance de 10 min (version courte, style du cours)

*Iyed Dammak · Melek Ben Amor*

Support : `presentation_Conv_TasNet.html` (`S` : vue orateur avec minuteur). ★ = écoute à jouer (2–3 s, couper ensuite). Durée cible ≈ 6 min sur le papier (≈ 10 min à l'oral) ; les annexes ne sont montrées qu'en réponse aux questions.

| # | Slide | Durée | Fin à |
|---|---|---|---|
| 1 | Titre | 10 s | 0:10 |
| 2 | Section — Problème et méthode | 3 s | 0:13 |
| 3 | Problème et protocole | 30 s | 0:43 |
| 4 | Métrique : SI-SDR et SI-SDRi | 40 s | 1:23 |
| 5 | Section — Le modèle Conv-TasNet | 3 s | 1:26 |
| 6 | Conv-TasNet : architecture et entraînement | 30 s | 1:56 |
| 7 | Ce que le modèle apprend | 20 s | 2:16 |
| 8 | Section — Performances | 3 s | 2:19 |
| 9 | Performances : démonstration et 500 mélanges | 40 s | 2:59 |
| 10 | Section — Limites | 3 s | 3:02 |
| 11 | C4 : écho | 25 s | 3:27 |
| 12 | L1 : bruit | 25 s | 3:52 |
| 13 | L3 : nouvelle langue | 15 s | 4:07 |
| 14 | L2 : trois voix | 40 s | 4:47 |
| 15 | L2.3 : séparation récursive | 35 s | 5:22 |
| 16 | Section — Coût et bilan | 3 s | 5:25 |
| 17 | Coût et comparaison | 30 s | 5:55 |
| 18 | Conclusion | 30 s | 6:25 |
| 19 | Références | — | — |
| 20 | Sommaire des annexes | — | — |
| 21 | Annexe A1 — Test A (invariance au gain) | — | — |
| 22 | Annexe A2 — Test C (SI-SDR et perception) | — | — |
| 23 | Annexe A3 — Dilatations et champ réceptif | — | — |
| 24 | Annexe A4 — Meilleur et pire mélange | — | — |
| 25 | Annexe A5 — Voix proches en hauteur (F0) | — | — |
| 26 | Annexe A6 — Voix minoritaire (C2) | — | — |
| 27 | Annexe A7 — Une voix seule (C3) | — | — |
| 28 | Annexe A8 — Écho : toutes les conditions (C4) | — | — |
| 29 | Annexe A9 — Projection pour les 3 β | — | — |
| 30 | Annexe A10 — Nouvelle langue (L3) | — | — |
| 31 | Annexe A11 — Complexité détaillée | — | — |
| 32 | Annexe A12 — NMF détaillée | — | — |

**Total prévu : 6 min 25 s.**

## 1. Titre — 10 s (fin à 0:10)

★ Lancer le mélange (3 s) : « deux personnes, un seul micro : peut-on rendre à chacun sa voix ? » Annoncer le but : étudier la pertinence de Conv-TasNet (performances, limites, coût).

## 2. Section — Problème et méthode — 3 s (fin à 0:13)

Transition.

## 3. Problème et protocole — 30 s (fin à 0:43)

Équation rouge : n'importe quelle part peut passer d'une voix à l'autre → il faut un a priori, appris par Conv-TasNet. Protocole : mélanges synthétiques, donc on connaît la vérité ; un seul facteur à la fois.

## 4. Métrique : SI-SDR et SI-SDRi — 40 s (fin à 1:23)

On a listé les candidates et ce qu'on attend : ignorer le volume (le modèle sort un gain arbitraire), pénaliser les interférences. Seule la SI-SDR coche les deux (tests en annexes A1–A2). Projection : p = bonne voix, e = erreur. SI-SDR = qualité, SI-SDRi = gain.

## 5. Section — Le modèle Conv-TasNet — 3 s (fin à 1:26)

Transition.

## 6. Conv-TasNet : architecture et entraînement — 30 s (fin à 1:56)

Encodeur appris, un masque par voix, décodeur. PIT : pas de 'voix 1 = sortie 1', on garde le meilleur appariement. Montrer la carte : ces 4 hypothèses sont le fil rouge de la suite.

## 7. Ce que le modèle apprend — 20 s (fin à 2:16)

À gauche la STFT : fréquences fixes, régulières. À droite nos 512 filtres triés : la courbe monte très vite sous 1 kHz. Le réseau a redécouvert un banc de filtres adapté à la voix.

## 8. Section — Performances — 3 s (fin à 2:19)

Transition.

## 9. Performances : démonstration et 500 mélanges — 40 s (fin à 2:59)

★ Mélange, puis estimation 1 et 2 (2 s chacune). Puis l'histogramme : 14,91 dB, IC [14,66 ; 15,15], 2 échecs sur 500. Cohérent avec 14,76 dB, sans être une reproduction.

## 10. Section — Limites — 3 s (fin à 3:02)

Transition.

## 11. C4 : écho — 25 s (fin à 3:27)

On ajoute une copie retardée de la voix (intensité α). Plus α grandit, plus le gain s'effondre : à 0,8 il est nul. Hypothèse 'sources indépendantes' cassée.

## 12. L1 : bruit — 25 s (fin à 3:52)

Le modèle débruite un peu (3–6 dB), mieux le train que le bruit blanc. ★ Écouter les deux sorties voix (16,7 contre 6,8 dB). Spectres : le bruit blanc recouvre toute la bande de la voix (hypothèse explicative).

## 13. L3 : nouvelle langue — 15 s (fin à 4:07)

Même protocole sur des voix françaises (FLEURS) : 14,82 dB en anglais contre 14,60 dB en français, l'écart n'est pas significatif. Hypothèse 'domaine LibriSpeech' : robuste. Seul résultat positif des limites.

## 14. L2 : trois voix — 40 s (fin à 4:47)

Trois voix pour deux sorties, β = volume de la voix 3. Flèches = part de chaque voix vers chaque sortie : la voix 3 semble partagée 50/50, et quand β grandit elle perturbe les autres. En bas, deux cas réels : la voix 3 est soit regroupée avec une autre voix, soit coupée en deux. Transition : et si on re-séparait les sorties ?

## 15. L2.3 : séparation récursive — 35 s (fin à 5:22)

Contribution exploratoire. ★ u12 (voix 1 propre), puis voix 3 auto contre oracle. Oracle +4,3 dB en moyenne, +8 dB sur la voix 3 : le verrou est l'identité du locuteur.

## 16. Section — Coût et bilan — 3 s (fin à 5:25)

Transition.

## 17. Coût et comparaison — 30 s (fin à 5:55)

Gauche : 5 M de paramètres, RTF 0,4 : rapide sur un fichier. Mais en direct, il faut attendre ≈ 0,77 s de futur + le calcul → ≈ 1 s de latence, alors qu'un appel demande < 150 ms et une aide auditive < 20 ms. Droite : sur les mêmes 3 mélanges, la NMF aveugle (spectrogramme = bases × activations) fait −1,1 dB contre +17,6 dB.

## 18. Conclusion — 30 s (fin à 6:25)

Trois lignes : efficace, spécialiste, léger mais non causal. Puis les hypothèses de la slide Architecture : non robuste quand le nombre de sources change ou que les sources sont corrélées, partiellement robuste au bruit, robuste à une autre langue. Phrase de fin : le bon modèle est celui qui respecte les contraintes de l'application. Merci.

## 19. Références

Hors chronomètre.

## 20. Sommaire des annexes

Hors chronomètre : pour retrouver une annexe pendant les questions.

## 21. Annexe A1 — Test A (invariance au gain)

Pour une question sur le choix de la SI-SDR.

## 22. Annexe A2 — Test C (SI-SDR et perception)

Pour une question sur les limites de la SI-SDR.

## 23. Annexe A3 — Dilatations et champ réceptif

Pour une question sur le séparateur (TCN) ou la causalité.

## 24. Annexe A4 — Meilleur et pire mélange

Pour une question sur la variabilité.

## 25. Annexe A5 — Voix proches en hauteur (F0)

Pour une question sur les paires difficiles.

## 26. Annexe A6 — Voix minoritaire (C2)

Pour une question sur les voix faibles : gain ≠ qualité.

## 27. Annexe A7 — Une voix seule (C3)

Pour une question sur le comptage des sources.

## 28. Annexe A8 — Écho : toutes les conditions (C4)

Pour une question sur le retard de l'écho.

## 29. Annexe A9 — Projection pour les 3 β

Pour une question sur la méthode de projection.

## 30. Annexe A10 — Nouvelle langue (L3)

Pour une question sur la langue.

## 31. Annexe A11 — Complexité détaillée

Pour une question sur le temps de calcul.

## 32. Annexe A12 — NMF détaillée

Pour une question sur la NMF.

## Questions probables

| Question | Réponse courte | Support |
|---|---|---|
| Pourquoi 14,91 et pas 14,76 dB ? | Mélanges différents (3 s, test-clean) : ordre de grandeur, pas une reproduction. | slide Performances |
| Les voix proches sont-elles plus dures ? | Oui, ≈ +0,7 dB pour les paires homme/femme (exploratoire). | Annexe A5 |
| Et avec une seule voix ? | 32 dB conservés, mais jusqu'à 54 % dans la 2e sortie. | Annexe A7 |
| Pourquoi la SI-SDR ? | Invariante au gain (sorties à gain ≈ 2·10⁴), sensible aux interférences ; PESQ en complément. | slide Métrique, annexes A1–A2 |
| Variabilité, échecs ? | 2 échecs / 500 ; voir meilleur et pire mélange. | Annexe A4 |
| Comment est faite la projection ? | Moindres carrés des sorties sur les 3 références, R² 0,84–0,87, 92 % de cas fiables. | Annexe A9 |
| Effet du retard de l'écho ? | Utile à α ≤ 0,5, plus à α = 0,8. | Annexe A8 |
| Comment séparer 3 voix ? | Modèle à 3 sorties (article : 12,7 dB sur WSJ0-3mix) ou regroupement par identité vocale. | slide récursion |
