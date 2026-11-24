"""Soutenance SECONDAIRE (10 min) : version condensée de la soutenance principale (../principale_detaillee/).

Sources : texte (condensé) des cellules Markdown du rapport, figures / tableaux / écoutes extraits
de ses sorties (`extraire_rapport.py`), CSV de `../../results/`, captures d'articles et compléments
(`assets/articles`, `assets/complements`).
Usage : python "soutenance/secondaire_10min/extraire_rapport.py" puis python "soutenance/secondaire_10min/build_presentation.py"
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
NAME = "presentation_Conv_TasNet_10min"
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
# Soutenance (10 min) — Conv-TasNet : performances, robustesse et limites

**Iyed Dammak · Melek Ben Amor** — Master MVA, ENS Paris-Saclay

Version **10 minutes** (19 slides chronométrées + références + 3 annexes), inspirée de la version détaillée `../principale_detaillee/`.
Diaporama : `presentation_Conv_TasNet_10min.html` (← / → ; `S` : notes et minuteur ; `F` : plein écran).
Cellules de code masquées : elles relisent les sorties du rapport, les CSV de `../../results/` et les écoutes vérifiées ; aucune campagne n'est relancée.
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

# ============================================================================ SLIDES (version 10 min)
S("Titre [10 s]", r'''
body = row(colw("56%",
  '<div style="font-size:20px;color:#6B7280">Master MVA — ENS Paris-Saclay · 2026-2027</div>'
  '<div style="font-size:19px;color:#6B7280;margin-top:6px">Traitement du signal et apprentissage profond : applications industrielles<br/>Enseignant : Thomas Courtat</div>'
  '<div style="font-size:28px;font-weight:700;margin-top:16px">Iyed Dammak · Melek Ben Amor</div>',
  '<div style="margin-top:20px">' + take("Question : <b>que vaut</b> un séparateur neuronal de voix, <b>où casse-t-il</b>, et <b>à quel coût</b> ?") + "</div>"),
  colw("40%", cards([au(12, 2, "▶ Un micro, deux voix")]), img(A_ART / "convtasnet_fig1.png", height=300, src="Luo & Mesgarani (2019), Fig. 1"), align="center"))
slide(None, "Séparation monaurale de sources audio<br/>avec Conv-TasNet", body)
''', "★ Lancer le mélange (3 s) pendant la phrase d'accroche : « deux personnes, un seul micro : peut-on rendre à chacun sa voix ? » Annoncer les trois questions : performance, limites, coût.")

S("Problème et objectifs [30 s]", r'''
v = [sf.read(R / f"c12_aud{k}.wav")[0] for k in (0, 1, 2)]
fig, axes = plt.subplots(3, 1, figsize=(6.2, 3.6), sharex=True)
for ax, s, c, l in zip(axes, v, [BLUE, ORANGE, NAVY], ["$s_1$", "$s_2$", "$y$"]):
    ax.plot(np.arange(len(s)) / 8000, s, color=c, lw=.5); ax.set_yticks([]); ax.spines["left"].set_visible(False)
    ax.set_ylabel(l, rotation=0, fontsize=20, color=c, labelpad=18, va="center")
axes[-1].set_xlabel("Temps (s)")
left = col(eq(r"y(t)=s_1(t)+s_2(t)", 26), text("mais pour <b>tout</b> h :", size=17), eq(r"y=(s_1+h)+(s_2-h)", 24, RED),
  text("Une observation, deux inconnues : problème <b>sous-déterminé</b> → il faut un <b>a priori</b> sur les sources, que Conv-TasNet <b>apprend</b>.",
       "<b>Objectifs</b> : comprendre le modèle · quantifier ses performances · trouver ses limites · le comparer à la NMF.", size=17))
slide(1, "Un micro, deux voix : une infinité de solutions", two(left, fig_html(fig, height=330), "46%", "52%"))
''', "Pointer l'équation rouge : n'importe quelle part peut passer d'une voix à l'autre. D'où l'a priori appris. Annoncer les 4 objectifs = le plan.")

S("Données et protocole [20 s]", r'''
t = tab(["Base", "Rôle"], [["<b>LibriSpeech</b> test-clean", "mélanges de 2 voix (domaine nominal)"], ["<b>LibriMix</b>", "corpus d’entraînement du checkpoint (référence)"],
  ["<b>ESC-50</b> + bruit blanc", "robustesse au bruit"], ["<b>FLEURS</b> (fr)", "généralisation à une autre langue"]], size=17)
left = col(t, text("<b>Mélanges synthétiques</b> : on connaît les vraies sources → métrique objective. Prétraitement unique : mono, <b>8 kHz</b>, <b>3 s</b>, normalisation RMS, "
  "puissances relatives contrôlées (SIR, SNR). <b>Un seul facteur modifié à la fois</b>, graines fixées.", size=17))
slide(2, "Des mélanges synthétiques pour connaître la vérité terrain", two(left, img(R / "c11_img0.png", height=380, cap="Voix 1, voix 2, mélange, bruit de train, mélange bruité"), "48%", "50%"))
''', "Aller vite : la clé est qu'on connaît les références, et qu'on ne change qu'un facteur à la fois.")

S("Métriques : candidates et test A [35 s]", r'''
cand = tab(["Métrique", "Ce qu’elle mesure", "Gain ?"], [["MSE", "erreur absolue", "<b style='color:#DC2626'>sensible</b>"], ["SNR", "erreur relative (dB)", "<b style='color:#DC2626'>sensible</b>"],
  ["Cosinus", "alignement signé", "invariant"], ["<b>SI-SDR</b>", "projection / résidu (dB)", "<b style='color:#10B981'>invariante</b>"], ["PESQ", "qualité perçue", "complément"]], size=15)
testA = tab(["Signal", "SNR", "SI-SDR"], [["x = s + 0,2v", "13,98", "13,99"], ["0,5·x", "<b style='color:#DC2626'>5,86</b>", "<b style='color:#10B981'>13,99</b>"],
  ["−x", "<b style='color:#DC2626'>−6,07</b>", "<b style='color:#10B981'>13,99</b>"], ["s + 0,6v", "4,44", "<b>4,46</b>"]], size=15)
left = col(steps(0), text("<b>Démarche</b> : lister les candidates, écrire ce qu’un bon critère <b>doit</b> vérifier, puis le <b>tester</b>. "
  "Exigence : ignorer un changement de volume (le modèle sort un gain arbitraire), pénaliser les interférences.", size=17), cand)
right = col(steps(2), text("<b>Test A</b> : même forme d’onde, gain ou polarité changés, puis plus d’interférence.", size=16), testA,
  box("Observation", text("La SI-SDR reste à 13,99 dB quand on change le volume, le SNR s’effondre ; elle ne baisse qu’avec une vraie interférence.", size=16), GREEN))
slide(3, "Choisir une métrique : on a testé les candidates avant de choisir", two(left, right, "50%", "48%"))
''', "C'est la démarche que je veux montrer : on n'a pas pris la SI-SDR par convention. Lire le test A : SNR rouge, SI-SDR verte.")

S("Métriques : SI-SDR, test C, décision [25 s]", r'''
fig, ax = plt.subplots(figsize=(4.4, 3.0))
s = np.array([1.0, 0.0]); sh = np.array([0.82, 0.5]); p = np.dot(sh, s) * s
ax.annotate("", s * 1.15, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color=NAVY)); ax.text(1.0, -0.12, "$s$", fontsize=18, color=NAVY)
ax.annotate("", sh, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color=BLUE)); ax.text(0.55, 0.47, r"$\hat s$", fontsize=18, color=BLUE)
ax.annotate("", p, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=4, color=GREEN)); ax.text(0.3, -0.12, "$p$", fontsize=16, color=GREEN)
ax.annotate("", sh, p, arrowprops=dict(arrowstyle="-|>", lw=2.5, color=RED)); ax.text(0.85, 0.22, "$e$", fontsize=18, color=RED)
ax.set(xlim=(-.1, 1.3), ylim=(-.2, .6), aspect="equal"); ax.axis("off")
left = col(fig_html(fig, height=200), eq(r"\mathrm{SI\text{-}SDR}=10\log_{10}\frac{\|p\|^2}{\|e\|^2}", 20),
  eq(r"\mathrm{SI\text{-}SDRi}=\mathrm{SI\text{-}SDR}(s,\hat s)-\mathrm{SI\text{-}SDR}(s,y)", 17),
  text("Ordre des sorties arbitraire → <b>meilleur appariement</b> π*.", size=16))
right = col(text("<b>Test C</b> : trois perturbations au même rapport de 5 dB → SI-SDR ≈ 5 dB pour toutes, mais PESQ de <b>1,46</b> (bruit blanc) à <b>2,73</b> (train).", size=16),
  cards([au(25, 1, "bruit blanc · 5 dB", "PESQ 1,46", RED), au(25, 2, "train · 5 dB", "PESQ 2,73", GREEN)], cols=2),
  box("Décision", text("<b>SI-SDR</b> (qualité) + <b>SI-SDRi</b> (gain), après appariement ; PESQ et écoute en complément perceptif.", size=17), GREEN))
slide(3, "Même SI-SDR ≠ même perception : SI-SDR + SI-SDRi, avec l’écoute", two(left, right, "46%", "52%"))
''', "Projection : p = bonne voix, e = erreur. ★ Écouter bruit blanc puis train à 5 dB : même SI-SDR, perception très différente. Décision.")

S("Conv-TasNet : représentation apprise [30 s]", r'''
left = col(img(A_ART / "convtasnet_fig1.png", height=330, src="Luo & Mesgarani (2019), Fig. 1"),
  eq(r"W=\mathrm{Conv1D}_U(y),\quad D_i=M_i\odot W,\quad \hat s_i=\mathrm{Dec}(D_i)", 18))
right = col(text("Au lieu d’une STFT fixe, l’<b>encodeur apprend</b> 512 filtres de 2 ms ; le séparateur prédit <b>un masque par voix</b> ; le décodeur revient aux formes d’onde.", size=17),
  img(A_COMP / "filtres_encodeur.png", width=600, cap=f"Filtres réels de notre checkpoint : {fr(COMP['filtres_pct_sous_1khz'], 0)} % ont leur pic sous 1 kHz"),
  box("Intuition", text("Le réseau <b>redécouvre</b> un banc de filtres fréquentiel, plus dense là où vit la voix (F0, 1ers formants). "
                         "Notre checkpoint : encodeur <b>linéaire</b>, masques ReLU <b>non bornés</b> (≠ article).", size=15), PURPLE))
slide(4, "Conv-TasNet : masquer une représentation apprise", two(left, right, "47%", "51%"))
''', "Montrer la Fig. 1 puis nos vrais filtres : diagonale fréquentielle, très dense sous 1 kHz. Point technique honnête : pas de ReLU d'encodeur dans notre checkpoint.")

S("Dilatations, PIT, checkpoint [25 s]", r'''
rf = COMP["tcn"]["champ_receptif_ms"]
left = col(img(A_COMP / "champ_receptif.png", height=260),
  text(f"Noyaux de taille 3, dilatations 1, 2, 4… : <b>{fr(rf / 1000)} s</b> de contexte au lieu de 50 ms, à coût égal (= configuration optimale de l’article).", size=16))
right = col(eq(r"\mathcal{L}_{\mathrm{PIT}}=\min_{\pi\in S_2}\ \frac{1}{2}\sum_i -\mathrm{SI\text{-}SNR}(s_i,\hat s_{\pi(i)})", 18),
  text("Ordre des sorties libre : on optimise le meilleur appariement.", size=16),
  badges([("Libri2Mix", "2 voix propres"), ("8 kHz", "fréquence"), ("2", "sorties fixes"), ("5,05 M", "paramètres")]),
  hypotheses_html(title="Ce que l’entraînement suppose", size=16))
slide(4, "Un contexte de 1,5 s, un ordre libre… et des hypothèses fortes", two(left, right, "50%", "48%"))
''', "Dilatations : contexte long pour suivre une voix. PIT : pas de 'voix 1 = sortie 1'. Montrer la carte des hypothèses : fil rouge de la suite.")

S("Démonstration : cas médian [30 s]", r'''
grid = audio_grid([("Entrée", [au(60, 5, "mélange")]), ("Voix 1", [au(60, 6, "référence", color=NAVY), au(60, 7, "estimation", color=BLUE)]),
                   ("Voix 2", [au(60, 8, "référence", color=NAVY), au(60, 9, "estimation", color=ORANGE)])], small=False)
left = col(text("Cas <b>médian</b> des 500 mélanges (15,19 dB) : représentatif, pas choisi pour être beau.", size=17), grid)
slide(5, "Dans son domaine, ça marche : on l’entend et on le voit", two(left, img(R / "c60_img3.png", width=640, cap="Références, estimations (gain ajusté pour l’affichage) et résidus"), "40%", "58%"))
''', "★ Mélange (2 s), puis estimation 1 et estimation 2 (2 s chacune). Résidus faibles.")

S("C1 : performances et paires difficiles [35 s]", r'''
d = C1.sdri.to_numpy(); rng = np.random.default_rng(2026)
lo, hi = np.percentile(rng.choice(d, size=(1000, len(d)), replace=True).mean(axis=1), [2.5, 97.5])
c = C1.merge(GEN, on="pair_id"); m = c.groupby(pd.qcut(c.ecart_f0, 4), observed=True).sdri.mean()
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
axes[0].hist(d, bins=30, color=BLUE, alpha=.85); axes[0].axvline(d.mean(), color=NAVY, ls="--")
axes[0].text(.03, .95, f"moyenne {fr(d.mean())} dB\nIC95 [{fr(lo)} ; {fr(hi)}]\n{(d <= 0).sum()} échecs / 500", transform=axes[0].transAxes, va="top", fontsize=12)
axes[0].set(xlabel="SI-SDRi par mélange (dB)", ylabel="mélanges", title="C1 : 500 mélanges à SIR 0 dB")
labs = [f"{int(max(i.left, 0))}–{int(i.right)}" + chr(10) + "Hz" for i in m.index]
axes[1].bar(labs, m.values, color=[ORANGE, "#FDBA74", "#93C5FD", BLUE])
for k, v in enumerate(m.values): axes[1].text(k, v + .04, fr(v), ha="center", fontsize=12, fontweight="bold")
axes[1].set(ylim=(14, 15.5), ylabel="SI-SDRi moyenne (dB)", xlabel="écart de F0 entre les voix", title="Voix proches en hauteur = plus difficile")
fig.tight_layout()
dm = c[c.type == "genres mixtes"].sdri.mean() - c[c.type == "même genre"].sdri.mean()
body = col(fig_html(fig, width=1000), row(box("Interprétation", text(
  f"Gain élevé et régulier (médiane {fr(np.median(d))} dB), cohérent avec les 14,76 dB du checkpoint sur Libri2Mix, sans être une reproduction.", size=16), GREEN),
  box("Intuition (exploratoire)", text(f"Paires homme/femme : <b>+{fr(dm)} dB</b>. Deux voix de hauteurs proches occupent les mêmes filtres : moins d’indices pour les masques. "
  "Genre estimé par la F0.", size=16), PURPLE), gap=12))
slide(5, f"{fr(d.mean())} dB en moyenne… et les voix proches sont plus difficiles", body)
''', "Chiffres : 14,91 dB, IC [14,66 ; 15,15], 2 échecs sur 500. Analyse ajoutée : à partir de la F0 de chaque voix, les paires mixtes gagnent ~0,7 dB et l'effet croît avec l'écart de hauteur. Rester prudent : exploratoire.")

S("C2 : voix minoritaire [35 s]", r'''
agg = C2.groupby("sir_db")[["baseline2", "sisdr2", "sdri2"]].mean()
fig, ax = plt.subplots(figsize=(6.0, 3.9))
ax.plot(agg.index, agg.baseline2, "o--", color=GREY, lw=2, label="mélange (avant)")
ax.plot(agg.index, agg.sisdr2, "s-", color=RED, lw=2.5, label="sortie (après)")
ax.fill_between(agg.index, agg.baseline2, agg.sisdr2, color=GREEN, alpha=.15)
for s in (0, 20):
    ax.annotate("", (s, agg.sisdr2[s]), (s, agg.baseline2[s]), arrowprops=dict(arrowstyle="<->", color=GREEN, lw=2))
    ax.text(s + .6, (agg.sisdr2[s] + agg.baseline2[s]) / 2, f"gain\n{fr(agg.sdri2[s], 1)} dB", color=GREEN, fontsize=11, fontweight="bold")
ax.set(xlabel="SIR (dB) — la voix 2 s’affaiblit →", ylabel="SI-SDR voix 2 (dB)"); ax.legend(fontsize=11, loc="lower left"); ax.grid(alpha=.2)
def lab(sir, k): return f"{fr(EIDX[f'c2_sir{sir:+d}_sortie{k}.wav']['sisdr'], 1)} dB"
grid = audio_grid([(f"SIR {s:+d}", [ae(f"c2_sir{s:+d}_melange.wav", "mélange"), ae(f"c2_sir{s:+d}_sortie1.wav", "sortie 1", lab(s, 1), BLUE),
                                     ae(f"c2_sir{s:+d}_sortie2.wav", "sortie 2", lab(s, 2), ORANGE)]) for s in (0, 20)], small=False)
right = col(text("Mêmes 500 paires, seul le SIR varie (−10 à +20 dB).", size=16), grid,
  box("Intuition", text(f"À +20 dB, la voix faible gagne <b>{fr(agg.sdri2[20])} dB</b>… mais reste à <b>{fr(agg.sisdr2[20])} dB</b> : le mélange de départ (≈ −SIR) chute plus vite que la sortie. "
  "<b>Gain ≠ qualité</b> : on lit toujours SI-SDR et SI-SDRi ensemble.", size=15), RED))
slide(5, "Une voix minoritaire est très améliorée… mais reste mal reconstruite", two(fig_html(fig, height=340), right, "48%", "50%"))
''', "Message central de la partie 5. Figure : l'écart vert (gain) grandit alors que la qualité (rouge) chute. ★ Écouter sortie 2 à 0 dB puis à +20 dB.")

S("C3 / C4 : voix seule et écho [30 s]", r'''
fig, ax = plt.subplots(figsize=(4.2, 3.2))
bp = ax.boxplot([C4[C4.gain == g].gain_vs_echo_input for g in (0.2, 0.5, 0.8)], tick_labels=["0,2", "0,5", "0,8"], patch_artist=True, showfliers=False)
for b_, c_ in zip(bp["boxes"], [GREEN, ORANGE, RED]): b_.set_facecolor(c_); b_.set_alpha(.5)
ax.axhline(0, color=GREY, lw=1); ax.set(xlabel="intensité α de l’écho", ylabel="gain vs entrée (dB)", title="C4 : 4 500 conditions")
def e(n, k): return EIDX[n].get(k)
grid = audio_grid([
  ("C3 voix seule<br/>(pire cas)", [ae("c3_pire_entree.wav", "entrée"), ae("c3_pire_principale.wav", "sortie principale", f"{fr(e('c3_pire_principale.wav', 'sisdr'), 1)} dB", BLUE),
                                     ae("c3_pire_secondaire.wav", "sortie secondaire", f"{fr(e('c3_pire_secondaire.wav', 'energie'), 0)} % énergie", RED)]),
  ("C4 α = 0,2", [ae("c4_a2_t100_entree.wav", "voix + écho"), ae("c4_a2_t100_principale.wav", "sortie principale", "", BLUE), ae("c4_a2_t100_secondaire.wav", "sortie secondaire", f"{fr(e('c4_a2_t100_secondaire.wav', 'energie'), 0)} %", ORANGE)]),
  ("C4 α = 0,8", [ae("c4_a8_t100_entree.wav", "voix + écho"), ae("c4_a8_t100_principale.wav", "sortie principale", "", BLUE), ae("c4_a8_t100_secondaire.wav", "sortie secondaire", f"{fr(e('c4_a8_t100_secondaire.wav', 'energie'), 0)} %", RED)])])
left = col(badges([(f"{fr(C3.sisdr_voice.mean(), 1)} dB", "C3 : voix préservée"), (f"{fr(C3.secondary_energy_fraction.mean() * 100, 1)} %", "énergie sortie 2"),
                   (f"{fr(C3.secondary_energy_fraction.max() * 100, 0)} %", "pire cas")], GREEN), fig_html(fig, height=260))
right = col(grid, box("Intuition", text("Entraîné à toujours rendre <b>deux voix indépendantes</b>, le modèle ne compte pas les sources et ne sait pas traiter une copie <b>corrélée</b> : "
  "écho fort → gain ≈ 0 dB et ≈ 42 % de la voix dans l’autre sortie. ✘ <i>2 sources</i> ✘ <i>indépendantes</i>", size=15), PURPLE))
slide(6, "2 sorties fixes : pas de comptage des sources, pas de suppression d’écho", two(left, right, "38%", "60%"))
''', "C3 : 32 dB de fidélité, mais jusqu'à 54 % de la voix dans la 2e sortie. C4 : le gain s'effondre avec α. ★ Écouter la sortie secondaire pour α = 0,2 (vide) puis α = 0,8 (contient la voix).")

S("L1 : bruit [30 s]", r'''
from scipy.signal import welch
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.3))
g = L1.groupby(["category", "snr_db"]).voice_sdri.mean().unstack()
for cat, c_, lb in [("train", NAVY, "train"), ("gaussian", RED, "bruit blanc")]:
    axes[0].plot(g.columns, g.loc[cat], "o-", color=c_, lw=2.5, label=lb)
axes[0].set(xlabel="SNR d’entrée (dB)", ylabel="SI-SDRi voix (dB)", title="1 600 mélanges"); axes[0].legend(loc="upper right", fontsize=10)
for path, lb, c_ in [(R / "c81_aud0.wav", "voix", GREEN), (R / "c81_aud1.wav", "train", NAVY), (R / "c81_aud6.wav", "bruit blanc", RED)]:
    x, sr = sf.read(path); f, p = welch(x, fs=sr, nperseg=512); axes[1].plot(f, 10 * np.log10(p / p.max() + 1e-12), color=c_, lw=2, label=lb)
axes[1].set(xlabel="fréquence (Hz)", ylabel="dB (normalisé)", ylim=(-60, 2), title="Où est l’énergie ?"); axes[1].legend(fontsize=10)
fig.tight_layout()
grid = audio_grid([("Train", [au(81, 2, "mélange 5 dB"), au(81, 3, "sortie voix", "16,7 dB", BLUE), au(81, 4, "autre sortie", "", ORANGE)]),
                   ("Bruit<br/>blanc", [au(81, 7, "mélange 5 dB"), au(81, 8, "sortie voix", "6,8 dB", RED), au(81, 9, "autre sortie", "", ORANGE)])])
right = col(grid, box("Intuition (hypothèse)", text("Jamais entraîné à débruiter, le modèle gagne quand même 3–6 dB. Le bruit blanc recouvre <b>toute</b> la bande de la voix ; "
  "le train laisse des zones où la voix domine, que les masques gardent. → Piste : débruiteurs dédiés.", size=15), PURPLE))
slide(6, "Bruit : débruitage partiel, meilleur pour le train que pour le bruit blanc", two(fig_html(fig, width=620), right, "52%", "46%"))
''', "Train : 4,5–6 dB de gain, bruit blanc : 3,1–4,2 dB, à tous les SNR. ★ Écouter les deux sorties voix (16,7 contre 6,8 dB). Spectres = hypothèse explicative, pas une preuve.")

S("L2 : trois voix, graphe de flux [40 s]", r'''
r = L22[L22.reliable]
fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.7))
for ax, b in zip(axes, (0.5, 1.0, 2.0)):
    w = r[r.beta == b][[f"where{i}{j}" for i in (1, 2) for j in (1, 2, 3)]].mean().to_numpy().reshape(2, 3)
    flow_graph(ax, w, f"β = {fr(b, 1)}")
fig.tight_layout()
dom = r.assign(dom=r[["where13", "where23"]].max(axis=1))
fig2, ax2 = plt.subplots(figsize=(5.4, 2.7))
for cls, c_, lb in [("2+1", BLUE, "regroupement 2+1"), ("Répartition fractionnaire", ORANGE, "fractionnaire")]:
    ax2.hist(dom[dom.classification_recomputed == cls].dom, bins=20, range=(50, 100), alpha=.6, color=c_, label=lb)
ax2.set(xlabel="part de la voix 3 dans sa sortie majoritaire (%)", ylabel="cas"); ax2.legend(fontsize=10)
fig2.tight_layout()
tot = L22.classification_recomputed.value_counts() / len(L22) * 100
body = col(text("y = s₁ + s₂ + β s₃, 200 triples × 3 β = 600 mélanges ; chaque sortie est projetée sur les 3 références (moindres carrés, a posteriori). Flèches = part de chaque voix.", size=16),
  fig_html(fig, width=1150), row(col(fig_html(fig2, height=210)), colw("52%", box("Intuition", text(
  f"Les voix 1 et 2 « possèdent » chacune une sortie ; la voix 3 n’a pas de place. En moyenne elle se partage, mais cas par cas elle est <b>regroupée</b> "
  f"({fr(tot['2+1'], 0)} %) ou <b>coupée en deux</b> ({fr(tot['Répartition fractionnaire'], 0)} %) ; jamais 3 pistes. Quand β grandit, elle vole une sortie.", size=15), PURPLE)), gap=10))
slide(6, "Trois voix, deux sorties : où part chaque voix ?", body)
''', "Graphe de flux : épaisseur = part de la voix. La moyenne 50/50 de la voix 3 cache deux comportements (histogramme) : regroupement 58 %, fragmentation 34 %.")

S("L2 : écouter regroupement et fragmentation [25 s]", r'''
grid = audio_grid([("2+1<br/>t0090", [au(103, 0, "voix 1", color=BLUE), au(103, 1, "voix 2", color=ORANGE), au(103, 2, "voix 3", color=GREEN), au(103, 3, "mélange"), au(103, 4, "sortie 1", color=PURPLE), au(103, 5, "sortie 2", color=PURPLE)]),
                   ("fraction.<br/>t0099", [au(103, 6, "voix 1", color=BLUE), au(103, 7, "voix 2", color=ORANGE), au(103, 8, "voix 3", color=GREEN), au(103, 9, "mélange"), au(103, 10, "sortie 1", color=PURPLE), au(103, 11, "sortie 2", color=PURPLE)])])
fig, axes = plt.subplots(1, 2, figsize=(10, 2.7))
for ax, tid, t_ in zip(axes, ("t0090", "t0099"), ("2+1 — t0090", "fractionnaire — t0099")):
    rr = L22[(L22.triple_id == tid) & (L22.beta == 1.0)].iloc[0]
    flow_graph(ax, np.array([[rr[f"where{i}{j}"] for j in (1, 2, 3)] for i in (1, 2)]), t_)
fig.tight_layout()
body = col(fig_html(fig, height=230), grid, box("Ce qu’on entend", text("<b>2+1</b> : une sortie contient deux voix entières. <b>Fractionnaire</b> : la voix 3 est audible dans les deux sorties.", size=15), PURPLE))
slide(6, "Écouter un regroupement et une fragmentation (β = 1)", body)
''', "★ Écouter sortie 1 du 2+1 (deux voix), puis sortie 1 et 2 du fractionnaire (voix 3 dans les deux). Transition : pourquoi ne pas re-séparer ces sorties ?")

S("L2.3 : séparation récursive [40 s]", r'''
def node(k, lab, val="", c_=NAVY): return au(116, k, lab, val, c_)
arrow = '<div style="font-size:28px;color:#9CA3AF;align-self:center">→</div>'
def stack(*items): return '<div style="display:flex;flex-direction:column;gap:5px;justify-content:center">' + "".join(items) + "</div>"
tree = ('<div class="cards small" style="display:flex;gap:5px;align-items:center">' + stack(node(3, "mélange 3 voix"))
        + arrow + stack(node(4, "étage 1 · ŷ₁", "≈ v1 + ½ v3", BLUE), node(5, "étage 1 · ŷ₂", "≈ v2 + ½ v3", ORANGE))
        + arrow + stack(node(6, "u₁₁", "v3 (0,67)", GREEN), node(7, "u₁₂", "v1 (0,98)", BLUE), node(8, "u₂₁", "v3 (0,67)", GREEN), node(9, "u₂₂", "v2 (0,97)", ORANGE))
        + arrow + stack(node(12, "voix 3 · auto", "u₁₁+u₂₂ : −0,9 dB", RED), node(15, "voix 3 · oracle", "u₁₁+u₂₁ : 7,0 dB", GREEN)) + "</div>")
right = col(tab(["Fusion", "V1", "V2", "V3", "Moy."], [["auto", "14,07", "6,84", "<b style='color:#DC2626'>−0,92</b>", "6,66"], ["oracle", "14,07", "11,88", "<b style='color:#10B981'>7,04</b>", "<b>11,00</b>"]], size=15),
  box("Intuition", text("Chaque sortie « voix + moitié de la 3e » redevient un mélange <b>à deux sources</b> : le modèle sait le séparer. Mais les deux moitiés de la voix 3 n’ont "
  "<b>pas d’identité commune</b> : enveloppe et spectre ne disent pas « qui parle ». Coût ×3.", size=15), PURPLE),
  '<span class="warn">Exploratoire : 1 cas choisi a posteriori (t0197)</span>')
slide(6, "Re-séparer chaque sortie : les fragments sont là, le regroupement échoue", two(col(tree), right, "62%", "36%"))
''', "Contribution exploratoire. ★ Écouter u11 (moitié de la voix 3), u12 (voix 1 propre), puis voix 3 auto contre oracle. Oracle +4,3 dB en moyenne, +8 dB sur la voix 3 : le verrou est le regroupement (piste : embedding de locuteur).")

S("L3 : généralisation [20 s]", r'''
m = L3.groupby("dataset").sdri.mean()
left = col(img(R / "c122_img0.png", width=560, cap="200 mélanges par corpus, mêmes conditions"),
  badges([(f"{fr(m['LibriSpeech_EN'])} dB", "anglais"), (f"{fr(m['FLEURS_FR'])} dB", "français"), ("−0,22 dB", "Δ, IC95 [−0,83 ; +0,43]")]))
right = col(audio_grid([("FR", [au(124, 7, "mélange"), au(124, 8, "sortie 1", color=BLUE), au(124, 9, "sortie 2", color=ORANGE)])]),
  box("Intuition", text("Le modèle exploite la structure acoustique d’un mélange de deux voix, largement indépendante de la langue. "
  "Généraliser aux <b>données</b> ✔ ≠ généraliser à la <b>tâche</b> ✘.", size=15), GREEN),
  text("Langue, micros et locuteurs changent ensemble : pas d’effet causal établi.", size=14))
slide(6, "Nouvelle langue : la séparation tient — nouvelle tâche : non", two(left, right, "54%", "44%"))
''', "IC contient 0 : pas de différence nette. Phrase-clé de la partie 6 : données ≠ tâche.")

S("Complexité [30 s]", r'''
r3 = CPU.set_index("duree_s").loc[3]
fig, ax = plt.subplots(figsize=(5.8, 3.7))
ax.plot(CPU.duree_s, CPU.temps_median_s, "o-", color=BLUE, lw=2.5, label="Conv-TasNet (CPU)")
ax.plot([0, 30], [0, 30], "--", color=RED, lw=1.5, label="temps réel (RTF = 1)")
ax.set(xlabel="durée audio (s)", ylabel="temps d’inférence (s)", ylim=(0, 16)); ax.legend(loc="upper left")
left = col(badges([(f"{PAR.parametres.sum() / 1e6:.2f} M".replace(".", ","), "paramètres"), (fr(MACS.conv_GMACs_par_s.mean()), "GMACs / s audio"),
                   (f"{fr(r3.temps_median_s, 3)} s", "pour 3 s"), (fr(r3.RTF, 3), "RTF"), (f"{r3.RSS_pic_MiB:.0f} Mio", "pic mémoire")]),
  box("Interprétation", text("Plus rapide que le temps réel <b>sur un clip</b>. Mais <b>non causal</b> (1,5 s de contexte) : pas de streaming faible latence ; "
  "la version causale de l’article tombe à <b>10,6 dB</b> (contre 15,3).", size=16), ORANGE), text("Mesures CSV de la campagne CPU ; dépendent du matériel.", size=13))
slide(7, "5 M de paramètres, RTF ≈ 0,4… mais pas un système temps réel", two(left, fig_html(fig, height=330), "50%", "48%"))
''', "Poids petits (19 Mio) mais ≈ 5 GMACs/s. RTF 0,4 ≠ latence : le modèle attend 1,5 s de contexte.")

S("NMF [30 s]", r'''
nm, ct = NMF.loc["NMF"], NMF.loc["Conv-TasNet"]
fig, ax = plt.subplots(figsize=(5.2, 3.6))
ax.scatter([nm.temps_moyen_s], [nm.sdri_moyenne], s=380, color=ORANGE, zorder=3); ax.scatter([ct.temps_moyen_s], [ct.sdri_moyenne], s=380, color=BLUE, zorder=3)
ax.annotate(f"NMF\n{fr(nm.sdri_moyenne)} dB · {fr(nm.temps_moyen_s, 3)} s", (nm.temps_moyen_s, nm.sdri_moyenne), xytext=(15, 18), textcoords="offset points", fontsize=12, color=ORANGE)
ax.annotate(f"Conv-TasNet\n{fr(ct.sdri_moyenne)} dB · {fr(ct.temps_moyen_s)} s", (ct.temps_moyen_s, ct.sdri_moyenne), xytext=(-170, -8), textcoords="offset points", fontsize=12, color=BLUE)
ax.axhline(0, color=GREY, lw=1); ax.set(xlim=(0, 1.1), ylim=(-5, 22), xlabel="temps par mélange de 3 s (s)", ylabel="SI-SDRi (dB)")
left = col(eq(r"|\mathrm{STFT}(y)|\approx WH,\ \ W,H\geq 0", 20),
  text("Bases spectrales W × activations H, regroupées en 2 voix par K-means (aveugle), puis masques de Wiener.", size=16),
  cards([au(144, 3, "NMF · voix 1", color=ORANGE), au(144, 4, "Conv-TasNet · voix 1", color=BLUE)], cols=2),
  box("Intuition", text("La NMF minimise une erreur <b>spectrale</b>, pas une erreur de séparation : une base peut appartenir aux deux voix.", size=15), PURPLE))
slide(8, "NMF : ≈ 5× plus rapide… mais ne sépare pas les voix", two(left, fig_html(fig, height=320), "50%", "48%"))
''', "Mêmes 3 mélanges : NMF −1,1 dB, Conv-TasNet +17,6 dB. ★ Écouter NMF puis Conv-TasNet. Nuance : NMF aveugle, petit échantillon.")

S("Conclusion [30 s]", r'''
d = C1.sdri.mean()
def cb(t, items, c): return box(t, text(*[f"- {i}" for i in items], size=17), c)
body = row(
  colw("31%", cb("✔ Efficace", [f"{fr(d)} dB sur 500 mélanges", "≫ NMF aveugle (−1,1 dB)", "tient en français (14,6 dB)"], GREEN),
              cb("⚖ Coût", ["5 M param., ≈ 5 GMACs/s", "RTF 0,4, non causal"], ORANGE)),
  colw("33%", cb("✘ Spécialiste", ["voix minoritaire : gain ≠ qualité", "écho fort, bruit blanc", "3 voix : regroupe ou fragmente", "récursion : regroupement difficile"], RED),
              cb("→ Pistes (non testées)", ["sorties adaptatives", "bruit / réverbération à l’entraînement", "regroupement par identité vocale"], PURPLE)),
  colw("31%", hypotheses_html({"exactement 2 sources": "ko", "sources indépendantes": "ko", "des voix propres": "partiel", "domaine LibriSpeech": "ok"}, "Hypothèses d’entraînement", 16)))
slide(9, "Excellent séparateur de deux voix… pas un séparateur universel", col(body, take("Choisir selon l’application : <b>qualité ↔ robustesse ↔ complexité</b>.")))
''', "Répondre à la question du début en trois blocs, montrer la carte finale. Phrase de fin : le bon modèle est celui qui respecte les contraintes de l'application. Merci.")

S("Références", r'''
refs = [("Luo & Mesgarani (2019)", "Conv-TasNet — IEEE/ACM TASLP, arXiv:1809.07454"), ("van den Oord et al. (2016)", "WaveNet — arXiv:1609.03499"),
 ("Cosentino et al. (2020)", "LibriMix — arXiv:2005.11262"), ("Kolbæk et al. (2017)", "Utterance-level PIT"), ("Le Roux et al. (2019)", "SDR — half-baked or well done?"),
 ("Checkpoint", "JorisCos/ConvTasNet_Libri2Mix_sepclean_8k (Asteroid)"), ("Données", "LibriSpeech · ESC-50 · FLEURS")]
slide(None, "Références", row(text(*[f"- <b>{a}</b> — {b}" for a, b in refs], size=20)))
''', "Hors chronomètre.")

S("Annexe A1 — C5 réussite et échec", r'''
grid = audio_grid([("Réussite<br/>21,4 dB", [au(60, 0, "mélange"), au(60, 2, "estimation 1", color=BLUE), au(60, 4, "estimation 2", color=ORANGE)]),
                   ("Échec<br/>−1,8 dB", [au(60, 10, "mélange"), au(60, 12, "estimation 1", color=RED), au(60, 14, "estimation 2", color=RED)])], small=False)
slide(None, "Annexe — Meilleur et pire mélange de C1", two(grid, col(img(R / "c60_img1.png", height=240), img(R / "c60_img5.png", height=240)), "42%", "56%"))
''', "Pour une question sur la variabilité.")

S("Annexe A2 — projection pour les 3 β", r'''
slide(None, "Annexe — Matrices de contributions (β = 0,5, 1, 2)", col(img(R / "c98_img0.png", height=180), img(R / "c98_img1.png", height=180), img(R / "c98_img2.png", height=180)))
''', "Pour une question sur la méthode de projection.")

S("Annexe A3 — C4 détaillé", r'''
dry = C4.groupby(["gain", "delay_ms"]).agg(sisdr=("sisdr_dry", "mean"), gv=("gain_vs_echo_input", "mean"), sec=("secondary_energy_fraction", "mean")).reset_index()
t = tab(["α", "τ (ms)", "SI-SDR voix sèche", "gain vs entrée", "énergie sortie 2"], [[fr(r.gain, 1), f"{r.delay_ms:.0f}", fr(r.sisdr), f"<b>{fr(r.gv)}</b>", f"{r.sec * 100:.1f} %"] for r in dry.itertuples(index=False)], size=15)
slide(None, "Annexe — C4, toutes les conditions d’écho", two(t, img(R / "c73_img0.png", width=600), "44%", "54%"))
''', "Pour une question sur le retard de l'écho.")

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
    total, lines = 0, ["# Notes orales — soutenance de 10 min", "", "*Iyed Dammak · Melek Ben Amor*", "",
             "Support : `presentation_Conv_TasNet_10min.html` (`S` : vue orateur avec minuteur). ★ = écoute à jouer (2–3 s, couper ensuite). "
             "Durée cible ≈ 9 min 30 s ; les annexes ne sont montrées qu'en réponse aux questions.", "",
             "| # | Slide | Durée | Fin à |", "|---|---|---|---|"]
    rows, body = [], []
    for i, (t, n) in enumerate(notes_md, 1):
        m = re.search(r"\[(\d+) s\]", t)
        dur = int(m.group(1)) if m else 0; total += dur
        name = re.sub(r"\s*\[\d+ s\]", "", t)
        rows.append(f"| {i} | {name} | {dur} s | {total // 60}:{total % 60:02d} |" if dur else f"| {i} | {name} | — | — |")
        body += [f"## {i}. {name}" + (f" — {dur} s (fin à {total // 60}:{total % 60:02d})" if dur else ""), "", n, ""]
    assert total <= 585, f"Durée prévue trop longue : {total} s"
    lines += rows + ["", f"**Total prévu : {total // 60} min {total % 60:02d} s.**", ""] + body
    lines += ["## Questions probables", "",
              "| Question | Réponse courte | Support |", "|---|---|---|",
              "| Pourquoi 14,91 et pas 14,76 dB ? | Mélanges différents (3 s, test-clean) : ordre de grandeur, pas une reproduction. | slide C1 |",
              "| Pourquoi la SI-SDR ? | Invariante au gain (sorties à gain ≈ 2·10⁴), sensible aux interférences ; PESQ en complément. | slides métriques |",
              "| Variabilité, échecs ? | 2 échecs / 500 ; voir meilleur et pire mélange. | Annexe A1 |",
              "| Comment est faite la projection ? | Moindres carrés des sorties sur les 3 références, R² 0,84–0,87, 92 % de cas fiables. | Annexe A2 |",
              "| Effet du retard de l'écho ? | Utile à α ≤ 0,5, plus à α = 0,8. | Annexe A3 |",
              "| Comment séparer 3 voix ? | Modèle à 3 sorties (article : 12,7 dB sur WSJ0-3mix) ou regroupement par identité vocale. | slide récursion |", ""]
    (HERE / "notes_orales.md").write_text("\n".join(lines), encoding="utf-8")
    assert hashlib.md5(REPORT.read_bytes()).hexdigest() == REPORT_MD5
    print("Rapport inchangé.")


if __name__ == "__main__":
    build()
