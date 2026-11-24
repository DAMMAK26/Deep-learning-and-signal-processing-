# Conv-TasNet : performances, robustesse et limites de la séparation monaurale de voix

**Auteurs :** Iyed Dammak · Melek Ben Amor
**Cadre :** Master MVA — ENS Paris-Saclay (2026-2027) · *Traitement du signal et apprentissage profond : applications industrielles* · Enseignant : Thomas Courtat

Étude expérimentale de **Conv-TasNet** (Luo & Mesgarani, 2019) pour séparer deux voix enregistrées par **un seul micro**. Le projet utilise le checkpoint préentraîné Asteroid `JorisCos/ConvTasNet_Libri2Mix_sepclean_8k` et répond à trois questions :

- **Que vaut-il ?**
- **Où casse-t-il** quand on sort des hypothèses d'entraînement ?
- **À quel coût**, comparé à une méthode classique (NMF) ?

---

## Où trouver quoi

| Élément | Chemin | Rôle |
|---|---|---|
| **Rapport final** | [`rapport_final.ipynb`](rapport_final.ipynb) | **Cœur de l'étude** : problème, données, métriques, architecture, validation, limites, complexité, NMF, conclusion. Résultats et écoutes enregistrés dans les sorties. |
| **Soutenance principale** | [`soutenance/principale_detaillee/`](soutenance/principale_detaillee/) | Diaporama détaillé : 55 slides, 126 écoutes. Suit la démarche du rapport partie par partie (question → protocole → résultat → interprétation). |
| **Soutenance secondaire (10 min)** | [`soutenance/secondaire_10min/`](soutenance/secondaire_10min/) | Version condensée pour l'oral : 19 slides chronométrées (≈ 9 min 10 s), notes orales minutées. |
| Notebook de recherche | [`notebooks/notebook_recherche.ipynb`](notebooks/notebook_recherche.ipynb) | Notebook historique des campagnes ; ses sorties sont conservées. |
| Notes d'architecture | [`docs/architecture_conv_tasnet.md`](docs/architecture_conv_tasnet.md) | Explication de Conv-TasNet (encodeur, TCN, masques, PIT). |
| Figures | [`figures/`](figures/) | Schémas pédagogiques de la partie 4. |
| Résultats | [`results/`](results/) | CSV, JSONL et PNG des campagnes (C1–C4, L1–L3, complexité, NMF), relus par le rapport. |
| Données | `scripts/download_data.py` → `data/` | Corpus publics, **non versionnés**. |

Chaque soutenance contient :
- le diaporama `*.html` (autonome et hors ligne) ;
- le notebook exécuté `*.ipynb` ;
- les `notes_orales.md` ;
- les scripts qui la régénèrent.

## Résultats clés

| Expérience | Résultat |
|---|---|
| C1 — 500 mélanges de deux voix (SIR 0 dB) | **SI-SDRi moyenne 14,91 dB**, IC95 [14,66 ; 15,15], 2 échecs / 500 |
| C2 — voix minoritaire (SIR +20 dB) | gain de 20,94 dB **mais** SI-SDR absolue de 0,85 dB : gain ≠ qualité |
| C3 / C4 — voix seule, écho | voix préservée (32,3 dB) mais pas de comptage des sources ; écho fort (α = 0,8) : gain ≈ 0 dB |
| L1 — voix + bruit | débruitage partiel : 4,5–6,0 dB (train) contre 3,1–4,2 dB (bruit blanc) |
| L2 — trois voix, deux sorties | 58,2 % de regroupements « 2+1 », 33,8 % de fragmentations, jamais trois pistes |
| L2.3 — séparation récursive (exploratoire) | 6,66 dB (regroupement automatique) contre 11,00 dB (oracle) : le verrou est le regroupement des fragments |
| L3 — anglais contre français | 14,82 contre 14,60 dB : pas de différence nette (IC contient 0) |
| Complexité | 5,05 M paramètres, ≈ 4,95 GMACs / s audio, RTF 0,397 sur CPU (non causal) |
| NMF aveugle | −1,13 dB contre +17,57 dB pour Conv-TasNet, mais ≈ 5× plus rapide |

**Conclusion :** Conv-TasNet est un excellent séparateur **de deux voix**, mais pas un séparateur universel. Le choix d'une méthode est un compromis qualité ↔ robustesse ↔ complexité.

## Installation

Python 3.10 ou 3.11, CPU suffisant.

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate   ·   Linux/macOS : source .venv/bin/activate
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python scripts/download_data.py --speech --esc50   # LibriSpeech test-clean + ESC-50 → data/
```

Le checkpoint Conv-TasNet et le corpus FLEURS (français) sont téléchargés automatiquement à la première exécution. Il faut une connexion Internet.

## Utilisation

- **Lire l'étude** : ouvrir `rapport_final.ipynb`. Les sorties (figures, tableaux, écoutes) sont enregistrées, donc il n'est pas nécessaire de l'exécuter.
- **Ré-exécuter le rapport** : depuis la **racine du dépôt**, *Run All*. Les campagnes relisent `results/` et seuls les cas manquants sont recalculés. Une campagne complète prend plusieurs heures sur CPU.
- **Présenter** : ouvrir `soutenance/<version>/*.html` dans un navigateur. Raccourcis :
  - `←` / `→` : navigation ;
  - `F` : plein écran ;
  - `S` : vue orateur (notes et minuteur) ;
  - `Échap` : vue d'ensemble.
- **Régénérer une soutenance** : `python soutenance/principale_detaillee/build_presentation.py`, et de même pour `secondaire_10min`.
  - Le script relit les sorties du rapport et les CSV, puis vérifie 25 chiffres clés contre le rapport.
  - `extraire_rapport.py` (extraction des écoutes et figures du rapport) et `generer_ecoutes.py` (quelques écoutes ré-inférées et vérifiées contre les CSV) ne sont à relancer que si `assets/` est supprimé.

## Arborescence

```
├── rapport_final.ipynb          ← cœur de l'étude
├── soutenance/
│   ├── principale_detaillee/    ← soutenance principale (détaillée)
│   └── secondaire_10min/        ← soutenance secondaire (10 min)
├── notebooks/notebook_recherche.ipynb
├── docs/architecture_conv_tasnet.md
├── figures/   results/   scripts/
├── data/      (non versionné)
└── models/    (non versionné)
```

## Remarques
- Les mélanges sont construits à partir de LibriSpeech `test-clean`, **pas** à partir du test officiel Libri2Mix. Les scores sont donc un ordre de grandeur et non une reproduction du benchmark publié (14,76 dB).
- Certains fichiers sont volumineux : diaporamas HTML de 13 à 32 Mo (audio intégré), notebooks de 13 à 30 Mo. Tous restent sous la limite de 100 Mo de GitHub ; [Git LFS](https://git-lfs.com/) est optionnel.

## Références
- Y. Luo, N. Mesgarani, *Conv-TasNet: Surpassing Ideal Time–Frequency Magnitude Masking for Speech Separation*, IEEE/ACM TASLP, 2019 — [arXiv:1809.07454](https://arxiv.org/abs/1809.07454)
- J. Cosentino et al., *LibriMix: An Open-Source Dataset for Generalizable Speech Separation*, 2020 — [arXiv:2005.11262](https://arxiv.org/abs/2005.11262)
- A. van den Oord et al., *WaveNet: A Generative Model for Raw Audio*, 2016 — [arXiv:1609.03499](https://arxiv.org/abs/1609.03499)
- M. Kolbæk et al., *Multitalker Speech Separation with Utterance-Level Permutation Invariant Training*, 2017
- J. Le Roux et al., *SDR — Half-baked or Well Done?*, ICASSP 2019
- Checkpoint : [JorisCos/ConvTasNet_Libri2Mix_sepclean_8k](https://huggingface.co/JorisCos/ConvTasNet_Libri2Mix_sepclean_8k) · Données : [LibriSpeech](https://www.openslr.org/12/), [ESC-50](https://github.com/karolpiczak/ESC-50), [FLEURS](https://huggingface.co/datasets/google/fleurs)
