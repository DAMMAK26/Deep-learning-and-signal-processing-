"""Version DÉTAILLÉE de la soutenance : suit la démarche du rapport final, partie par partie.

Sources : texte (condensé) des cellules Markdown du rapport, figures / tableaux / écoutes extraits
de ses sorties (`extraire_rapport.py`), CSV de `../../results/`, captures d'articles et compléments
(`assets/articles`, `assets/complements`).
Usage : python "soutenance/principale_detaillee/extraire_rapport.py" puis python "soutenance/principale_detaillee/build_presentation.py"
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import nbformat
from nbconvert import SlidesExporter
from nbconvert.preprocessors import ExecutePreprocessor
from traitlets.config import Config

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # racine du dépôt
NAME = "presentation_Conv_TasNet_detaillee"
REPORT = ROOT / "rapport_final.ipynb"
REPORT_MD5 = hashlib.md5(REPORT.read_bytes()).hexdigest()  # le build ne doit pas modifier le rapport

cells, notes_md = [], []


def md(text, slide_type="-"):
    cells.append(nbformat.v4.new_markdown_cell(text.strip(), metadata={"slideshow": {"slide_type": slide_type}}))


def code(src, slide_type="slide"):
    cells.append(nbformat.v4.new_code_cell(src.strip(), metadata={
        "slideshow": {"slide_type": slide_type}, "tags": ["remove_input"], "jupyter": {"source_hidden": True}}))


def S(title_for_notes, src, notes):
    code(src)
    md(notes, "notes")
    notes_md.append((title_for_notes, notes.strip()))


# ============================================================================ en-tête
md("""
# Soutenance détaillée — Conv-TasNet : performances, robustesse et limites

**Iyed Dammak · Melek Ben Amor** — Master MVA, ENS Paris-Saclay

Version **détaillée** du support (≈ 38 slides) : elle suit la démarche du rapport
`../../rapport_final.ipynb`, partie par partie (question → protocole → résultat → interprétation).
Diaporama : `presentation_Conv_TasNet_detaillee.html` (← / → ; `S` : notes ; `F` : plein écran ; `Échap` : vue d'ensemble).
Les cellules de code sont masquées : elles relisent les sorties du rapport (`assets/rapport/`), les CSV (`../../results/`)
et ne relancent aucune campagne. La dernière cellule contrôle les chiffres.
""", "skip")

code(r'''
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import numpy as np, pandas as pd, soundfile as sf
import matplotlib.pyplot as plt
from pres_utils import *
R = ASSETS / "rapport"
C1 = pd.read_csv(P5 / "C1.csv"); C2 = pd.read_csv(P5 / "C2.csv"); C3 = pd.read_csv(P5 / "C3.csv"); C4 = pd.read_csv(P5 / "C4.csv")
L1 = pd.read_csv(P6 / "L1_voice_noise.csv"); L2 = pd.read_csv(P6 / "L2_three_voices.csv"); L3 = pd.read_csv(P6 / "L3_generalization.csv")
L22 = pd.read_csv(P6 / "L2_2_aligned_percentages.csv")
CPU = pd.read_csv(P7 / "7_2_inference_cpu.csv"); PAR = pd.read_csv(P7 / "7_1_parametres.csv"); MACS = pd.read_csv(P7 / "7_1_macs.csv")
NMF = pd.read_csv(P8 / "8_5_comparaison.csv").set_index("methode"); BRUIT = pd.read_csv(P8 / "8_3_bruit_gaussien.csv")
NMFC = pd.read_csv(P8 / "8_4_complexite_3s.csv") if (P8 / "8_4_complexite_3s.csv").exists() else None
COMP = json.loads((A_COMP / "complements.json").read_text(encoding="utf-8"))
def fr(x, d=2):
    return f"{x:.{d}f}".replace(".", ",").replace("-", "−")
def au(c, k, label, value="", color=NAVY):
    return audio_card(R / f"c{c}_aud{k}.wav", label, value, color)
E = ASSETS / "ecoutes"
EIDX = json.loads((E / "index.json").read_text(encoding="utf-8"))
GEN = pd.read_csv(E / "genres.csv")
def ae(name, label, value="", color=NAVY):
    return audio_card(E / name, label, value, color)
def two(left, right, lw="46%", rw="52%"):
    return row(colw(lw, left), colw(rw, right, align="center"))
''', "skip")

# ============================================================================ PARTIE 0
S("Titre", r'''
body = row(colw("56%",
  '<div style="font-size:20px;color:#6B7280">Master MVA — ENS Paris-Saclay · 2026-2027</div>'
  '<div style="font-size:19px;color:#6B7280;margin-top:6px">Traitement du signal et apprentissage profond : applications industrielles<br/>Enseignant : Thomas Courtat</div>'
  '<div style="font-size:28px;font-weight:700;margin-top:16px">Iyed Dammak · Melek Ben Amor</div>',
  '<div style="margin-top:20px">' + take("Étude expérimentale de Conv-TasNet : <b>performances</b>, <b>robustesse</b> et <b>limites</b>, comparées à une approche classique (NMF).") + "</div>"),
  colw("40%", cards([au(12, 2, "▶ Le problème en 3 secondes : un mélange de deux voix")]),
       img(A_ART / "convtasnet_fig1.png", height=300, src="Luo & Mesgarani (2019), Fig. 1"), align="center"))
slide(None, "Séparation monaurale de sources audio<br/>avec Conv-TasNet", body)
''', "Accroche : faire écouter le mélange. « Deux personnes parlent en même temps devant un seul micro : comment les séparer, et jusqu'où un réseau entraîné pour cela tient-il ? »")

S("0 · Contexte et objectifs", r'''
left = text(
  "La <b>séparation monaurale</b> consiste à reconstruire plusieurs signaux à partir d’<b>une seule</b> observation. "
  "Pour la parole, c’est le <i>cocktail party problem</i> : il intervient en télécommunication, en reconnaissance vocale et en aide auditive.",
  "Nous étudions <b>Conv-TasNet</b> (Luo & Mesgarani, 2019), une architecture qui sépare <b>dans le domaine temporel</b> à partir d’une <b>représentation apprise</b>, au lieu d’une STFT fixe.",
  "<b>Objectifs scientifiques</b>",
  "- <b>Comprendre</b> les mécanismes de séparation du modèle ;",
  "- <b>Quantifier</b> et caractériser ses performances ;",
  "- <b>Identifier</b> ses limites et sa capacité de généralisation ;",
  "- <b>Comparer</b> l’approche neuronale à une méthode classique (NMF), en qualité et en complexité.")
plan = tab(["Partie", "Question traitée"], [
  ["1", "Formuler le problème"], ["2", "Construire des données contrôlées"], ["3", "Choisir et valider les métriques"],
  ["4", "Comprendre Conv-TasNet"], ["5", "Valider dans le domaine nominal"], ["6", "Chercher les limites"],
  ["7", "Mesurer le coût"], ["8", "Comparer à la NMF"], ["9", "Conclure : quel compromis ?"]], size=16)
slide(0, "Pourquoi et comment : un modèle neuronal mis à l’épreuve", two(left, plan, "55%", "40%"))
''', "Présenter les 4 objectifs et le fil du plan : on comprend le modèle, on le valide là où il est censé marcher, puis on le pousse hors de ses hypothèses, et on termine par le coût et la comparaison.")

# ============================================================================ PARTIE 1
S("1 · Formulation", r'''
left = text(
  "Deux locuteurs parlent simultanément, <b>un seul microphone</b> enregistre leur superposition. "
  "En supposant un mélange instantané, additif et sans bruit :",
  eq(r"y(t)=s_1(t)+s_2(t)", 28),
  "<b>Difficulté fondamentale</b> : une observation pour deux inconnues. Pour <b>tout</b> signal h(t),",
  eq(r"y=(s_1+h)+(s_2-h)=\tilde s_1+\tilde s_2", 24),
  "Il existe une infinité de décompositions compatibles : c’est un <b>problème inverse sous-déterminé</b>. "
  "Le résoudre exige des <b>connaissances a priori sur les sources</b>.")
v = [sf.read(R / f"c12_aud{k}.wav")[0] for k in (0, 1, 2)]
fig, axes = plt.subplots(3, 1, figsize=(6.4, 4.0), sharex=True)
for ax, s, c, l in zip(axes, v, [BLUE, ORANGE, NAVY], ["$s_1$", "$s_2$", "$y$"]):
    ax.plot(np.arange(len(s)) / 8000, s, color=c, lw=.5); ax.set_yticks([]); ax.spines["left"].set_visible(False)
    ax.set_ylabel(l, rotation=0, fontsize=20, color=c, labelpad=18, va="center")
axes[-1].set_xlabel("Temps (s)")
right = col(fig_html(fig, height=330), cards([au(12, 0, "Voix 1", color=BLUE), au(12, 1, "Voix 2", color=ORANGE), au(12, 2, "Mélange")], cols=3))
slide(1, "Une observation, deux inconnues : un problème sous-déterminé", two(left, right))
''', "Insister sur l'équation avec h : n'importe quelle part peut être transférée d'une voix à l'autre sans changer l'observation. La seule façon de lever l'ambiguïté est un a priori sur ce qu'est une voix — c'est ce que Conv-TasNet apprend.")

S("1 · Objectif et méthode", r'''
left = text(
  "<b>Objectif</b> : estimer les deux sources à partir du mélange,",
  eq(r"y(t)\ \longrightarrow\ (\hat s_1(t),\hat s_2(t))", 24),
  "Une séparation réussie doit :",
  "- <b>préserver</b> le contenu de chaque voix ;",
  "- <b>réduire</b> les interférences de l’autre locuteur ;",
  "- <b>limiter</b> les distorsions introduites par la reconstruction.",
  "<b>Ambiguïté de permutation</b> : l’ordre des sources est indéterminé, (s₁, s₂) ≡ (s₂, s₁). "
  "Il faudra en tenir compte dans l’entraînement <i>et</i> dans l’évaluation.")
right = col(box("Méthode étudiée : Conv-TasNet",
  text("Au lieu d’une représentation temps-fréquence <b>prédéfinie</b>, le modèle opère sur la forme d’onde avec une représentation <b>apprise</b> :",
       "- <b>Encodeur</b> : mélange → représentation latente ;",
       "- <b>Séparateur</b> : un masque par source dans cet espace ;",
       "- <b>Décodeur</b> : reconstruction des signaux.", size=17)),
  eq(r"y\rightarrow\mathrm{Encodeur}\rightarrow\mathrm{S\acute{e}parateur}\rightarrow\mathrm{D\acute{e}codeur}\rightarrow(\hat s_1,\hat s_2)", 19))
slide(1, "Ce qu’on attend d’une bonne séparation… et l’ambiguïté de l’ordre", two(left, right, "50%", "47%"))
''', "Les trois critères (préserver, réduire, limiter) préparent le choix des métriques. L'ambiguïté de permutation reviendra deux fois : PIT pendant l'entraînement, appariement optimal pendant l'évaluation.")

# ============================================================================ PARTIE 2
S("2 · Bases de données", r'''
t = tab(["Base", "Description", "Rôle dans le projet"], [
  ["<b>LibriSpeech</b>", "≈ 1 000 h de livres audio anglais, 16 kHz", "Mélanges de voix, performances nominales"],
  ["<b>LibriMix</b>", "Mélanges multi-locuteurs issus de LibriSpeech", "Référence méthodologique, corpus de préentraînement"],
  ["<b>ESC-50</b>", "2 000 sons de 5 s, 50 classes", "Robustesse au bruit (train)"],
  ["<b>FLEURS</b>", "Parole multilingue, 102 langues", "Généralisation anglais → français"]], size=17)
left = text(
  "<b>Pourquoi des mélanges synthétiques ?</b> Pour évaluer une séparation, il faut disposer des <b>sources originales</b>. "
  "On construit donc les mélanges à partir de signaux connus : les conditions sont contrôlées et chaque estimation peut être comparée à sa référence.",
  "Nous utilisons principalement <code>test-clean</code> de LibriSpeech (40 locuteurs, 2 620 énoncés). "
  "LibriMix sert de référence pour le modèle préentraîné, mais ses mélanges officiels <b>ne sont pas</b> utilisés directement : "
  "nos scores ne sont donc pas une reproduction du benchmark officiel.")
slide(2, "Des mélanges synthétiques pour connaître la vérité terrain", two(left, t, "44%", "54%"))
''', "Justifier le choix : sans références, pas de métrique objective. Prévenir dès maintenant que nos mélanges ne sont pas ceux de Libri2Mix — cela explique plus tard l'écart 14,91 vs 14,76 dB.")

S("2 · Prétraitement et mélanges contrôlés", r'''
left = text(
  "<b>Prétraitement commun</b>, pour rendre les signaux comparables et compatibles avec le checkpoint :",
  "- conversion <b>monaurale</b> ;", "- rééchantillonnage à <b>8 kHz</b> (fréquence attendue par le modèle) ;",
  "- durée fixe de <b>3 s</b> (troncature ou zero-padding) ;", "- <b>normalisation RMS</b>, puis mise à l’échelle commune sans saturation.",
  eq(r"s\in\mathbb{R}^N,\qquad N=f_sT=8000\times 3=24\,000", 20),
  "<b>Mélanges contrôlés</b> : nominal, puis perturbé par un bruit d’amplitude réglable,",
  eq(r"y=s_1+s_2\qquad\qquad y_{\mathrm{noisy}}=s_1+s_2+\beta n", 20),
  "Graines fixées et ordre déterministe : <b>mêmes mélanges et mêmes références</b> pour toutes les méthodes comparées.")
right = col(img(R / "c11_img0.png", height=400, cap="Illustration 2.5 : deux voix LibriSpeech, un bruit de train ESC-50, échelle commune"))
slide(2, "Un protocole unique : 3 s, 8 kHz, puissances maîtrisées", two(left, right, "47%", "51%"))
''', "Le N = 24 000 échantillons fixe la dimension de tous les signaux. Le paramètre β (et plus tard α, SIR, SNR) permet de faire varier UN facteur à la fois — c'est la logique de toute l'étude.")

S("2 · Écouter avant de mesurer", r'''
body = row(colw("45%", cards([au(12, 0, "1 · Voix 1", color=BLUE), au(12, 1, "2 · Voix 2", color=ORANGE), au(12, 2, "3 · Mélange des deux voix"),
                                au(12, 3, "4 · Bruit de train (ESC-50)", color=GREEN), au(12, 4, "5 · Mélange bruité", color=RED)], cols=2), align="center"),
           colw("50%", text(
  "L’écoute donne une <b>première appréciation qualitative</b> du problème : la superposition des deux voix rend chacune difficile à suivre, et le bruit de train masque encore davantage les détails.",
  "Mais l’écoute <b>ne suffit pas</b> à comparer rigoureusement des méthodes : elle est subjective, non reproductible et ne s’agrège pas sur des centaines de mélanges."),
  box("Question qui motive la partie 3", text("Comment <b>quantifier objectivement</b> la qualité de reconstruction d’une source audio ?", size=19), ORANGE)))
slide(2, "L’oreille perçoit la difficulté, mais ne la mesure pas", body)
''', "Faire écouter 1, 3 et 5 (2 s chacun). Transition directe vers les métriques : on a besoin d'un critère objectif, et il faut le choisir avec soin.")

# ============================================================================ PARTIE 3
S("3 · Métriques candidates", r'''
t = tab(["Métrique", "Définition / principe", "Propriété attendue"], [
  ["<b>MSE</b>", "(1/N)‖s − ŝ‖²", "erreur absolue, <b>sensible au gain</b>"],
  ["<b>SNR</b>", "10 log ‖s‖² / ‖s − ŝ‖²", "relative, en dB, <b>sensible au gain</b>"],
  ["<b>Cosinus</b>", "⟨s<sub>c</sub>, ŝ<sub>c</sub>⟩ / ‖s<sub>c</sub>‖‖ŝ<sub>c</sub>‖", "alignement signé, invariant au gain positif"],
  ["<b>SI-SDR</b>", "rapport projection / résidu", "<b>invariante au gain et à la polarité</b>"],
  ["<b>PESQ</b>", "modèle perceptif de la parole", "complément perceptif, plus coûteux"]], size=16)
left = text(
  "<b>Notre démarche</b> : plutôt que d’adopter d’emblée la métrique « standard », nous avons listé les critères possibles, "
  "formulé ce qu’un bon critère <b>devrait</b> vérifier, puis testé ces propriétés sur des signaux contrôlés.",
  "<b>Ce qu’on exige</b> d’un critère de séparation :",
  "- ne <b>pas</b> pénaliser un simple changement de volume (le modèle peut sortir un gain arbitraire) ;",
  "- <b>pénaliser</b> les interférences et distorsions ;", "- avoir des limites connues (perception, signaux nuls).",
  "<b>Contrôle des conditions</b> : pour y = s₁ + αs₂ et y<sub>b</sub> = y + βn, on règle le SIR et le SNR d’entrée ; un gain "
  "g = (‖u‖/‖b‖)·10<sup>−r/20</sup> fixe un rapport cible r dans u + g b.")
slide(3, "Choisir une métrique : on a d’abord listé les candidates", two(left, t, "47%", "51%"))
''', "C'est la démarche scientifique que je veux montrer : hypothèses sur ce qu'un bon critère doit faire, puis vérification expérimentale. MSE et SNR sont naturels mais dépendent du gain ; cosinus et SI-SDR non ; la PESQ apporte la perception.")

S("3 · SI-SDR, SI-SDRi et appariement", r'''
fig, ax = plt.subplots(figsize=(4.8, 3.3))
s = np.array([1.0, 0.0]); sh = np.array([0.82, 0.5]); p = np.dot(sh, s) * s
ax.annotate("", s * 1.15, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color=NAVY)); ax.text(1.0, -0.12, "$s$", fontsize=18, color=NAVY)
ax.annotate("", sh, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color=BLUE)); ax.text(0.55, 0.47, r"$\hat s$", fontsize=18, color=BLUE)
ax.annotate("", p, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=4, color=GREEN)); ax.text(0.3, -0.12, "$p=a^\\star s$", fontsize=16, color=GREEN)
ax.annotate("", sh, p, arrowprops=dict(arrowstyle="-|>", lw=2.5, color=RED)); ax.text(0.85, 0.22, "$e$", fontsize=18, color=RED)
ax.set(xlim=(-.1, 1.3), ylim=(-.2, .6), aspect="equal"); ax.axis("off")
left = col(fig_html(fig, height=230),
  eq(r"a^\star=\frac{\langle\hat s_c,s_c\rangle}{\|s_c\|^2},\quad \mathrm{SI\text{-}SDR}=10\log_{10}\frac{\|p\|^2}{\|e\|^2}", 20),
  eq(r"\mathrm{SI\text{-}SDR}=10\log_{10}\frac{\rho^2}{1-\rho^2}\quad(\rho:\ \mathrm{cosinus})", 19))
right = text(
  "<b>Intuition</b> : on décompose l’estimation en une part <b>alignée</b> avec la référence (p) et un <b>résidu orthogonal</b> (e : distorsions, interférences). "
  "Multiplier ŝ par λ ≠ 0 multiplie les deux énergies par λ² : le rapport ne change pas → <b>invariance au gain</b>.",
  "<b>Lien avec le cosinus</b> : les deux métriques ne sont pas indépendantes ; la SI-SDR donne une lecture en dB, utile quand |ρ| ≈ 1, le cosinus garde la polarité.",
  eq(r"\mathrm{SI\text{-}SDRi}_i=\mathrm{SI\text{-}SDR}(s_i,\hat s_i)-\mathrm{SI\text{-}SDR}(s_i,y)", 19),
  "SI-SDR = <b>qualité</b> de reconstruction ; SI-SDRi = <b>amélioration</b> par rapport au mélange.",
  eq(r"\pi^\star=\arg\max_{\pi\in\mathfrak{S}_K}\ \frac{1}{K}\sum_i\mathrm{SI\text{-}SDR}(s_i,\hat s_{\pi(i)})", 19),
  "Ordre des sorties arbitraire → on retient la permutation qui maximise la SI-SDR moyenne. Convention : NaN pour un signal nul, bornes ±120 dB.", size=17)
slide(3, "La SI-SDR : une projection, un résidu, un rapport en dB", two(left, right, "44%", "54%"))
''', "Pointer le dessin : p est la bonne voix, e est l'erreur. Le lien avec le cosinus est une identité (orthogonalité). Distinguer SI-SDR (qualité) et SI-SDRi (gain) : cette distinction sera cruciale en partie 5 pour la voix minoritaire.")

S("3 · Test A : gain et polarité", r'''
t = tab(["Signal testé", "MSE", "SNR (dB)", "Cosinus", "SI-SDR (dB)"], [
  ["x = s + 0,2 v", "2,38·10⁻⁴", "13,98", "0,981", "13,99"],
  ["0,5 · x (gain)", "1,55·10⁻³", "<b style='color:#DC2626'>5,86</b>", "0,981", "<b style='color:#10B981'>13,99</b>"],
  ["−x (polarité)", "2,41·10⁻²", "<b style='color:#DC2626'>−6,07</b>", "−0,981", "<b style='color:#10B981'>13,99</b>"],
  ["s + 0,6 v (interférence forte)", "2,14·10⁻³", "4,44", "0,858", "<b>4,46</b>"]], size=17)
left = col(steps(1), text(
  "<b>Hypothèse</b> : modifier le gain d’une estimation ne devrait <b>pas</b> changer son score de séparation si sa forme d’onde est identique.",
  "<b>Protocole</b> : x = s + 0,2v avec RMS(v) = RMS(s). On compare x, 0,5x, −x, puis s + 0,6v. "
  "Ce dernier cas vérifie que l’invariance au gain <b>n’est pas</b> une invariance aux interférences."))
right = col(t, box("Observation", text("La SI-SDR reste à <b>13,99 dB</b> après changement de gain ou de polarité, alors que le SNR chute à 5,86 dB (×0,5) "
  "et devient négatif (−x). Quand l’interférence augmente, la SI-SDR tombe à <b>4,46 dB</b> : elle sépare la distorsion de forme d’onde d’un simple changement d’amplitude.", size=17), GREEN))
slide(3, "Test A — la SI-SDR ignore le volume, pas les interférences", two(left, right, "38%", "60%"))
''', "Lire le tableau colonne par colonne : MSE et SNR bougent avec le gain (rouge) alors que rien n'a changé dans le contenu ; la SI-SDR (vert) reste fixe, et ne baisse qu'avec l'interférence réelle. Valeurs : sorties enregistrées du rapport.")

S("3 · Tests B et C", r'''
left = col(steps(2), text(
  "<b>B — Niveau d’interférence.</b> Hypothèse : les scores doivent s’améliorer quand la perturbation diminue. "
  "x = s + g b pour trois perturbations (bruit blanc, train, seconde voix), rapport cible r de −5 à 30 dB.", size=17),
  img(R / "c22_img0.png", width=600, cap="Les trois courbes se superposent : à puissance fixée, MSE = P(s)·10^(−r/10) et SNR = r par construction."),
  text("<b>C — Nature de l’interférence.</b> Deux signaux de scores voisins sont-ils perceptivement équivalents ? PESQ et écoute à 5 dB.", size=17))
right = col(img(R / "c25_img0.png", width=560),
  tab(["Perturbation à 5 dB", "SI-SDR (dB)", "PESQ"], [["Bruit blanc", "4,97", "1,46"], ["Train ESC-50", "4,99", "2,73"], ["Deuxième voix", "5,02", "2,32"]], size=16),
  cards([au(25, 1, "Bruit blanc · 5 dB", color=RED), au(25, 2, "Train · 5 dB", color=GREEN), au(25, 3, "2e voix · 5 dB", color=ORANGE)], cols=3))
slide(3, "Tests B et C — même SI-SDR ≠ même qualité perçue", two(left, right, "50%", "48%"))
''', "B confirme la sensibilité monotone de toutes les métriques. C est la limite : à SI-SDR ≈ 5 dB, la PESQ va de 1,46 (bruit blanc) à 2,73 (train). Faire écouter bruit blanc vs train : la différence perceptive est évidente. D'où : SI-SDR comme critère principal, PESQ et écoute comme compléments.")

S("3 · Synthèse et choix", r'''
t = tab(["Observation expérimentale", "Conséquence pour notre choix"], [
  ["MSE et SNR sensibles au gain", "utiles pour diagnostiquer l’amplitude, <b>pas</b> critères principaux"],
  ["SI-SDR invariante au gain, sensible aux interférences", "<b>critère principal</b> de fidélité"],
  ["Cosinus et SI-SDR mathématiquement liés", "cosinus redondant pour le classement ; SI-SDR lisible en dB"],
  ["PESQ différente à SI-SDR comparable", "complément <b>perceptif</b>, avec l’écoute"]], size=17)
body = col(t, box("Choix final", text(
  "Nous retenons la <b>SI-SDR</b> pour évaluer chaque source reconstruite et la <b>SI-SDRi</b> pour mesurer l’amélioration par rapport au mélange, "
  "<b>après association optimale</b> des sorties. Les erreurs de gain et les sorties silencieuses sont analysées séparément si nécessaire.", size=19), GREEN),
  box("Limite assumée", text("Ce benchmark porte sur quelques signaux contrôlés : il valide les propriétés recherchées, sans démontrer une supériorité perceptive universelle de la SI-SDR. "
  "Ce n’est pas une évaluation de Conv-TasNet.", size=17), ORANGE))
slide(3, "Décision : SI-SDR + SI-SDRi, avec la PESQ et l’écoute en complément", row(body))
''', "Conclure la partie 3 en une phrase : on a choisi la SI-SDR parce qu'on a vérifié qu'elle fait ce qu'on attend, pas par convention. Et on connaît sa limite perceptive.")

# ============================================================================ PARTIE 4
S("4.1 · Idée générale", r'''
left = text(
  "Les méthodes classiques appliquent une <b>STFT</b> puis estiment des masques dans le plan temps-fréquence. "
  "Conv-TasNet <b>apprend</b> directement une représentation du signal temporel, puis y applique un masque par voix.",
  "<b>Lecture du schéma</b>, de gauche à droite :",
  "- mélange observé y = s₁ + s₂, un seul canal ;",
  "- <b>encodeur</b> : filtres appris → coefficients latents W ;",
  "- <b>séparateur TCN</b> : exploite le contexte temporel, prédit M₁ et M₂ ;",
  "- <b>masquage</b> : D<sub>i</sub> = M<sub>i</sub> ⊙ W ;",
  "- <b>décodeur</b> : D₁, D₂ → deux formes d’onde ŝ₁, ŝ₂.",
  "<b>À retenir</b> : le réseau ne prédit pas les formes d’onde « d’un seul coup » ; il masque une représentation apprise. "
  "Principe analogue au masquage spectral, mais les axes n’ont pas nécessairement le sens de fréquences de Fourier.", size=17)
right = col(img(ROOT / "figures" / "01_vue_ensemble.png", width=620, cap="Notre schéma pédagogique"),
            img(A_ART / "convtasnet_fig1.png", height=300, src="Schéma original : Luo & Mesgarani (2019), Fig. 1"))
slide(4, "4.1 — Séparer sans STFT fixe : masquer une représentation apprise", two(left, right, "44%", "54%"))
''', "Mettre en parallèle notre schéma et la figure originale. L'idée clé : on garde la logique du masquage, mais la 'transformée' est apprise.")

S("4.2 · Encodeur", r'''
left = col(img(ROOT / "figures" / "02_encodeur.png", width=560),
  eq(r"W=\mathrm{Conv1D}_U(y)\ \ (\mathrm{article\ :}\ \mathrm{ReLU}),\quad W\in\mathbb{R}^{N\times K}", 19),
  text("N : nombre de filtres (canaux latents) · K : positions temporelles · U : filtres <b>appris</b>, pas une base fréquentielle fixée.", size=16))
right = col(text(
  "Le mélange est découpé en <b>fenêtres qui se chevauchent</b>, auxquelles on applique un banc de filtres appris par convolution 1D. "
  "La matrice obtenue contient l’activation de chaque filtre au cours du temps : <b>ce n’est pas un spectrogramme STFT</b>.",
  "Notre checkpoint : <b>512 filtres</b>, noyau de <b>16 échantillons (2 ms)</b>, pas de <b>8 (1 ms)</b> à 8 kHz.", size=17),
  img(A_COMP / "filtres_encodeur.png", width=600, cap=f"Filtres réels du checkpoint : {fr(COMP['filtres_pct_sous_1khz'], 0)} % ont leur pic sous 1 kHz ; une STFT de 2 ms n’aurait que 9 fréquences"),
  '<span class="warn">Vérifié dans la configuration : encoder_activation = None → encodeur linéaire (≠ ReLU de l’article)</span>')
slide(4, "4.2 — L’encodeur apprend un banc de filtres, dense dans les graves", two(left, right, "44%", "54%"))
''', "Le schéma explique le découpage en fenêtres ; la figure de droite montre les VRAIS filtres de notre checkpoint (calculés pour cette présentation) : ils redécouvrent une analyse fréquentielle, très fine sous 1 kHz. Signaler honnêtement l'absence de ReLU dans notre checkpoint (le rapport écrit ReLU).")

S("4.3 · Séparateur TCN", r'''
left = text(
  "Le séparateur doit décider <b>quelles activations appartiennent à quelle voix</b>. Un instant isolé ne suffit pas : l’identité d’un locuteur se lit dans l’évolution des caractéristiques <b>sur plusieurs instants</b>.",
  "Conv-TasNet utilise un <b>Temporal Convolutional Network</b> : une pile de blocs convolutifs 1D. Dans chaque bloc :",
  "- <b>chemin résiduel</b> (orange) : transporte les caractéristiques au bloc suivant et facilite l’optimisation ;",
  "- <b>connexion de saut</b> (verte) : chaque bloc contribue à l’agrégation finale qui sert aux masques ;",
  "- <b>convolutions 1×1</b> : mélange entre canaux ;",
  "- <b>convolution dilatée</b> <i>depthwise separable</i> : contexte temporel à coût réduit ;",
  "- <b>normalisation + PReLU</b> : stabilité et non-linéarité.",
  "Checkpoint : <b>8 blocs × 3 répétitions</b> = 24 blocs.", size=17)
right = col(img(ROOT / "figures" / "04_tcn_connexions.png", width=640, cap="Flèches pédagogiques : le schéma isole les deux types de liaisons"))
slide(4, "4.3 — Le TCN : décider « qui parle » demande du contexte", two(left, right, "46%", "52%"))
''', "Expliquer pourquoi un TCN : il faut du contexte pour suivre une voix. Résiduel = optimisation profonde ; skip = chaque bloc contribue aux masques.")

S("4.3 · Dilatations", r'''
rf = COMP["tcn"]["champ_receptif_ms"]
left = col(img(ROOT / "figures" / "03_dilatations.png", width=560),
           img(A_ART / "wavenet_fig3_dilatations.png", width=520, src="Origine de l’idée : WaveNet (van den Oord et al., 2016), Fig. 3"))
right = col(text(
  "Avec un noyau de taille P = 3, une convolution de dilatation d consulte t−d, t, t+d. Plus d est grand, plus on regarde loin, "
  "<b>sans ajouter de coefficients</b>. En empilant d = 1, 2, 4, 8, … le <b>champ réceptif</b> croît exponentiellement.", size=17),
  img(A_COMP / "champ_receptif.png", height=270),
  text(f"Calculé depuis la configuration du checkpoint : <b>{fr(rf / 1000)} s</b> de contexte, identique à la configuration optimale de l’article (Table II). "
       "Cela ne garantit pas à lui seul une meilleure séparation : l’effet se mesure expérimentalement.", size=16))
slide(4, "4.3 — Les dilatations : 1,5 s de contexte avec des noyaux de taille 3", two(left, right, "47%", "51%"))
''', "Montrer la pile WaveNet, puis notre courbe : ×31 de contexte à coût égal. 1,5 s ≈ plusieurs syllabes, assez pour suivre un timbre. Garder ce chiffre en tête : non causal → limite pour le streaming (partie 7).")

S("4.4–4.5 · Masques et décodeur", r'''
left = col(text(
  "Le TCN produit un masque par source et par canal latent, puis le décodeur synthétise chaque voix par des filtres appris :", size=17),
  eq(r"M_1,M_2=\mathrm{Separator}(W),\quad D_i=M_i\odot W,\quad \hat s_i=\mathrm{Decoder}(D_i)", 19),
  img(ROOT / "figures" / "05_masques.png", width=560, cap="Cartes synthétiques, purement illustratives"),
  text("À distinguer : les <b>représentations</b> W, D₁, D₂ (internes) et les <b>sorties</b> ŝ₁, ŝ₂ (formes d’onde audibles). "
       "Le nombre de sorties est fixé par l’entraînement : <b>deux</b>, pas « autant que nécessaire ».", size=16))
right = col(img(A_COMP / "masques_reels.png", width=620, cap="Mêmes quantités, calculées sur le checkpoint réel (cas médian p0191)"),
  box("Masques ReLU : pas de partage strict", text(
  f"Dans notre checkpoint, l’activation des masques est ReLU : rien n’impose 0 ≤ M ≤ 1 ni M₁ + M₂ = 1. Sur cet exemple, les masques atteignent "
  f"<b>{COMP['masques']['M_max']:.0f}</b>. Cela explique les <b>sorties à très fort gain</b> observées dans le rapport ; la SI-SDR, invariante au gain, n’est pas affectée.", size=16), ORANGE))
slide(4, "4.4–4.5 — Deux masques sur une même représentation, puis deux décodages", two(left, right, "47%", "51%"))
''', "Comparer la figure pédagogique (synthétique) et les vraies cartes : les zones actives alternent entre voix 1 et voix 2. Point technique : masques non bornés → gain des sorties ≈ 2·10⁴ (vu en partie 5 et 6), sans effet sur la SI-SDR.")

S("4.6–4.7 · PIT et checkpoint", r'''
left = col(text(
  "<b>Pendant l’apprentissage</b>, l’ordre des sorties n’est pas identifiable. Le <b>Permutation Invariant Training</b> compare les deux associations et optimise la meilleure :", size=17),
  eq(r"\mathcal{L}_{\mathrm{PIT}}=\min_{\pi\in S_2}\ \frac{1}{2}\sum_{i=1}^{2}\ell(s_i,\hat s_{\pi(i)}),\quad \ell=-\mathrm{SI\text{-}SNR}", 19),
  text("Nous <b>n’entraînons pas</b> Conv-TasNet : nous chargeons un checkpoint préentraîné, ce qui permet de se concentrer sur le fonctionnement, l’inférence et les limites. "
       "Pour l’évaluation, on applique le même principe d’<b>appariement optimal</b>.", size=17),
  hypotheses_html(title="Ce que l’entraînement suppose", size=17))
t = tab(["Caractéristique", "Valeur", "Pourquoi c’est important"], [
  ["Tâche", "sep_clean", "deux voix propres, pas de bruit ciblé"], ["Préentraînement", "Libri2Mix train-360", "régularités apprises sur des mélanges vocaux"],
  ["Fréquence", "8 kHz", "nos signaux sont rééchantillonnés"], ["Sources estimées", "2", "deux sorties fixes"],
  ["Encodeur", "16 éch. / pas 8 / 512 filtres", "2 ms, 1 ms, dimension de W"], ["TCN", "8 blocs × 3", "multi-échelle temporelle"],
  ["Masques", "ReLU", "pas de somme à 1"], ["Paramètres", f"{PAR.parametres.sum():,}".replace(",", " "), "taille du modèle"],
  ["Score officiel", "14,764 dB SI-SDRi", "test Libri2Mix, pas nos mélanges"]], size=15)
slide(4, "4.6–4.7 — Un spécialiste préentraîné : 2 voix propres, ordre libre", two(left, t, "46%", "52%"))
''', "PIT : on ne force pas 'voix 1 = sortie 1'. Le tableau du checkpoint donne les hypothèses d'entraînement : la carte de gauche sera notre fil rouge de la partie 6.")

S("4.8 · Mise en pratique", r'''
left = col(steps(2), text(
  "<b>Objectif</b> : vérifier concrètement le passage y ∈ ℝ<sup>1×N</sup> → Ŝ ∈ ℝ<sup>1×2×N</sup>, sur les deux voix de la partie 2, sans réentraînement.", size=17),
  tab(["Caractéristique", "Valeur"], [["Entrée", "(1, 24 000)"], ["Sortie", "(1, 2, 24 000)"], ["Paramètres", "5 050 545"], ["Inférence CPU", "≈ 1 s pour 3 s"]], size=15),
  tab(["Source", "SI-SDR avant", "SI-SDR après", "SI-SDRi", "RMS sortie/réf."], [["Voix 1", "0,04", "14,38", "<b>14,34</b>", "22 554"], ["Voix 2", "0,04", "14,38", "<b>14,34</b>", "21 126"]], size=15),
  audio_grid([("Entrée", [au(43, 0, "mélange")]), ("Voix 1", [au(43, 1, "référence", color=NAVY), au(43, 2, "estimation", color=BLUE)]), ("Voix 2", [au(43, 3, "référence", color=NAVY), au(43, 4, "estimation", color=ORANGE)])]))
right = col(img(R / "c45_img0.png", width=600, cap="Spectrogrammes : référence, estimation (gain ajusté pour l’affichage uniquement) et résidu"),
  text("Les structures vocales sont retrouvées aux bons instants et aux bonnes fréquences ; le résidu localise les erreurs restantes. "
       "Le rapport RMS ≈ 2·10⁴ confirme l’anomalie de gain des sorties, sans effet sur la SI-SDR.", size=16))
slide(4, "4.8 — En pratique : +14,3 dB sur notre premier exemple", two(left, right, "47%", "51%"))
''', "Écouter mélange puis les deux estimations. Lire le tableau : SI-SDR passe de ~0 à 14,4 dB. Transition : un seul exemple ne caractérise pas un modèle → partie 5, 500 mélanges.")

# ============================================================================ PARTIE 5
S("5 · Plan et protocole commun", r'''
left = text(
  "<b>Objectif</b> : valider le comportement dans le <b>domaine nominal</b> (deux voix propres). Trois questions :",
  "- le modèle fonctionne-t-il de manière <b>régulière</b> sur un grand nombre de mélanges ?",
  "- comment ses performances varient-elles quand une voix devient <b>minoritaire</b> ?",
  "- que nous apprennent les <b>bons et mauvais exemples</b> ?",
  "<b>Protocole</b> : paires de locuteurs distincts de test-clean, 3 s, 8 kHz, voix centrées et normalisées ; α = 10<sup>−r/20</sup> fixe le SIR r ; "
  "le pic du mélange est ramené à 0,7 (même gain g pour mélange et références).",
  "- <b>C1</b> : 500 paires à SIR = 0 dB ;", "- <b>C2</b> : mêmes paires, 7 SIR de −10 à 20 dB (3 500 conditions) ;",
  "- <b>C5</b> : cas extrêmes et médian, écoutés (2 sorties à chaque fois).",
  "<b>Reproductibilité</b> : graine 2026, CSV/JSONL relus en priorité ; les écoutes de cette présentation sont ré-inférées et "
  "<b>vérifiées contre les CSV</b> (écart < 0,1 dB).", size=17)
right = col(eq(r"u_i=\frac{s_i-\bar s_i}{\mathrm{RMS}(s_i-\bar s_i)},\quad g=\frac{0.7}{\|u_1+\alpha u_2\|_\infty},\quad y=g u_1+g\alpha u_2", 19),
  img(R / "c53_img0.png", width=560),
  box("Démarche", text("Performance globale → sensibilité aux conditions → analyse des échecs. Question → protocole → résultats → interprétation.", size=16)))
slide(5, "5 — Valider dans le domaine nominal, avec un protocole commun", two(left, right, "50%", "48%"))
''', "Présenter les trois questions et le protocole commun : seul le facteur étudié change. Les mêmes 500 paires servent partout → comparaisons appariées.")

S("5.2 · C1 performances nominales", r'''
d = C1.sdri.to_numpy(); rng = np.random.default_rng(2026)
lo, hi = np.percentile(rng.choice(d, size=(1000, len(d)), replace=True).mean(axis=1), [2.5, 97.5])
t = tab(["Statistique", "Valeur"], [["Paires", "500"], ["Moyenne", f"<b>{fr(d.mean())} dB</b>"], ["Médiane", f"{fr(np.median(d))} dB"],
  ["Écart-type", f"{fr(d.std(ddof=1))} dB"], ["Q1 / Q3", f"{fr(np.quantile(d, .25))} / {fr(np.quantile(d, .75))} dB"],
  ["Min / Max", f"{fr(d.min())} / {fr(d.max())} dB"], ["IC bootstrap 95 %", f"[{fr(lo)} ; {fr(hi)}] dB"], ["Sans amélioration", f"{(d <= 0).sum()} / 500"]], size=16)
left = col(steps(2), text("<b>Hypothèse</b> : amélioration généralement positive, mais variable selon les paires. "
  "Par mélange : SI-SDRi moyenne des deux voix après permutation optimale ; bootstrap de la moyenne (1 000 tirages).", size=17), t)
right = col(img(R / "c56_img0.png", width=640),
  box("Interprétation", text("Gain élevé et régulier : la moitié des mélanges entre 13,9 et 16,6 dB, seulement 2 échecs sur 500. "
  "14,91 dB est cohérent avec les 14,76 dB annoncés pour Libri2Mix, sans être une reproduction (mélanges différents). "
  "L’IC décrit le rééchantillonnage des <b>mélanges</b>, pas la généralisation à de nouveaux locuteurs.", size=16), GREEN))
slide(5, f"5.2 — C1 : {fr(d.mean())} dB de gain moyen sur 500 mélanges", two(left, right, "38%", "60%"))
''', "Chiffres clés : moyenne 14,91, IC [14,66 ; 15,15], 2/500 échecs. Préciser la portée du bootstrap (mélanges, pas locuteurs).")

S("5.2 · C1 intuition : qu’est-ce qui rend une paire difficile ?", r'''
c = C1.merge(GEN, on="pair_id")
q = pd.qcut(c.ecart_f0, 4); m = c.groupby(q, observed=True).sdri.agg(["mean", "count"])
fig, axes = plt.subplots(1, 2, figsize=(11, 4.0))
ax = axes[0]
bp = ax.boxplot([c[c.type == "même genre"].sdri, c[c.type == "genres mixtes"].sdri], tick_labels=["même genre", "genres mixtes"], patch_artist=True, widths=.5)
for b_, col_ in zip(bp["boxes"], [ORANGE, BLUE]): b_.set_facecolor(col_); b_.set_alpha(.5)
for k, t_ in enumerate(["même genre", "genres mixtes"], 1):
    v = c[c.type == t_].sdri; ax.text(k, 22.5, f"{fr(v.mean())} dB\n(n = {len(v)})", ha="center", fontsize=12, fontweight="bold")
ax.set(ylabel="SI-SDRi (dB)", ylim=(-3, 25), title="Genre estimé par la F0 médiane")
ax = axes[1]
labs = [f"{int(i.left) if i.left > 0 else 0}–{int(i.right)} Hz" for i in m.index]
ax.bar(labs, m["mean"], color=[ORANGE, "#FDBA74", "#93C5FD", BLUE])
for k, v in enumerate(m["mean"]): ax.text(k, v + .05, fr(v), ha="center", fontsize=12, fontweight="bold")
ax.set(ylim=(14, 15.5), ylabel="SI-SDRi moyenne (dB)", xlabel="écart de F0 entre les deux voix (quartiles)", title="Plus les hauteurs diffèrent, mieux on sépare")
fig.tight_layout()
rho = c[["sdri", "ecart_f0"]].corr(method="spearman").iloc[0, 1]
left = col(steps(3), text(
  "<b>Expérience complémentaire (exploratoire)</b> : pour les 1 000 voix de C1, on estime la <b>fréquence fondamentale</b> médiane (autocorrélation) "
  "et un genre (F0 < 165 Hz → H). On croise avec la SI-SDRi déjà mesurée — <b>aucune nouvelle séparation</b>.",
  f"- paires de genres mixtes : <b>+{fr(c[c.type == 'genres mixtes'].sdri.mean() - c[c.type == 'même genre'].sdri.mean())} dB</b> en moyenne ;",
  f"- corrélation de Spearman SI-SDRi / écart de F0 : <b>ρ = {fr(rho)}</b> (faible mais positive) ;",
  "- les deux échecs (≤ 0 dB) ne s’expliquent pas par la seule F0.", size=17),
  box("Intuition", text("Deux voix de hauteurs proches occupent les <b>mêmes zones du banc de filtres</b> (65 % des filtres sous 1 kHz) : les masques ont moins d’indices pour les distinguer. "
  "L’effet est réel mais modeste : le timbre et le contenu comptent aussi.", size=16), PURPLE),
  '<span class="warn">Genre estimé par un détecteur de F0 simple, pas par les métadonnées LibriSpeech</span>')
slide(5, "5.2 — Intuition : des voix de hauteurs proches sont plus difficiles à séparer", two(left, fig_html(fig, width=660), "40%", "58%"))
''', "Nouvelle analyse, faite pour la présentation à partir des scores existants : on n'a rien re-séparé, on a seulement estimé la F0 de chaque voix. Résultat : +0,7 dB pour les paires mixtes et une tendance monotone avec l'écart de F0. Rester prudent : estimation de genre approximative, effet modeste.")

S("5.3 · C2 déséquilibre", r'''
agg = C2.groupby("sir_db")[["sisdr1", "sisdr2", "sdri1", "sdri2", "sdri"]].mean()
rows = [[f"{int(s)}", fr(10 ** (-s / 20)), fr(r.sisdr1), fr(r.sisdr2), fr(r.sdri1), fr(r.sdri2), fr(r.sdri)] for s, r in agg.iterrows()]
t = tab(["SIR", "α", "SI-SDR 1", "SI-SDR 2", "SI-SDRi 1", "SI-SDRi 2", "Moy."], rows, highlight=6, size=15)
left = col(steps(1), text("<b>Question</b> : Conv-TasNet reconstruit-il encore une voix <b>minoritaire</b> ? Mêmes 500 paires, seul le SIR varie (SIR > 0 favorise la voix 1). "
  "<b>Hypothèse</b> : la qualité absolue de la voix faible baisse, mais sa SI-SDRi peut augmenter car le mélange de départ est lui-même très mauvais pour elle.", size=17), t)
right = col(img(R / "c58_img0.png", width=600),
  box("Interprétation", text(f"À +20 dB, la voix 2 gagne <b>{fr(agg.sdri2[20])} dB</b>… mais sa SI-SDR absolue n’est que de <b>{fr(agg.sisdr2[20])} dB</b> : très améliorée, toujours mal reconstruite. "
  "Le gain moyen reste stable jusqu’à ±5 dB puis décroît.", size=16), RED))
slide(5, "5.3 — C2 : une voix minoritaire est très améliorée… mais mal reconstruite", two(left, right, "47%", "51%"))
''', "C'est un résultat important : l'hypothèse est confirmée. Lire la ligne +20 dB du tableau.")

S("5.3 · C2 intuition et écoutes", r'''
agg = C2.groupby("sir_db")[["baseline2", "sisdr2", "sdri2"]].mean()
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.plot(agg.index, agg.baseline2, "o--", color=GREY, lw=2, label="SI-SDR du mélange (avant)")
ax.plot(agg.index, agg.sisdr2, "s-", color=RED, lw=2.5, label="SI-SDR de la sortie (après)")
ax.fill_between(agg.index, agg.baseline2, agg.sisdr2, color=GREEN, alpha=.15)
for s in (0, 20):
    ax.annotate("", (s, agg.sisdr2[s]), (s, agg.baseline2[s]), arrowprops=dict(arrowstyle="<->", color=GREEN, lw=2))
    ax.text(s + .6, (agg.sisdr2[s] + agg.baseline2[s]) / 2, f"SI-SDRi\n{fr(agg.sdri2[s], 1)} dB", color=GREEN, fontsize=11, fontweight="bold")
ax.set(xlabel="SIR (dB) — la voix 2 s’affaiblit →", ylabel="dB, voix 2", title="Le gain = la distance entre deux courbes qui chutent")
ax.legend(fontsize=11, loc="lower left"); ax.grid(alpha=.2)
def lab(sir, k):
    m = EIDX.get(f"c2_sir{sir:+d}_sortie{k}.wav", {}); return f"{fr(m.get('sisdr', np.nan), 1)} dB"
rows = [(f"SIR {s:+d}", [ae(f"c2_sir{s:+d}_melange.wav", "mélange"), ae(f"c2_sir{s:+d}_sortie1.wav", "sortie 1 (voix 1)", lab(s, 1), BLUE),
                          ae(f"c2_sir{s:+d}_sortie2.wav", "sortie 2 (voix 2)", lab(s, 2), ORANGE)]) for s in (-10, 0, 10, 20)]
left = col(fig_html(fig, height=330), box("Intuition", text(
  "Pour la voix faible, le mélange a une SI-SDR ≈ −SIR : le point de départ s’effondre plus vite que la sortie. "
  "D’où <b>SI-SDRi ≈ SI-SDR(sortie) + SIR</b> : un gain énorme peut coexister avec une sortie inexploitable.", size=16), PURPLE))
right = col(audio_grid(rows), text("Paire médiane p0191, ré-inférée à chaque SIR (scores identiques aux CSV). Écouter la sortie 2 à +20 dB : la voix est reconnaissable mais très dégradée.", size=14))
slide(5, "5.3 — Intuition : le gain mesure la distance au mélange, pas la qualité", two(left, right, "48%", "50%"))
''', "Montrer la figure : l'écart vert est le gain ; il grandit alors que la qualité absolue (rouge) chute. Faire écouter la même paire à 0 puis +20 dB : la sortie 2 devient mauvaise.")

for _case, _k0, _img, _title, _color, _msg in [
    ("réussite p0490 (21,38 dB)", 0, 1, "5.4 — Cas de réussite : deux voix quasi parfaitement séparées", "GREEN",
     "Le meilleur mélange : les résidus sont très faibles sur toute la bande ; les deux estimations sont presque indiscernables des références."),
    ("médian p0191 (15,19 dB)", 5, 3, "5.4 — Cas médian : ce que donne « habituellement » le modèle", "BLUE",
     "Cas représentatif : les structures harmoniques sont retrouvées ; le résidu se concentre sur les attaques et les zones de recouvrement."),
    ("difficile p0147 (−1,79 dB)", 10, 5, "5.4 — Cas difficile : les sorties gardent l’autre voix", "RED",
     "Les résidus contiennent des harmoniques de l’autre locuteur : la séparation échoue sur ce mélange, sans cause générale établie (permutation locale, timbres proches ?).")]:
    S(f"5.4 · C5 {_case}", r'''
k0, ii = __K0__, __IMG__
grid = audio_grid([("Voix 1", [au(60, k0 + 1, "référence 1", color=NAVY), au(60, k0 + 2, "estimation 1", color=BLUE)]),
                   ("Voix 2", [au(60, k0 + 3, "référence 2", color=NAVY), au(60, k0 + 4, "estimation 2", color=ORANGE)]),
                   ("Entrée", [au(60, k0, "mélange")])], small=False)
left = col(text("<b>C5</b> : minimum, médiane et maximum des 500 SI-SDRi — exemples choisis <b>par la distribution</b>, pas pour être beaux. "
                "Mélange reconstruit exactement, scores recalculés identiques aux CSV.", size=16), grid,
           box("Lecture", text("__MSG__", size=16), __COL__))
slide(5, "__TITLE__", two(left, img(R / f"c60_img{ii}.png", width=660, cap="Références, estimations (gain ajusté pour l’affichage) et résidus"), "42%", "56%"))
'''.replace("__K0__", str(_k0)).replace("__IMG__", str(_img)).replace("__TITLE__", _title).replace("__MSG__", _msg).replace("__COL__", _color),
      f"Faire écouter mélange, puis estimation 1 et estimation 2. {_msg}")

S("5.5 · Synthèse partie 5", r'''
d = C1.sdri.to_numpy(); agg = C2.groupby("sir_db")[["sisdr2", "sdri2"]].mean()
body = col(
  tab(["Question", "Réponse mesurée"], [
    ["Le modèle est-il régulier ?", f"oui : {fr(d.mean())} dB en moyenne, écart-type {fr(d.std(ddof=1))} dB, 2 échecs / 500"],
    ["Qu’est-ce qui rend une paire difficile ?", "en partie des hauteurs de voix proches (+0,7 dB pour les paires mixtes, exploratoire)"],
    ["Et une voix minoritaire ?", f"gain élevé ({fr(agg.sdri2[20])} dB) mais qualité absolue faible ({fr(agg.sisdr2[20])} dB) à +20 dB"],
    ["Que montrent les exemples ?", f"de {fr(d.min())} à {fr(d.max())} dB : la moyenne seule ne décrit pas la fiabilité par mélange"]], size=18),
  box("Portée", text("Un checkpoint, des extraits de 3 s et LibriSpeech test-clean, et non le benchmark Libri2Mix officiel. "
  "Ces résultats motivent l’étude des situations <b>hors des hypothèses nominales</b> : voix seule, écho, bruit, trois locuteurs, changement de langue.", size=19), ORANGE))
slide(5, "5.5 — Dans son domaine, Conv-TasNet est efficace et régulier", row(body))
''', "Transition vers la partie 6 : maintenant qu'on sait que le modèle marche dans son domaine, on casse ses hypothèses une à une.")

# ============================================================================ PARTIE 6
S("6 · Plan des limites", r'''
t = tab(["Section", "Hypothèse modifiée", "Expérience"], [
  ["6.2", "deux voix <b>indépendantes</b>", "C3 : une voix seule · C4 : voix + écho"],
  ["6.3", "deux sources <b>vocales</b>", "L1 : voix + bruit (train, gaussien)"],
  ["6.4", "deux sorties pour <b>deux</b> sources", "L2 : trois voix, projection linéaire, séparation récursive"],
  ["6.5", "domaine <b>LibriSpeech anglais</b>", "L3 : FLEURS français"]], size=17)
left = col(t, text(
  "<b>Démarche commune</b> :",
  "- beaucoup de mélanges, échantillonnage reproductible : les écoutes <b>illustrent</b>, les statistiques <b>démontrent</b> ;",
  "- même checkpoint, 3 s, 8 kHz : <b>un seul facteur</b> modifié à la fois ;",
  "- métrique adaptée : SI-SDR/SI-SDRi si les références sont non nulles ; corrélations, projections et regroupements pour trois sources ;",
  "- on fait <b>toujours entendre les deux sorties</b> : ce que le modèle met dans la « mauvaise » sortie est aussi informatif ;",
  "- séparer <b>observation</b>, <b>hypothèse explicative</b> et <b>conclusion</b>.", size=17))
slide(6, "6 — Jusqu’où un modèle « deux voix » reste-t-il utile ?", row(colw("68%", left), colw("28%", hypotheses_html(title="Hypothèses mises à l’épreuve", size=18), align="center")))
''', "Présenter la carte : chaque expérience modifie une hypothèse précise.")

S("6.2.1 · C3 voix seule", r'''
fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.5))
axes[0].hist(C3.sisdr_voice, bins=30, color=GREEN, alpha=.85); axes[0].axvline(C3.sisdr_voice.mean(), color=NAVY, ls="--")
axes[0].set(xlabel="SI-SDR meilleure sortie (dB)", ylabel="voix", title="Fidélité à la voix")
axes[1].scatter(C3.sisdr_voice, C3.secondary_energy_fraction * 100, s=12, color=PURPLE, alpha=.5)
w = C3.loc[C3.secondary_energy_fraction.idxmax()]; axes[1].scatter([w.sisdr_voice], [w.secondary_energy_fraction * 100], s=90, color=RED)
axes[1].annotate("pire cas", (w.sisdr_voice, w.secondary_energy_fraction * 100), xytext=(12, -4), textcoords="offset points", color=RED, fontweight="bold")
axes[1].set(xlabel="SI-SDR meilleure sortie (dB)", ylabel="énergie sortie 2 (%)", title="Quand la voix « fuit »… la fidélité chute")
fig.tight_layout()
def m(n, k): return EIDX[n].get(k)
grid = audio_grid([("Cas typique", [ae("c3_typique_entree.wav", "voix seule (entrée)"), ae("c3_typique_principale.wav", "sortie principale", f"{fr(m('c3_typique_principale.wav', 'sisdr'), 1)} dB", BLUE),
                                     ae("c3_typique_secondaire.wav", "sortie secondaire", f"{fr(m('c3_typique_secondaire.wav', 'energie'), 1)} % énergie", ORANGE)]),
                   ("Pire cas", [ae("c3_pire_entree.wav", "voix seule (entrée)"), ae("c3_pire_principale.wav", "sortie principale", f"{fr(m('c3_pire_principale.wav', 'sisdr'), 1)} dB", BLUE),
                                  ae("c3_pire_secondaire.wav", "sortie secondaire", f"{fr(m('c3_pire_secondaire.wav', 'energie'), 1)} % énergie", RED)])], small=False)
left = col(steps(2), text("<b>Expérience</b> : y = s₁ + 0 sur 500 voix. Le modèle produit malgré tout <b>deux sorties</b> ; on mesure la SI-SDR de la meilleure "
  "et la part d’énergie de l’autre (pas de SI-SDR contre une source nulle : non définie).", size=16),
  badges([(f"{fr(C3.sisdr_voice.mean())} dB", "SI-SDR moyenne"), (f"{fr(C3.sisdr_voice.min())} dB", "minimum"),
          (f"{fr(C3.secondary_energy_fraction.mean() * 100, 1)} %", "énergie sortie 2"), (f"{fr(C3.secondary_energy_fraction.max() * 100, 1)} %", "pire cas")], GREEN),
  box("Intuition", text("Entraîné à <b>toujours</b> rendre deux voix (PIT, 2 sorties), le réseau n’a pas de notion de « source absente » : le plus souvent la 2e sortie est quasi vide, "
                         "mais parfois il <b>coupe la voix en deux</b> — il ne compte pas les locuteurs.", size=16), PURPLE))
right = col(fig_html(fig, width=620), grid)
slide(6, "6.2.1 — C3 : une voix seule est préservée, mais le modèle ne « compte » pas", two(left, right, "42%", "56%"))
''', "Faire écouter le pire cas : la sortie secondaire contient une partie de la voix. Le nuage montre que les rares fuites coïncident avec une faible fidélité. Rapport RMS sortie/entrée ≈ 22 000 : anomalie de gain.")

S("6.2.2 · C4 écho — protocole et mesures", r'''
dry = C4.groupby(["gain", "delay_ms"]).agg(sisdr=("sisdr_dry", "mean"), gv=("gain_vs_echo_input", "mean"), sec=("secondary_energy_fraction", "mean")).reset_index()
rows = [[fr(r.gain, 1), f"{r.delay_ms:.0f}", fr(r.sisdr), f"<b>{fr(r.gv)}</b>", f"{r.sec * 100:.1f} %"] for r in dry.itertuples(index=False)]
t = tab(["α", "τ (ms)", "SI-SDR voix sèche", "gain vs entrée", "énergie sortie 2"], rows, size=15)
left = col(steps(1), text(
  "<b>Expérience</b> : y(t) = s(t) + α s(t − τ), α ∈ {0,2 ; 0,5 ; 0,8}, τ ∈ {50, 100, 200} ms, 500 voix → 4 500 conditions. "
  "On évalue la meilleure sortie <b>contre la voix sèche</b> et on compare à l’entrée avec écho (<i>gain_vs_echo_input</i>).", size=17),
  text("<b>Statut</b> : expérience <b>hors spécification</b> (dé-réverbération) : une dégradation ne prouve pas un défaut sur la tâche d’origine.", size=16), t)
right = col(img(R / "c73_img0.png", width=600),
  box("Observation", text("Écho faible : jusqu’à +6,4 dB. Écho fort (α = 0,8) : gain entre −0,6 et 0 dB, et ≈ 42 % de l’énergie part dans l’autre sortie. "
  "Pour α ≤ 0,5, un retard plus long aide ; plus à α = 0,8.", size=16), RED))
slide(6, "6.2.2 — C4 : séparer deux voix ≠ supprimer un écho fort", two(left, right, "47%", "51%"))
''', "Lire le tableau : la colonne gain chute quand α augmente.")

S("6.2.2 · C4 écho — écoutes et intuition", r'''
fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.4))
data = [C4[C4.gain == g].gain_vs_echo_input for g in (0.2, 0.5, 0.8)]
bp = axes[0].boxplot(data, tick_labels=["0,2", "0,5", "0,8"], patch_artist=True, showfliers=False)
for b_, c_ in zip(bp["boxes"], [GREEN, ORANGE, RED]): b_.set_facecolor(c_); b_.set_alpha(.5)
axes[0].axhline(0, color=GREY, lw=1); axes[0].set(xlabel="intensité α", ylabel="gain vs entrée (dB)", title="Gain sur 1 500 cas par α")
sec = C4.groupby(["gain", "delay_ms"]).secondary_energy_fraction.mean().unstack() * 100
im = axes[1].imshow(sec.values, cmap="Reds", origin="lower", vmin=0, vmax=50)
for i in range(3):
    for j in range(3): axes[1].text(j, i, f"{sec.values[i, j]:.0f} %", ha="center", va="center", fontsize=12)
axes[1].set_xticks(range(3), [f"{c} ms" for c in sec.columns]); axes[1].set_yticks(range(3), ["0,2", "0,5", "0,8"])
axes[1].set(xlabel="retard τ", ylabel="α", title="Énergie envoyée dans la 2e sortie")
fig.tight_layout()
def e(n, k): return EIDX[n].get(k)
rows = []
for g, dms in [(0.2, 100), (0.5, 100), (0.8, 100), (0.8, 200)]:
    tg = f"c4_a{int(g * 10)}_t{dms}"
    rows.append((f"α={fr(g, 1)} · {dms} ms", [ae(f"{tg}_entree.wav", "voix + écho", f"entrée {fr(e(tg + '_entree.wav', 'sisdr_entree'), 1)} dB"),
                 ae(f"{tg}_principale.wav", "sortie principale", f"{fr(e(tg + '_principale.wav', 'sisdr'), 1)} dB", BLUE),
                 ae(f"{tg}_secondaire.wav", "sortie secondaire", f"{fr(e(tg + '_secondaire.wav', 'energie'), 0)} % énergie", ORANGE)]))
left = col(fig_html(fig, width=600), box("Intuition", text(
  "Un écho est une copie <b>retardée et corrélée</b> de la même voix : même timbre, même F0. Le modèle n’a vu que des sources <b>indépendantes</b> ; il ne peut pas "
  "assigner la copie à « l’autre locuteur » de façon cohérente, et finit par répartir la voix elle-même entre les deux sorties.", size=16), PURPLE),
  ae("c4_voix_seche.wav", "référence : voix sèche", "", GREEN))
right = col(audio_grid(rows), text("Même voix (paire p0191) pour toutes les conditions ; scores identiques aux CSV de la campagne.", size=14))
slide(6, "6.2.2 — Plus l’écho est fort, plus la voix est coupée en deux", two(left, right, "49%", "49%"))
''', "Écouter de haut en bas : à α = 0,2 la sortie secondaire est quasi vide ; à α = 0,8 elle contient une partie de la voix. Le boxplot montre que l'effet est général, pas propre à cet exemple.")

S("6.3 · L1 protocole et écoutes (train)", r'''
left = col(steps(0), text(
  "<b>Question</b> : un modèle entraîné à séparer des voix propres sait-il séparer une <b>voix</b> d’un <b>bruit</b> ?",
  "<b>Protocole</b>",
  "- voix LibriSpeech + <b>train</b> (ESC-50) ou <b>bruit blanc gaussien</b> ;",
  "- 200 voix × SNR ∈ {−5, 0, 5, 10} dB × 2 catégories = <b>1 600 mélanges</b> ;",
  "- meilleure sortie vs voix (SI-SDR, SI-SDRi), autre sortie vs bruit ;",
  "<b>Hypothèses à explorer</b>",
  "- le bruit gaussien peut être traité autrement qu’un bruit réel structuré ;",
  "- le réseau peut laisser du bruit dans la sortie vocale ou répartir voix et bruit ;",
  "- il <b>n’a pas été entraîné à débruiter</b>.", size=16),
  '<span class="warn">Circulation et foule : non évaluées (enregistrements absents) — aucun score inventé</span>')
grid = audio_grid([("Sources", [au(81, 0, "voix seule", color=GREEN), au(81, 1, "bruit de train", color=GREY)]),
                   ("Entrée", [au(81, 2, "mélange (5 dB)")]),
                   ("Sorties", [au(81, 3, "sortie voix", "16,7 dB", BLUE), au(81, 4, "autre sortie", "bruit : 11,7 dB", ORANGE)])], small=False)
right = col(text("<b>Exemple à SNR = 5 dB (train)</b> : on écoute les deux sources, le mélange, puis <b>les deux sorties</b> du modèle.", size=16), grid,
            box("Ce qu’on entend", text("Le modèle range assez bien le train dans la 2e sortie : la voix ressort à 16,7 dB et l’autre sortie ressemble au bruit (11,7 dB).", size=15), GREEN))
slide(6, "6.3 — L1 : et si la seconde source n’est plus une voix ?", two(left, right, "50%", "48%"))
''', "Écouter la sortie voix puis l'autre sortie : le modèle range assez bien le train dans la 2e sortie.")

S("6.3 · L1 résultats", r'''
g = L1.groupby(["category", "snr_db"]).agg(sisdr=("voice_sisdr", "mean"), sdri=("voice_sdri", "mean"), noise=("noise_sisdr", "mean")).reset_index()
rows = [["train" if r.category == "train" else "gaussien", f"{r.snr_db}", fr(r.sisdr), f"<b>{fr(r.sdri)}</b>", fr(r.noise)] for r in g.itertuples()]
grid = audio_grid([("Bruit<br/>blanc", [au(81, 7, "mélange (5 dB)"), au(81, 8, "sortie voix", "6,8 dB", RED), au(81, 9, "autre sortie", "bruit : −0,1 dB", ORANGE)])], small=False)
left = col(steps(2), tab(["Bruit", "SNR", "SI-SDR voix", "SI-SDRi voix", "SI-SDR bruit"], rows, size=15), grid)
right = col(img(R / "c79_img0.png", width=560),
  box("Interprétation", text("Le train donne une meilleure SI-SDRi que le bruit gaussien à <b>chaque</b> SNR (4,51–5,99 dB contre 3,09–4,15 dB). "
  "Avec le bruit blanc, l’autre sortie ne ressemble même pas au bruit (−0,1 dB) : le modèle ne « sait » pas où le mettre.", size=16), GREEN),
  box("Enseignement", text("Capacité <b>partielle</b> de débruitage, dépendante de la perturbation → piste : méthodes de débruitage spécialisées.", size=16), ORANGE))
slide(6, "6.3 — L1 : un débruitage partiel, meilleur pour le train que pour le bruit blanc", two(left, right, "50%", "48%"))
''', "Comparer la sortie voix bruit blanc (6,8 dB) à celle du train (16,7 dB).")

S("6.3 · L1 intuition spectrale", r'''
from scipy.signal import welch
def spec(path):
    x, sr = sf.read(path); f, p = welch(x, fs=sr, nperseg=512); return f, 10 * np.log10(p / p.max() + 1e-12)
fig, ax = plt.subplots(figsize=(7.2, 4.1))
for path, lab_, c_ in [(R / "c81_aud0.wav", "voix", GREEN), (R / "c81_aud1.wav", "train", NAVY), (R / "c81_aud6.wav", "bruit blanc", RED)]:
    f, p = spec(path); ax.plot(f, p, color=c_, lw=2.2, label=lab_)
ax.axvspan(80, 1000, color=GREEN, alpha=.08); ax.text(1080, -52, "← zone riche de la voix (F0 + 1ers formants)", ha="left", fontsize=11, color=GREEN)
ax.set(xlabel="fréquence (Hz)", ylabel="densité spectrale (dB, normalisée)", ylim=(-60, 2), title="Où se trouve l’énergie de chaque source ?")
ax.legend(); ax.grid(alpha=.2)
left = col(fig_html(fig, width=600), text("Spectres moyens (Welch) des extraits écoutés : voix, train et bruit blanc de l’exemple à 5 dB.", size=14))
right = col(box("Intuition (hypothèse explicative)", text(
  "- Le <b>bruit blanc</b> a la même énergie à toutes les fréquences : il recouvre <b>toute</b> la zone utile de la voix, et il n’a aucune structure temporelle ;",
  "- le <b>train</b> concentre son énergie dans certaines bandes et a une enveloppe propre : il reste des zones temps-fréquence où la voix domine, que les masques peuvent garder ;",
  "- les masques <b>multiplient</b> une représentation : ils ne peuvent pas restituer ce qui est enfoui sous un bruit de même énergie.", size=17), PURPLE),
  img(R / "c81_img1.png", height=220, cap="Bruit blanc, 5 dB : la sortie voix reste bruitée sur toute la bande"),
  '<span class="warn">Hypothèse cohérente avec les mesures, non isolée par le protocole (un seul bruit réel testé)</span>')
slide(6, "6.3 — Intuition : le bruit blanc recouvre toute la voix, le train non", two(left, right, "50%", "48%"))
''', "Graphe ajouté pour l'intuition. Bien dire que c'est une hypothèse explicative : on n'a testé qu'un bruit réel.")

S("6.4.1 · L2 trois voix — protocole", r'''
a = L2.groupby("beta")[["max_abs_corr_s1", "max_abs_corr_s2", "max_abs_corr_s3", "best_group_sisdr"]].mean()
rows = [[fr(b, 1), fr(r.max_abs_corr_s1, 3), fr(r.max_abs_corr_s2, 3), f"<b>{fr(r.max_abs_corr_s3, 3)}</b>", fr(r.best_group_sisdr)] for b, r in a.iterrows()]
left = col(steps(1), text(
  "<b>Protocole</b> : 3 locuteurs distincts, y = s₁ + s₂ + β s₃, β ∈ {0,5 ; 1 ; 2}, <b>200 triples</b> (600 mélanges). "
  "Matrice 2×3 des corrélations absolues sorties/références, et test des 3 regroupements « 2+1 » possibles.",
  "<b>Prudence métrique</b> : appliquer une SI-SDRi à chaque sortie comme si elle correspondait à un locuteur serait <b>incorrect</b>.", size=17),
  tab(["β", "corr. voix 1", "corr. voix 2", "corr. voix 3", "SI-SDR meilleur 2+1"], rows, size=15))
right = col(img(R / "c85_img0.png", width=600),
  box("Interprétation", text("Le niveau relatif pilote la présence des voix : quand β passe de 0,5 à 2, la corrélation de la voix 3 monte de 0,41 à 0,91 et celle des voix 1/2 baisse. "
  "Même le meilleur regroupement 2+1 est médiocre (6,1 dB à β = 1).", size=16), ORANGE))
slide(6, "6.4.1 — L2 : trois voix pour deux sorties, la plus forte s’impose", two(left, right, "48%", "50%"))
''', "Présenter le protocole et le tableau des corrélations moyennes.")

S("6.4.1 · L2 écoutes pour les trois β", r'''
rows = []
for k, b in enumerate(["0,5", "1", "2"]):
    o = 6 * k
    rows.append((f"β = {b}", [au(87, o, "voix 1", color=BLUE), au(87, o + 1, "voix 2", color=ORANGE), au(87, o + 2, "voix 3", color=GREEN),
                              au(87, o + 3, "mélange"), au(87, o + 4, "sortie 1", color=PURPLE), au(87, o + 5, "sortie 2", color=PURPLE)]))
corr = row(img(R / "c87_img0.png", height=115, cap="corrélations β = 0,5"), img(R / "c87_img2.png", height=115, cap="β = 1"), img(R / "c87_img4.png", height=115, cap="β = 2"), gap=10)
left = col(audio_grid(rows), corr, box("Ce qu’on entend", text(
  "Même triple, seule la 3e voix change d’intensité. À β = 0,5 elle se dilue dans les deux sorties ; à β = 2 elle <b>prend une sortie entière</b> "
  "(corrélation 0,97) et les voix 1 et 2 sont <b>regroupées</b> dans l’autre (0,67 / 0,67).", size=16), PURPLE))
slide(6, "6.4.1 — Écouter les deux sorties quand la 3e voix monte", row(left))
''', "Faire écouter les sorties pour β = 0,5 puis β = 2 : la bascule est très audible.")

S("6.4.2 · L2.2 méthode", r'''
left = col(steps(1), text("<b>Objectif</b> : savoir si les trois voix sont <b>regroupées</b>, <b>réparties</b> entre les sorties ou <b>atténuées</b>.", size=17),
  eq(r"\hat y_i=\sum_{j=1}^{3}a_{ij}\,s_j+r_i,\qquad A=(a_{ij})\in\mathbb{R}^{2\times3}", 21),
  eq(r"E_{ij}=a_{ij}^2\|s_j\|^2,\qquad R_i^2=1-\frac{\|r_i\|^2}{\|\hat y_i\|^2}", 21),
  text("- moindres carrés sur signaux centrés ; a<sub>ij</sub> < 0 = inversion de polarité ;",
       "- deux lectures : <b>« où va la voix j ? »</b> (colonnes à 100 %) et <b>« de quoi se compose la sortie i ? »</b> (lignes à 100 %) ;",
       "- fiabilité : R² et conditionnement ; typologie descriptive : 3+0, 2+1, fractionnaire, atténuée, peu fiable (seuils exploratoires).", size=16),
  box("Intuition", text("Si le réseau se comportait <b>linéairement</b> sur les voix, chaque sortie serait une combinaison des trois références : A dit « combien de chaque voix » il y a dans chaque sortie.", size=16), PURPLE))
right = col(box("Statut", text("Analyse <b>a posteriori avec références connues</b> : ni une décomposition exacte du réseau, ni un algorithme utilisable en conditions réelles. "
  "Une répartition 50/50 n’implique pas que 100 % de la voix soit récupérée.", size=16), ORANGE),
  text("Fiabilité : R² moyens 0,84–0,87 ; <b>552 / 600</b> cas (92 %) interprétables selon nos seuils.", size=17))
slide(6, "6.4.2 — Projection linéaire : décomposer chaque sortie sur les trois voix", two(left, right, "55%", "43%"))
''', "Méthode : on explique chaque sortie comme combinaison linéaire des trois références.")

S("6.4.2 · L2.2 projection pour les trois β", r'''
body = row(colw("72%", img(R / "c98_img0.png", height=175), img(R / "c98_img1.png", height=175), img(R / "c98_img2.png", height=175), align="center"),
           colw("26%", box("Lecture", text(
  "- <b>A</b> (« où va chaque voix ») : voix 1 → sortie 1, voix 2 → sortie 2 à tous les β ; la voix 3 est <b>partagée ≈ 50/50</b> en moyenne ;",
  "- <b>B</b> (« composition ») : la part de la voix 3 dans les sorties passe de ≈ 10 % (β = 0,5) à ≈ 50 % (β = 2) ;",
  "- quand β augmente, les voix 1 et 2 commencent aussi à « déborder » dans l’autre sortie (17 % → 30 %).", size=15), BLUE)))
slide(6, "6.4.2 — Matrices de contributions pour β = 0,5, 1 et 2", body)
''', "Parcourir les trois lignes de haut en bas : la 3e voix prend de plus en plus de place dans la composition des sorties.")

S("6.4.2 · L2.2 graphe de flux", r'''
r = L22[L22.reliable]
fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.9))
for ax, b in zip(axes, (0.5, 1.0, 2.0)):
    w = r[r.beta == b][[f"where{i}{j}" for i in (1, 2) for j in (1, 2, 3)]].mean().to_numpy().reshape(2, 3)
    flow_graph(ax, w, f"β = {fr(b, 1)}  ({(r.beta == b).sum()} cas fiables)")
fig.tight_layout()
dom = r.assign(dom=r[["where13", "where23"]].max(axis=1))
fig2, ax2 = plt.subplots(figsize=(6.0, 3.2))
for cls, c_ in [("2+1", BLUE), ("Répartition fractionnaire", ORANGE)]:
    ax2.hist(dom[dom.classification_recomputed == cls].dom, bins=20, range=(50, 100), alpha=.6, color=c_, label=cls)
ax2.set(xlabel="part de la voix 3 dans sa sortie majoritaire (%)", ylabel="cas", title="Un cas à la fois : 2+1 (≈ 100/0) contre fractionnaire (≈ 50/50)"); ax2.legend()
fig2.tight_layout()
body = col(fig_html(fig, width=1180), row(col(fig_html(fig2, height=230)), colw("48%", box("Intuition", text(
  "Les voix 1 et 2 « possèdent » chacune une sortie (≈ 96 % à β = 0,5). La voix 3 n’a pas de place : en moyenne elle se partage, mais <b>cas par cas</b> "
  "elle est soit <b>regroupée</b> avec une voix (2+1, à droite de l’histogramme), soit <b>coupée en deux</b> (fractionnaire, autour de 50 %). "
  "Quand β grandit, la voix 3 vole une sortie et les deux autres débordent.", size=15), PURPLE)), gap=10))
slide(6, "6.4.2 — Où part chaque voix ? Graphe de flux moyen des contributions", body)
''', "Graphe nouveau, construit à partir des pourcentages « où va la voix j » du CSV L2.2. L'épaisseur des flèches = part de la voix. Insister : la moyenne 50/50 cache deux comportements bien distincts (histogramme).")

S("6.4.2 · L2.2 résultats", r'''
cnt = L22.groupby(["beta", "classification_recomputed"]).size().unstack(fill_value=0)
tot = L22.classification_recomputed.value_counts()
rows = [[c, f"{tot.get(c, 0)}", f"{tot.get(c, 0) / len(L22) * 100:.1f} %"] for c in ["2+1", "Répartition fractionnaire", "Ajustement peu fiable"]] + [["3+0 ou voix atténuée", "0", "0 %"]]
left = col(steps(2), tab(["Comportement (600 cas)", "Nombre", "Proportion"], rows, size=16),
  tab(["β", "2+1", "fractionnaire", "peu fiable"], [[fr(b, 1), f"{r.get('2+1', 0)}", f"{r.get('Répartition fractionnaire', 0)}", f"{r.get('Ajustement peu fiable', 0)}"] for b, r in cnt.iterrows()], size=15),
  text("Fiabilité : R² moyens 0,84–0,87 ; <b>552 / 600</b> cas (92 %) interprétables selon nos seuils.", size=16))
right = col(img(R / "c101_img1.png", width=560),
  box("Enseignement", text("Le regroupement 2+1 est le plus fréquent (58 %) mais pas universel : 34 % des cas sont fractionnaires (31 / 32,5 / 38 % selon β). "
  "Aucun cas « 3+0 » ni voix effacée : le modèle ne jette pas une voix, il la <b>range</b> ou la <b>coupe</b>. Certaines sorties contiennent donc plusieurs voix → idée : <b>re-séparer</b>.", size=16), PURPLE))
slide(6, "6.4.2 — 58 % de regroupements, 34 % de fragmentations, jamais 3 pistes", two(left, right, "44%", "54%"))
''', "Chiffres du CSV L2.2. Insister : aucun cas où une voix disparaît — elle est regroupée ou coupée.")

S("6.4.2 · L2.2 exemples à écouter", r'''
fig, axes = plt.subplots(1, 2, figsize=(10.5, 2.9))
for ax, tid, t_ in zip(axes, ("t0090", "t0099"), ("2+1 — t0090 (β = 1)", "fractionnaire — t0099 (β = 1)")):
    rr = L22[(L22.triple_id == tid) & (L22.beta == 1.0)].iloc[0]
    flow_graph(ax, np.array([[rr[f"where{i}{j}"] for j in (1, 2, 3)] for i in (1, 2)]), t_)
fig.tight_layout()
grid = audio_grid([("2+1<br/>t0090", [au(103, 0, "voix 1", color=BLUE), au(103, 1, "voix 2", color=ORANGE), au(103, 2, "voix 3", color=GREEN), au(103, 3, "mélange"), au(103, 4, "sortie 1", color=PURPLE), au(103, 5, "sortie 2", color=PURPLE)]),
                   ("fraction.<br/>t0099", [au(103, 6, "voix 1", color=BLUE), au(103, 7, "voix 2", color=ORANGE), au(103, 8, "voix 3", color=GREEN), au(103, 9, "mélange"), au(103, 10, "sortie 1", color=PURPLE), au(103, 11, "sortie 2", color=PURPLE)])])
body = col(fig_html(fig, height=230), grid, box("Ce qu’on entend", text(
  "<b>2+1</b> : la voix 3 part entièrement dans une sortie, qui contient alors deux voix entières. "
  "<b>Fractionnaire</b> : la voix 3 est audible dans <b>les deux</b> sorties, derrière la voix principale.", size=15), PURPLE))
slide(6, "6.4.2 — Écouter un regroupement et une fragmentation", body)
''', "Écouter les sorties des deux exemples ; les mini-graphes de flux disent où part chaque voix (pourcentages du CSV L2.2). Transition : si une sortie contient deux voix, pourquoi ne pas la re-séparer ?")

S("6.4.3 · L2.3 récursion — protocole", r'''
left = col(steps(1), text(
  "<b>Contribution exploratoire.</b> Partir d’un cas où ŷ₁ ≈ s₁ + α s₃ et ŷ₂ ≈ s₂ + γ s₃, et récupérer <b>trois</b> signaux <b>sans réentraîner</b>.",
  "- <b>Sélection</b> contrôlée d’un cas fiable parmi les 600 (t0197, β = 0,5, R² min 0,909 ; voix 3 répartie 52,3 / 47,7 %) ;",
  "- <b>Récursion</b> : f(ŷ₁) = (u₁₁, u₁₂), f(ŷ₂) = (u₂₁, u₂₂) → 4 fragments, 3 inférences ;",
  "- <b>Regroupement sans référence</b> : fusionner les deux fragments aux enveloppes et spectres les plus semblables ;",
  "- <b>Oracle</b> : tester les 6 fusions avec les références → borne optimiste ;",
  "<b>Limite</b> : deux fragments corrélés ne sont pas forcément du même locuteur ; une somme peut amplifier des artefacts ou annuler des fragments de polarité opposée.", size=16),
  box("Intuition", text("Si chaque sortie du 1er étage contient « une voix + un morceau de la 3e », c’est de nouveau un mélange <b>à deux sources</b> : exactement la tâche du modèle.", size=16), PURPLE))
right = col(img(R / "c109_img0.png", height=190, cap="Premier étage : la voix 3 est partagée entre les deux sorties"),
            img(R / "c111_img0.png", height=300, cap="Deuxième étage : corrélations des 4 fragments avec les 3 voix"))
slide(6, "6.4.3 — Idée exploratoire : re-séparer chaque sortie avec le même modèle", two(left, right, "52%", "46%"))
''', "u12 et u22 ≈ voix 1 et 2 (0,98/0,97), u11 et u21 portent chacun ~0,67 de la voix 3 → il faudrait les fusionner.")

S("6.4.3 · L2.3 arbre de récursion à écouter", r'''
def node(k, lab, val="", c_=NAVY): return au(116, k, lab, val, c_)
arrow = '<div style="font-size:30px;color:#9CA3AF;align-self:center">→</div>'
def stack(*items): return '<div style="display:flex;flex-direction:column;gap:6px;justify-content:center">' + "".join(items) + "</div>"
tree = ('<div class="cards small" style="display:flex;gap:6px;align-items:center">'
        + stack(node(3, "mélange 3 voix"))
        + arrow + stack(node(4, "étage 1 · ŷ₁", "≈ v1 + ½ v3", BLUE), node(5, "étage 1 · ŷ₂", "≈ v2 + ½ v3", ORANGE))
        + arrow + stack(node(6, "u₁₁", "v3 · 0,67", GREEN), node(7, "u₁₂", "v1 · 0,98", BLUE), node(8, "u₂₁", "v3 · 0,67", GREEN), node(9, "u₂₂", "v2 · 0,97", ORANGE))
        + arrow + stack(node(10, "auto · voix 1", "14,1 dB", BLUE), node(11, "auto · voix 2", "6,8 dB", ORANGE), node(12, "auto · voix 3", "−0,9 dB", RED))
        + stack(node(13, "oracle · voix 1", "14,1 dB", BLUE), node(14, "oracle · voix 2", "11,9 dB", ORANGE), node(15, "oracle · voix 3", "7,0 dB", GREEN))
        + "</div>")
refs = cards([node(0, "réf. voix 1", "", BLUE), node(1, "réf. voix 2", "", ORANGE), node(2, "réf. voix 3", "", GREEN)], cols=3, small=True)
body = col(tree, row(colw("46%", refs, align="center"), colw("50%", box("Ce qu’on entend", text(
  "u₁₂ et u₂₂ sont déjà de bonnes voix 1 et 2. u₁₁ et u₂₁ contiennent chacun une <b>moitié de la voix 3</b> : il faut les additionner (oracle : u₁₁ + u₂₁). "
  "La règle automatique fusionne u₁₁ + u₂₂ (enveloppes semblables) : la voix 2 est abîmée et la voix 3 n’est jamais reconstruite.", size=15), PURPLE)), gap=12))
slide(6, "6.4.3 — L’arbre de récursion, nœud par nœud (16 écoutes)", body)
''', "Parcourir l'arbre de gauche à droite en faisant écouter : mélange, ŷ1, puis u11 (morceau de voix 3), u12 (voix 1 propre), puis auto contre oracle voix 3.")

S("6.4.3 · L2.3 récursion — résultats", r'''
left = col(steps(2), tab(["Stratégie", "Fusion", "Voix 1", "Voix 2", "Voix 3", "Moyenne"], [
  ["Automatique", "u₁₁ + u₂₂", "14,07", "6,84", "<b style='color:#DC2626'>−0,92</b>", "6,66"],
  ["Oracle", "u₁₁ + u₂₁", "14,07", "11,88", "<b style='color:#10B981'>7,04</b>", "<b>11,00</b>"]], size=16),
  text("SI-SDR (dB) après appariement optimal des trois pistes. <b>Coût</b> : 3 inférences au lieu d’une (≈ 3,4×).", size=15),
  img(R / "c113_img0.png", height=260, cap="Similarités sans références utilisées par la règle automatique"))
right = col(img(R / "c114_img0.png", width=620),
  box("Enseignement", text("L’oracle gagne <b>4,34 dB</b> en moyenne et <b>7,96 dB</b> sur la voix 3. La récursion produit des fragments exploitables ; le verrou est le <b>regroupement</b>.", size=16), PURPLE),
  box("Intuition", text("Les deux moitiés de la voix 3 n’ont <b>pas d’identité commune garantie</b> : enveloppe et spectre moyen décrivent « quand » et « quelles bandes », pas « qui parle ». "
  "Un descripteur d’identité vocale (embedding de locuteur) serait la piste naturelle. Un seul cas choisi a posteriori : à valider sur tous les cas fractionnaires.", size=15), ORANGE))
slide(6, "6.4.3 — Les fragments sont là ; c’est leur regroupement qui échoue", two(left, right, "44%", "54%"))
''', "Résultats chiffrés et l'intuition sur l'identité vocale.")

S("6.5 · L3 généralisation", r'''
m = L3.groupby("dataset").sdri.agg(["mean", "median", "std"])
en = L3[L3.dataset == "LibriSpeech_EN"].merge(GEN, on="pair_id"); enm = en[en.type == "genres mixtes"].sdri
left = col(steps(1), text(
  "<b>Question</b> : la séparation tient-elle sur d’autres locuteurs et une autre langue ? LibriSpeech test-clean (anglais) contre <b>FLEURS fr_fr</b>, "
  "200 mélanges chacun, mêmes paramètres (3 s, 8 kHz, SIR 0 dB).",
  "<b>Facteur de confusion</b> : sur FLEURS, paires homme/femme ; langue, locuteurs et micros changent ensemble.", size=16),
  tab(["Corpus", "Moyenne", "Médiane", "Écart-type"], [["LibriSpeech EN", fr(m.loc["LibriSpeech_EN", "mean"]), fr(m.loc["LibriSpeech_EN", "median"]), fr(m.loc["LibriSpeech_EN", "std"])],
       ["EN, paires mixtes seulement*", fr(enm.mean()), fr(enm.median()), fr(enm.std())],
       ["FLEURS FR (mixtes)", fr(m.loc["FLEURS_FR", "mean"]), fr(m.loc["FLEURS_FR", "median"]), fr(m.loc["FLEURS_FR", "std"])]], highlight=1, size=15),
  text(f"* contrôle exploratoire : genre EN estimé par F0 ({len(enm)} paires). À composition comparable, l’écart FR − EN vaut {fr(m.loc['FLEURS_FR', 'mean'] - enm.mean())} dB.", size=14),
  audio_grid([("EN", [au(124, 2, "mélange"), au(124, 3, "sortie 1", color=BLUE), au(124, 4, "sortie 2", color=ORANGE)]),
              ("FR", [au(124, 7, "mélange"), au(124, 8, "sortie 1", color=BLUE), au(124, 9, "sortie 2", color=ORANGE)])]))
right = col(img(R / "c122_img0.png", width=600),
  box("Interprétation", text("Δ FR − EN = <b>−0,22 dB</b>, IC 95 % [−0,83 ; +0,43] : pas de différence nette, sans démontrer l’équivalence.", size=16), GREEN),
  box("Intuition", text("Le modèle exploite la structure acoustique d’un <b>mélange de deux voix</b> (harmoniques, enveloppes, timbres), largement indépendante de la langue : "
  "la généralisation aux <b>données</b> tient, celle à la <b>tâche</b> non.", size=15), PURPLE))
slide(6, "6.5 — L3 : nouvelle langue, même performance (≈ 14,6 dB)", two(left, right, "50%", "48%"))
''', "Écouter un mélange EN puis FR. Le contrôle par paires mixtes (exploratoire) réduit encore la question de la composition des paires.")

S("6.6 · Synthèse des limites", r'''
t = tab(["Modification", "Résultat significatif", "Limite mise en évidence"], [
  ["Une voix seule (C3)", "32,31 dB ; énergie secondaire 2,8 % (max 54 %)", "pas de détection du nombre de sources"],
  ["Voix + écho (C4)", "α = 0,8 : gain entre −0,61 et +0,03 dB ; 42 % dans l’autre sortie", "écho intense non supprimé, voix coupée"],
  ["Voix + bruit (L1)", "SI-SDRi positive, train > bruit blanc", "débruitage partiel, dépendant du bruit"],
  ["Trois voix (L2, L2.2)", "58,2 % 2+1 ; 33,8 % fractionnaire", "deux sorties ≠ trois pistes"],
  ["Récursion (L2.3)", "6,66 dB (auto) contre 11,00 dB (oracle), un cas", "identification des fragments, coût ×3"],
  ["Français (L3)", "14,60 contre 14,82 dB", "pas d’effet causal de la langue établi"]], size=16)
body = row(colw("66%", t, box("Bilan scientifique", text("Performances élevées tant que la <b>tâche</b> reste « deux voix » ; fragiles quand le nombre, la dépendance ou la nature des sources changent. "
  "Perspectives : nombre de sorties adaptatif, entraînement avec bruit et réverbération, regroupement par identité vocale.", size=17))),
  colw("30%", hypotheses_html({"exactement 2 sources": "ko", "sources indépendantes": "ko", "des voix propres": "partiel", "domaine LibriSpeech": "ok"}, "Bilan des hypothèses", 18), align="center"))
slide(6, "6.6 — Généraliser aux données ≠ généraliser à une nouvelle tâche", body)
''', "Récapituler avec la carte : deux hypothèses cassées, une partiellement, une qui tient.")

# ============================================================================ PARTIE 7
S("7.1 · Coût de l’architecture", r'''
left = col(steps(1), text(
  "<b>Question</b> : le modèle est-il utilisable avec des ressources limitées ?",
  "<b>Protocole</b> : paramètres par module, puis comptage des opérations des convolutions (hooks PyTorch) pour plusieurs durées :", size=17),
  eq(r"\mathrm{MACs}=L_{\mathrm{out}}\,C_{\mathrm{out}}\,\frac{C_{\mathrm{in}}}{g}\,K,\qquad \mathrm{FLOPs}\simeq 2\,\mathrm{MACs}", 20),
  text("Coût <b>partiel</b> : normalisations, activations et opérations fonctionnelles ne sont pas comptées.", size=16),
  tab(["Module", "Paramètres", "Mio"], [[r.module, f"{r.parametres:,}".replace(",", " "), fr(r.MiB)] for r in PAR.itertuples()], size=16),
  tab(["Durée (s)", "GMACs", "GMACs/s"], [[f"{r.duree_s}", fr(r.conv_GMACs), fr(r.conv_GMACs_par_s)] for r in MACS.itertuples()], size=15))
right = col(img(P7 / "7_1_macs.png", width=560), img(P7 / "7_1_parametres.png", width=500),
  box("Conclusion", text("5 050 545 paramètres (19,27 Mio), dont > 99 % dans le séparateur ; ≈ <b>4,95 GMACs par seconde d’audio</b>, coût linéaire en durée.", size=16), GREEN))
slide(7, "7.1 — 5 M de paramètres, mais ≈ 5 GMACs par seconde d’audio", two(left, right, "47%", "51%"))
''', "Distinguer taille des poids (19 Mio, petit) et coût arithmétique (5 GMACs/s, important).")

S("7.2–7.3 · Temps CPU et RTF", r'''
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.plot(CPU.duree_s, CPU.temps_median_s, "o-", color=BLUE, lw=2.5, label="temps médian (5 répétitions)")
ax.fill_between(CPU.duree_s, CPU.temps_min_s, CPU.temps_p90_s, color=BLUE, alpha=.15, label="min – p90")
ax.plot([0, 30], [0, 30], "--", color=RED, lw=1.5, label="temps réel (RTF = 1)")
ax.set(xlabel="durée audio T (s)", ylabel="temps d’inférence (s)", ylim=(0, 16)); ax.legend(loc="upper left", fontsize=12)
r3 = CPU.set_index("duree_s").loc[3]
left = col(steps(1), text(
  "<b>Protocole</b> : même mélange tronqué ou répété, T ∈ {1, …, 30} s ; 2 échauffements puis 5 inférences sans gradient ; temps médian, dispersion, pic RSS.", size=17),
  eq(r"\mathrm{RTF}=\frac{t_{\mathrm{inf\acute{e}rence}}}{T}", 22),
  tab(["T (s)", "médian (s)", "RTF", "RSS (Mio)"], [[f"{r.duree_s}", fr(r.temps_median_s, 3), fr(r.RTF, 3), f"{r.RSS_pic_MiB:.0f}"] for r in CPU.itertuples()], highlight=2, size=15),
  text("Mesures CSV de la campagne CPU (4 threads) ; elles dépendent du matériel.", size=14))
right = col(fig_html(fig, height=330),
  box("Interprétation", text(f"3 s traitées en <b>{fr(r3.temps_median_s, 3)} s</b> : RTF {fr(r3.RTF, 3)}, ≈ 2,5 s d’audio par seconde de calcul ; tous les RTF < 1. "
  "Anomalie : 30 s (8,09 s) plus rapide que 20 s (8,88 s) → pas de loi exacte. "
  "Mais RTF < 1 sur un clip ≠ <b>streaming à faible latence</b> : le modèle est non causal (1,5 s de contexte) ; la version causale de l’article perd ≈ 5 dB (10,6 contre 15,3).", size=16), ORANGE))
slide(7, "7.2–7.3 — Plus rapide que le temps réel sur un clip, mais pas un système temps réel", two(left, right, "46%", "52%"))
''', "Bien distinguer traitement hors ligne plus rapide que la durée (RTF < 1) et streaming causal faible latence (ce que demanderait une aide auditive).")

# ============================================================================ PARTIE 8
S("8.1 · Principe de la NMF", r'''
left = col(steps(1), text("<b>Objectif</b> : évaluer ce qu’apporte une représentation neuronale apprise par rapport à une méthode classique, <b>non supervisée</b>, fondée sur le module de la STFT.", size=17),
  eq(r"V=|\mathrm{STFT}(y)|,\qquad \min_{W\geq0,\,H\geq0}\ \frac{1}{2}\|V-WH\|_F^2", 21),
  text("- W ∈ ℝ₊<sup>F×K</sup> : bases spectrales ; H ∈ ℝ₊<sup>K×T</sup> : activations ;",
       "- K-means regroupe les bases en deux ensembles G₁, G₂ (sans accès aux sources) ;", size=17),
  eq(r"V_i=\sum_{k\in G_i}W_{:k}H_{k:},\quad M_i=\frac{V_i}{V_1+V_2},\quad \hat s_i=\mathrm{ISTFT}(M_i\odot Z)", 19),
  tab(["Paramètre", "Valeur"], [["Fréquence", "8 kHz"], ["Fenêtre / pas STFT", "512 / 128"], ["Rang K", "16"], ["Itérations max", "160"]], size=15))
right = col(img(R / "c144_img0.png", width=600, cap="Module STFT, bases W, activations H, masque NMF (mélange p0000)"),
  box("Limite a priori", text("La factorisation minimise une erreur <b>spectrale</b>, pas une erreur de séparation : une base peut appartenir aux deux voix, et la reconstruction réutilise la <b>phase du mélange</b>. "
  "Contrôle : erreur de factorisation 0,27 mais conservation du mélange 0,002 : bien reconstruire la somme ne garantit pas de bien séparer.", size=16), ORANGE))
slide(8, "8.1 — La NMF : factoriser le spectrogramme, puis regrouper les bases", two(left, right, "47%", "51%"))
''', "Expliquer W (spectres types) et H (quand ils sont actifs). Le point faible est le regroupement aveugle des bases en deux voix.")

S("8.2 · Comparaison sur les mêmes mélanges", r'''
nm, ct = NMF.loc["NMF"], NMF.loc["Conv-TasNet"]
fig, ax = plt.subplots(figsize=(5.4, 3.9))
ax.scatter([nm.temps_moyen_s], [nm.sdri_moyenne], s=380, color=ORANGE, zorder=3); ax.scatter([ct.temps_moyen_s], [ct.sdri_moyenne], s=380, color=BLUE, zorder=3)
ax.annotate(f"NMF\n{fr(nm.sdri_moyenne)} dB · {fr(nm.temps_moyen_s, 3)} s", (nm.temps_moyen_s, nm.sdri_moyenne), xytext=(15, 18), textcoords="offset points", fontsize=13, color=ORANGE)
ax.annotate(f"Conv-TasNet\n{fr(ct.sdri_moyenne)} dB · {fr(ct.temps_moyen_s)} s", (ct.temps_moyen_s, ct.sdri_moyenne), xytext=(-175, -8), textcoords="offset points", fontsize=13, color=BLUE)
ax.axhline(0, color=GREY, lw=1); ax.set(xlim=(0, 1.1), ylim=(-5, 22), xlabel="temps moyen par mélange (s)", ylabel="SI-SDRi (dB)")
left = col(steps(2), text("<b>Protocole</b> : 3 premières paires de la partie 5, SIR = 0 dB, SI-SDRi après permutation optimale et temps (hors chargement du checkpoint).", size=17),
  tab(["Paire", "NMF SI-SDRi", "Conv-TasNet SI-SDRi"], [["p0000", "−0,56", "17,25"], ["p0001", "−0,34", "19,45"], ["p0002", "−2,48", "16,01"]], size=16),
  cards([au(144, 2, "Mélange"), au(144, 3, "NMF · voix 1", color=ORANGE), au(144, 4, "Conv-TasNet · voix 1", color=BLUE)], cols=3))
right = col(fig_html(fig, height=230), img(R / "c144_img1.png", height=210),
  box("Interprétation", text(f"NMF <b>négative</b> sur chaque paire ; Conv-TasNet +16 à +19,5 dB, soit un écart de {fr(ct.sdri_moyenne - nm.sdri_moyenne, 1)} dB. "
  "La NMF est ≈ 5,5× plus rapide (CSV). Constat limité à cette NMF aveugle.", size=16), GREEN))
slide(8, "8.2 — Mêmes mélanges : −1,1 dB (NMF) contre +17,6 dB (Conv-TasNet)", two(left, right, "46%", "52%"))
''', "Écouter NMF voix 1 contre Conv-TasNet voix 1. Insister : la comparaison porte sur une NMF aveugle ; avec des dictionnaires par locuteur, ce serait une autre expérience.")

S("8.3–8.4 · Bruit blanc et coût de la NMF", r'''
g = BRUIT.groupby(["snr_db", "methode"]).sisdr_voix.agg(["mean", "std"])
left = col(steps(2), text("<b>8.3 — Robustesse</b> : 6 voix + bruit gaussien à 0 et 10 dB, même bruit pour les deux méthodes ; meilleure SI-SDR des deux sorties (référence utilisée seulement pour l’évaluation).", size=17),
  tab(["SNR", "Méthode", "SI-SDR voix (dB)", "écart-type"], [[f"{s} dB", m, f"<b>{fr(r['mean'])}</b>", fr(r['std'])] for (s, m), r in g.iterrows()], size=16),
  img(R / "c146_img0.png", height=220),
  text("Le réseau reconstruit mieux la voix dans ce test exploratoire, sans démontrer une capacité générale de débruitage.", size=16))
right = col(text("<b>8.4 — Complexité</b> : coût par itération O(FTK), stockage O(FT + FK + KT). La NMF ajuste ses paramètres <b>sur chaque mélange</b> (pas de préentraînement).", size=17),
  img(R / "c148_img0.png", width=600),
  box("Lecture", text("À 120 itérations, passer de K = 8 à 32 réduit l’erreur de factorisation de 0,416 à 0,152 pour un temps de 0,09 à 0,21 s… "
  "mais une meilleure factorisation <b>ne prouve pas</b> une meilleure séparation, et la convergence n’est pas toujours atteinte.", size=16), ORANGE))
slide(8, "8.3–8.4 — Même sous bruit blanc le réseau domine ; la NMF reste légère", two(left, right, "48%", "50%"))
''', "Deux idées : sous bruit blanc, la hiérarchie est la même (3,2 / 13,95 contre −0,19 / 3,51) ; la NMF est légère mais sa qualité de factorisation n'est pas une qualité de séparation.")

# ============================================================================ PARTIE 9
S("9 · Conclusion", r'''
d = C1.sdri.mean()
def cb(t, items, c):
    return box(t, text(*[f"- {i}" for i in items], size=17), c)
body = row(
  colw("31%", cb("✔ Séparation nominale", [f"{fr(d)} dB de SI-SDRi moyenne sur 500 mélanges", "bien au-dessus de la NMF aveugle (−1,1 dB)", "performance maintenue en français (14,6 dB)"], GREEN),
              cb("⚖ Complexité", ["5,05 M paramètres, ≈ 4,95 GMACs/s", "RTF 0,397 sur CPU pour 3 s", "non causal : pas de streaming faible latence"], ORANGE)),
  colw("33%", cb("✘ Limites", ["voix minoritaire : gain élevé, qualité faible", "écho fort et bruit blanc mal traités", "3 locuteurs : regroupement ou fragmentation", "récursion : regroupement des fragments difficile"], RED)),
  colw("31%", hypotheses_html({"exactement 2 sources": "ko", "sources indépendantes": "ko", "des voix propres": "partiel", "domaine LibriSpeech": "ok"}, "Hypothèses d’entraînement", 17),
       box("Bilan", text("Conv-TasNet est un <b>excellent séparateur de deux voix</b>, mais <b>pas un séparateur universel</b>. Le choix d’une méthode est un compromis "
                          "<b>qualité ↔ robustesse ↔ complexité</b> : non pas le modèle le plus performant, mais celui qui respecte les contraintes de l’application.", size=17), NAVY)))
slide(9, "9 — Efficace dans son domaine, fragile hors de ses hypothèses", body)
''', "Répondre à la problématique en trois blocs. Terminer sur le compromis qualité ↔ robustesse ↔ complexité.")

S("Références", r'''
refs = [("Luo & Mesgarani (2019)", "Conv-TasNet: Surpassing Ideal Time–Frequency Magnitude Masking for Speech Separation, IEEE/ACM TASLP — arXiv:1809.07454"),
 ("van den Oord et al. (2016)", "WaveNet: A Generative Model for Raw Audio — arXiv:1609.03499"),
 ("Cosentino et al. (2020)", "LibriMix: An Open-Source Dataset for Generalizable Speech Separation — arXiv:2005.11262"),
 ("Kolbæk et al. (2017)", "Multitalker Speech Separation with Utterance-Level Permutation Invariant Training"),
 ("Le Roux et al. (2019)", "SDR — Half-baked or Well Done? (SI-SDR)"),
 ("Checkpoint", "huggingface.co/JorisCos/ConvTasNet_Libri2Mix_sepclean_8k (Asteroid)"),
 ("Données", "LibriSpeech (openslr.org/12) · ESC-50 (Piczak, 2015) · FLEURS (Conneau et al., 2022)")]
slide(None, "Références", row(text(*[f"- <b>{a}</b> — {b}" for a, b in refs], size=19)))
''', "Slide de référence.")

S("Annexe · résultats publiés", r'''
body = row(col(img(A_ART / "convtasnet_table4.png", height=470, src="Luo & Mesgarani (2019), Table IV — WSJ0-2mix")),
           col(img(A_ART / "librimix_table4.png", height=220, src="Cosentino et al. (2020), Table 4"),
               img(A_ART / "convtasnet_table5_3voix.png", height=200, src="Article, Table V — modèle à 3 sorties (WSJ0-3mix)"),
               text("Notre mesure : <b>14,91 dB</b> sur 500 mélanges LibriSpeech test-clean de 3 s : ordre de grandeur, pas une reproduction.", size=17)))
slide(None, "Annexe — Résultats publiés de référence", body)
''', "Annexe pour les questions (positionnement, modèle à 3 sorties).")

# ============================================================================ contrôle
code(r'''
d = C1.sdri.to_numpy(); rng = np.random.default_rng(2026)
lo, hi = np.percentile(rng.choice(d, size=(1000, len(d)), replace=True).mean(axis=1), [2.5, 97.5])
agg = C2.groupby("sir_db")[["sisdr2", "sdri2"]].mean(); c4 = C4.groupby(["gain", "delay_ms"]).gain_vs_echo_input.mean()
g = L1.groupby(["category", "snr_db"]).voice_sdri.mean(); m3 = L3.groupby("dataset").sdri.mean(); cnt = L22.classification_recomputed.value_counts()
l2 = L2.groupby("beta")[["max_abs_corr_s3", "best_group_sisdr"]].mean().rename(columns={"max_abs_corr_s3": "corr_s3", "best_group_sisdr": "group_sisdr"})
checks = {"C1 moyenne": (d.mean(), 14.91), "C1 IC bas": (lo, 14.66), "C1 IC haut": (hi, 15.15), "C1 échecs": ((d <= 0).sum(), 2),
  "C2 +20 SI-SDR": (agg.sisdr2[20], 0.85), "C2 +20 SI-SDRi": (agg.sdri2[20], 20.94), "C3": (C3.sisdr_voice.mean(), 32.31),
  "C3 frac": (C3.secondary_energy_fraction.mean(), 0.028), "C4 .8/50": (c4[(0.8, 50)], -0.50), "C4 .8/200": (c4[(0.8, 200)], -0.61), "C4 .5/200": (c4[(0.5, 200)], 6.42),
  "L1 train max": (g["train"].max(), 5.99), "L1 gauss min": (g["gaussian"].min(), 3.09), "L2 corr3 b0.5": (l2.corr_s3[0.5], 0.413), "L2 corr3 b2": (l2.corr_s3[2.0], 0.910),
  "L2 groupe b1": (l2.group_sisdr[1.0], 6.115), "L2.2 2+1": (cnt["2+1"], 349), "L2.2 frac": (cnt["Répartition fractionnaire"], 203),
  "L3 EN": (m3["LibriSpeech_EN"], 14.82), "L3 FR": (m3["FLEURS_FR"], 14.60), "Params": (PAR.parametres.sum(), 5050545),
  "CPU 3s": (CPU.set_index("duree_s").loc[3, "temps_median_s"], 1.192), "NMF": (NMF.loc["NMF", "sdri_moyenne"], -1.13), "TasNet": (NMF.loc["Conv-TasNet", "sdri_moyenne"], 17.57),
  "Bruit TasNet 10": (BRUIT[(BRUIT.snr_db == 10) & (BRUIT.methode == "Conv-TasNet")].sisdr_voix.mean(), 13.95)}
bad = {k: round(float(v), 3) for k, (v, ref) in checks.items() if abs(float(v) - ref) > (0.006 if abs(ref) < 100 else 0.5)}
print(f"{len(checks) - len(bad)}/{len(checks)} valeurs conformes au rapport."); assert not bad, bad
''', "skip")


def build():
    assert hashlib.md5(REPORT.read_bytes()).hexdigest() == REPORT_MD5
    nb = nbformat.v4.new_notebook(cells=cells)
    nb.metadata.update({"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                        "title": "Conv-TasNet — soutenance détaillée"})
    ExecutePreprocessor(timeout=900, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(HERE)}})
    nbformat.write(nb, HERE / f"{NAME}.ipynb")
    c = Config()
    for k, v in dict(reveal_url_prefix="vendor/reveal.js", reveal_theme="white", reveal_transition="fade", reveal_width="1280",
                     reveal_height="720", reveal_number="c/t", reveal_scroll=True, jquery_url="vendor/jquery.min.js",
                     require_js_url="vendor/require.min.js", exclude_input=True, exclude_input_prompt=True,
                     exclude_output_prompt=True).items():
        setattr(c.SlidesExporter, k, v)
    body, _ = SlidesExporter(config=c).from_notebook_node(nb)
    body = re.sub(r"<script[^>]*mathjax[^>]*>.*?</script>", "", body, flags=re.S | re.I)
    body = re.sub(r'<script type="module">\s*import mermaid.*?</script>', "", body, flags=re.S)
    body = re.sub(r"<!-- Load mathjax -->.*?<!-- End of mathjax configuration -->", "", body, flags=re.S)
    body = body.replace("<head>", "<head>\n<script>window.MathJax={Hub:{getAllJax:function(){return null},Rerender:function(){}}};</script>", 1)
    (HERE / f"{NAME}.html").write_text(body, encoding="utf-8")
    audios = len(re.findall(r'<audio[^>]*src="data:audio/wav;base64,.{100}', body))
    ext = re.findall(r'(?:src|href)="https?://[^"]+', body)
    assert "highlight hl-ipython" not in body, "code visible"
    print(f"{len(notes_md)} slides · {audios} audios · ressources externes : {ext}")
    lines = ["# Notes orales — version détaillée", "", "*Iyed Dammak · Melek Ben Amor*", "",
             "Support : `presentation_Conv_TasNet_detaillee.html` (`S` : vue orateur). Version sans contrainte de durée, "
             "qui suit le rapport partie par partie ; pour une soutenance de 10 min, sauter les slides marquées « détail » "
             "ou utiliser la version courte `../secondaire_10min/`.", ""]
    for i, (t, n) in enumerate(notes_md, 1):
        lines += [f"## {i}. {t}", "", n, ""]
    (HERE / "notes_orales.md").write_text("\n".join(lines), encoding="utf-8")
    assert hashlib.md5(REPORT.read_bytes()).hexdigest() == REPORT_MD5
    print("Rapport inchangé.")


if __name__ == "__main__":
    build()
