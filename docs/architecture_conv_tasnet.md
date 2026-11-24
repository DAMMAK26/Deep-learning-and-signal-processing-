# 4. Conv-TasNet : comment le modèle sépare deux voix

**Article central :** Yi Luo et Nima Mesgarani, *Conv-TasNet: Surpassing Ideal Time–Frequency Magnitude Masking for Speech Separation* (2019). [Article](https://arxiv.org/abs/1809.07454) · [Version illustrée en accès libre](https://pmc.ncbi.nlm.nih.gov/articles/PMC6726126/)

## 4.1. Idée générale : séparer sans passer par une STFT fixe

Les méthodes classiques appliquent souvent une **transformée de Fourier à court terme (STFT)**, puis estiment des masques dans le plan temps-fréquence. Conv-TasNet propose une autre approche : **apprendre directement une représentation du signal temporel**, puis y appliquer des masques propres à chaque voix.

![Vue d'ensemble du modèle](figures/01_vue_ensemble.png)

**Lecture du schéma, de gauche à droite :**

1. **Mélange observé** : $y(t)=s_1(t)+s_2(t)$, un seul canal.
2. **Encodeur** : transforme le signal en coefficients latents $W$ à l'aide de filtres appris.
3. **Séparateur TCN** : exploite le contexte temporel pour prédire deux masques $M_1$ et $M_2$.
4. **Masquage** : les deux estimations latentes sont $D_i=M_i\odot W$.
5. **Décodeur** : transforme $D_1$ et $D_2$ en deux formes d'onde $\hat s_1(t)$ et $\hat s_2(t)$.

> **Point à retenir :** le réseau ne prédit pas directement deux formes d'onde « d'un seul coup » ; il prédit des masques *dans une représentation apprise*, puis reconstruit l'audio. Le principe est analogue au masquage spectral, mais les axes de la représentation n'ont pas nécessairement le sens de fréquences de Fourier.

## 4.2. Première étape — L'encodeur : apprendre une représentation de l'audio

![Encodeur appris](figures/02_encodeur.png)

Le mélange est découpé en **fenêtres qui se chevauchent**. Un banc de $N$ filtres appris est appliqué par convolution 1D, suivi d'une activation non négative de type ReLU :

$$
W=\operatorname{ReLU}\bigl(\operatorname{Conv1D}_{U}(y)\bigr),
\qquad W\in\mathbb R_{\geq0}^{N\times K}.
$$

- $N$ : nombre de filtres appris (nombre de **canaux latents**).
- $K$ : nombre de positions temporelles après convolution.
- $U$ : filtres appris, à la différence d'une base fréquentielle fixée à l'avance.

**À expliquer en pointant la figure :** le signal de gauche est une onde temporelle ; la matrice de droite contient l'activation de chaque filtre latent au fil du temps. **Ce n'est pas un spectrogramme STFT.**

Pour **notre checkpoint Asteroid**, les paramètres annoncés sont : **512 filtres**, un noyau de **16 échantillons**, un pas de **8 échantillons**, à **8 kHz**. Une fenêtre couvre donc **2 ms** et le pas **1 ms**. Ces paramètres sont propres au checkpoint et ne doivent pas être confondus avec tous les réglages testés dans l'article.

## 4.3. Deuxième étape — Le séparateur : pourquoi un TCN ?

Le séparateur doit comprendre **quelles activations appartiennent à quelle voix**. Une information isolée à un instant ne suffit pas : l'identité d'un locuteur dépend aussi de l'évolution des caractéristiques **sur plusieurs instants**.

Conv-TasNet utilise un **Temporal Convolutional Network (TCN)** : une suite de blocs convolutifs 1D capable de capturer des dépendances temporelles étendues.

![Structure des chemins du TCN](figures/04_tcn_connexions.png)

### Ce qui circule dans un bloc TCN

- **Chemin principal / résiduel (orange)** : transporte les caractéristiques d'un bloc au suivant, avec une mise à jour résiduelle qui facilite l'optimisation.
- **Connexion de saut ou *skip connection* (verte)** : chaque bloc produit aussi une contribution envoyée à l'agrégation finale des caractéristiques servant au calcul des masques.
- **Convolutions 1×1** : mélangent les informations entre les canaux.
- **Convolution temporelle dilatée** : intègre le contexte temporel ; dans Conv-TasNet, elle est organisée en version *depthwise separable* pour limiter le coût.
- **Normalisation et PReLU** : contrôlent la distribution des activations et introduisent une non-linéarité.

> Les flèches de la figure sont **pédagogiques** : le schéma isole les deux types de liaisons, sans reproduire tous les sous-blocs ni l'ordre exact de chaque opération du papier.

### Focus : les convolutions dilatées

![Effet du taux de dilatation](figures/03_dilatations.png)

Avec un noyau de taille $P=3$, une convolution de dilatation $d$ consulte trois positions $t-d$, $t$, $t+d$ (schéma non causal). Plus $d$ est grand, plus les positions consultées sont éloignées, **sans augmenter le nombre de coefficients du noyau**.

Dans un empilement, les dilatations peuvent progresser comme :

$$d=1,\,2,\,4,\,8,\,\ldots$$

**Intérêt :** augmenter rapidement le **champ réceptif** et tenir compte d'un contexte temporel plus long. Cela ne garantit pas automatiquement une meilleure séparation : l'efficacité doit être évaluée expérimentalement.

Pour le checkpoint utilisé : le séparateur comporte **8 blocs par répétition et 3 répétitions** (24 blocs au total), avec des canaux internes et de saut documentés dans sa configuration. Le champ réceptif exact dépend de l'ensemble de ces paramètres et de la convolution interne.

## 4.4. Troisième étape — Des caractéristiques aux deux masques

Le TCN produit les informations nécessaires pour générer un masque par source et par canal latent :

$$
M_1,M_2=\operatorname{Separator}(W),\qquad D_i=M_i\odot W.
$$

![Masquage de la représentation latente](figures/05_masques.png)

**Comment lire la figure :**

- $W$ contient des caractéristiques **partagées** extraites du mélange.
- $M_1$ sélectionne ou pondère les caractéristiques attribuées à la première voix.
- $M_2$ sélectionne ou pondère celles attribuées à la deuxième voix.
- $D_1$ et $D_2$ sont les représentations masquées à reconstruire.

**Attention :** les cartes de cette figure sont **synthétiques, purement illustratives** ; elles ne sont pas les véritables activations du checkpoint sur tes enregistrements.

Dans **notre checkpoint**, la configuration indique une activation de masque **ReLU**. Il ne faut donc **pas supposer** que les coefficients des masques sont forcément entre 0 et 1 ni que $M_1+M_2=1$. Certains schémas pédagogiques utilisant un partage strict des masques seraient trompeurs pour ce checkpoint.

## 4.5. Quatrième étape — Le décodeur : revenir à deux formes d'onde

Le décodeur applique une synthèse linéaire par filtres appris aux caractéristiques de chaque source :

$$
\boxed{\hat s_i=\operatorname{Decoder}(M_i\odot W),\quad i\in\{1,2\}.}
$$

Le résultat est **deux signaux audio temporels**. Le nombre de sorties vient de la configuration du modèle entraîné : ici **deux voix**, et non « autant de sources que nécessaire ».

À l'oral, il faut distinguer :

- **Les représentations** $W,D_1,D_2$ : tableaux de coefficients internes au réseau.
- **Les sorties** $\hat s_1,\hat s_2$ : véritables formes d'onde que l'on peut écouter.

## 4.6. Comment le modèle apprend-il à ne pas permuter les voix ? — PIT

Pendant l'apprentissage, l'ordre des sorties n'est **pas identifiable** : la sortie 1 peut correspondre au locuteur 1 ou au locuteur 2.

On compare donc les deux associations possibles, puis on optimise celle qui donne la meilleure qualité globale :

$$
\mathcal L_{\mathrm{PIT}}=\min_{\pi\in S_2}\frac12\sum_{i=1}^{2}\ell\bigl(s_i,\hat s_{\pi(i)}\bigr).
$$

Dans le papier, la perte est fondée sur la **SI-SNR négative**. Le *Permutation Invariant Training* (PIT) évite d'imposer arbitrairement « voix 1 = sortie 1 » pendant l'entraînement.

**À distinguer :** nous n'entraînons **pas** Conv-TasNet dans ce notebook. Nous chargeons un checkpoint préentraîné. Pour l'évaluation, nous appliquons toutefois le même principe d'**appariement optimal** des deux sorties avec les sources de référence.

## 4.7. Quel modèle utilisons-nous concrètement ?

**Checkpoint :** [`JorisCos/ConvTasNet_Libri2Mix_sepclean_8k`](https://huggingface.co/JorisCos/ConvTasNet_Libri2Mix_sepclean_8k)

| Caractéristique | Valeur documentée | Pourquoi c'est important |
|---|---|---|
| Tâche | `sep_clean` | Séparer deux voix propres, sans bruit additif explicitement ciblé |
| Base de préentraînement | Libri2Mix `train-360` | Le réseau a appris des régularités à partir de mélanges vocaux |
| Fréquence attendue | **8 kHz** | Nos signaux doivent être rééchantillonnés |
| Nombre de sources estimées | **2** | Deux sorties vocales |
| Fenêtre de l'encodeur | **16 échantillons** | 2 ms à 8 kHz |
| Pas de l'encodeur | **8 échantillons** | 1 ms à 8 kHz |
| Nombre de filtres latents | **512** | Dimension de la représentation $W$ |
| TCN | **8 blocs × 3 répétitions** | Traitement multi-échelle temporelle |
| Activation des masques | **ReLU** | Les masques ne sont pas contraints à sommer à 1 |
| Résultat officiel reporté | **14,764 dB de SI-SDRi** | Score **sur le test Libri2Mix officiel**, pas nécessairement sur nos mélanges |

**Pourquoi un checkpoint préentraîné ?** Il permet de se concentrer sur le fonctionnement, l'inférence et l'analyse des limites, sans confondre l'étude scientifique avec le coût de réentraînement d'un grand réseau.

## 4.8. Ce que nous allons montrer ensuite

L'explication de l'architecture sera suivie d'une **démonstration réelle sur notre mélange LibriSpeech** :

1. Écoute du mélange $y$.
2. Inférence du checkpoint Conv-TasNet.
3. Écoute des deux sorties $\hat s_1,\hat s_2$.
4. Comparaison avec les deux vraies sources, après appariement des sorties.
5. Affichage des formes d'onde, spectrogrammes et scores SI-SDR / SI-SDRi.

> **Transition vers la partie 5 :** une fois le principe compris, nous chercherons à quantifier la qualité de séparation, sa variabilité selon les mélanges et son coût de calcul.

### Références

- Luo & Mesgarani, 2019 — [article de recherche](https://arxiv.org/abs/1809.07454) ; [version librement consultable avec les figures originales](https://pmc.ncbi.nlm.nih.gov/articles/PMC6726126/).
- Modèle et configuration — [fiche du checkpoint Asteroid](https://huggingface.co/JorisCos/ConvTasNet_Libri2Mix_sepclean_8k).

*Toutes les figures incluses ici sont des schémas explicatifs originaux. Pour les figures exactes de l'article, consulter notamment la figure 1 de la publication ; nos visuels ne prétendent pas les reproduire à l'identique.*
