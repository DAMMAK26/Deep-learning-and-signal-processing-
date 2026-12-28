"""Soutenance (10 min) : 12 slides chronométrées, style des cours (Beamer), références et 12 annexes.

Sources : texte (condensé) des cellules Markdown du rapport, figures / tableaux / écoutes extraits
de ses sorties (`extraire_rapport.py`), CSV de `../results/`, captures d'articles et compléments
(`assets/articles`, `assets/complements`).
Usage : python "soutenance/extraire_rapport.py" puis python "soutenance/build_presentation.py"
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
ROOT = HERE.parent  # racine du dépôt
NAME = "presentation_Conv_TasNet"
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

Version **10 minutes, style du cours** (12 slides chronométrées + références + 12 annexes).
Diaporama : `presentation_Conv_TasNet.html` (← / → ; `S` : notes et minuteur ; `F` : plein écran).
Cellules de code masquées : elles relisent les sorties du rapport, les CSV de `../results/` et les écoutes vérifiées ; aucune campagne n'est relancée.
""", "skip")

code(r'''
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import numpy as np, pandas as pd, soundfile as sf
import matplotlib.pyplot as plt
from pres_utils import *
import pres_utils
pres_utils.PARTS = ["Intro", "Problème", "Métrique", "Modèle", "Performances", "Limites", "Coût", "Bilan"]

# ---- style « cours » (Beamer : Palatino, titre indigo, carré cyan, puces cyan, pied de page n/N)
import io
CYAN, INDIGO, INK = "#5BBFD6", "#2A2E7F", "#1A1A1A"
SHORT = "Séparation de sources avec Conv-TasNet"
TOTAL = __TOTAL__
plt.rcParams.update({"mathtext.fontset": "cm"})
_eq = eq
def eq(latex, size=26, color=None):
    return _eq(latex, size, color or INK)
STYLE = f"""<style>
.pz.cours {{ font-family:'Palatino Linotype','Book Antiqua',Palatino,'TeX Gyre Pagella',serif; color:{INK}; position:relative; padding:0 18px 26px 18px; height:668px; }}
.pz.cours .hd {{ display:flex; align-items:stretch; border-bottom:1.5px solid #3A3A3A; margin:0 -18px 4px -18px; height:54px; }}
.pz.cours .hd .sq {{ width:30px; background:{CYAN}; margin-right:16px; flex:none; }}
.pz.cours .hd h2.t {{ font-family:inherit; font-weight:400; color:{INDIGO}; font-size:31px; margin:0; align-self:center; line-height:1.1; }}
.pz.cours .txt {{ font-family:inherit; }}
.pz.cours .txt ul {{ padding-left:26px; }}
.pz.cours li::marker {{ color:{CYAN}; font-size:1.15em; }}
.pz.cours b {{ color:{INDIGO}; font-weight:600; }}
.pz.cours .take {{ background:#EAF6FA; color:{INDIGO}; border-left:6px solid {CYAN}; border-radius:2px; font-family:inherit; }}
.pz.cours .take b {{ color:{INDIGO}; font-weight:700; }}
.pz.cours .badge {{ background:#EAF6FA; border-radius:4px; font-family:inherit; }}
.pz.cours .badge b {{ color:{INDIGO} !important; }}
.pz.cours table.tb {{ font-family:inherit; }}
.pz.cours table.tb th {{ background:#EAF6FA; color:{INDIGO}; font-weight:600; }}
.pz.cours .box {{ border-left-color:{CYAN} !important; background:#F4FAFC; border-radius:2px; font-family:inherit; }}
.pz.cours .card {{ border-radius:4px; }}
.pz.cours .cap, .pz.cours .src {{ font-family:inherit; }}
.pz.cours .warn {{ background:none; color:{INK}; font-style:italic; font-weight:400; font-size:15px; padding:0; }}
.pz.cours .ft {{ position:absolute; left:14px; bottom:4px; display:flex; gap:26px; font-size:13px; color:{INDIGO}; }}
.reveal .slides section:has(.pz.sec) {{ background:{CYAN}; }}
.pz.sec {{ width:1240px; height:700px; background:{CYAN}; display:flex; align-items:center; justify-content:center;
           font-family:'Palatino Linotype','Book Antiqua',Palatino,serif; color:white; font-size:50px; font-weight:700; text-align:center; line-height:1.2; }}
.pz.tt {{ flex-direction:row; padding:0; overflow:hidden; position:relative; }}
.pz.tt .tl {{ width:62%; display:flex; flex-direction:column; justify-content:center; gap:14px; padding-left:40px; z-index:2; }}
.pz.tt .ttl {{ font-size:40px; color:{INDIGO}; line-height:1.2; }}
.pz.tt .who {{ font-size:25px; color:{CYAN}; margin-top:18px; }}
.pz.tt .crs {{ font-size:17px; color:{CYAN}; line-height:1.4; }}
.pz.tt .mva {{ font-size:20px; color:{CYAN}; margin-top:8px; }}
.pz.tt .globe {{ position:absolute; right:-300px; top:-70px; width:820px; height:820px; border-radius:50%; border:26px solid {CYAN};
                 background-size:cover; background-position:left center; box-sizing:border-box; }}
</style>"""
_N = [0]
import re as _re
_ETAT = {"ok": "robuste", "ko": "non robuste", "partiel": "partiellement robuste"}
_HORS = {"exactement 2 sources": "nombre de sources différent de 2", "sources indépendantes": "sources corrélées (écho)",
         "des voix propres": "voix bruitées", "domaine LibriSpeech": "autre langue (français)"}
def hypotheses_html(states=None, title="Ce que le modèle suppose", size=15):
    if states:
        title = "Robustesse hors des hypothèses d’entraînement"
        items = [f"- {_HORS[h]} : <b>{_ETAT[states[h]]}</b>" for h in pres_utils.HYPOTHESES]
    else:
        items = [f"- {h}" for h in pres_utils.HYPOTHESES]
    return f'<div class="txt" style="font-size:{size}px"><p>{title} :</p></div>' + text(*items, size=size)
def box(title, body, color=None):
    inner = " ".join(_re.findall(r"<p>(.*?)</p>", body, flags=_re.S)) or body
    m = _re.search(r"font-size:(\d+)px", body)
    return text(f"- <b>{title}</b> : {inner}", size=int(m.group(1)) if m else 17)
def slide(part, title, body, sub="", footer=""):
    _N[0] += 1
    sub_html = f'<p class="sub">{sub}</p>' if sub else ""
    head = f'<div class="hd"><span class="sq"></span><h2 class="t">{title}</h2></div>'
    foot = f'<div class="ft"><span>{_N[0]}/{TOTAL}</span><span>{SHORT}</span></div>'
    display(HTML(f'{pres_utils.CSS}{STYLE}<div class="pz cours">{head}{sub_html}{body}{footer}{foot}</div>'))
def section(title):
    _N[0] += 1
    display(HTML(f'{pres_utils.CSS}{STYLE}<div class="pz sec"><div>{title}</div></div>'
                 f'<script>(function(){{var s=document.currentScript.closest("section");if(s)s.setAttribute("data-background-color","{CYAN}");}})();</script>'))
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

# ============================================================================ SLIDES (version courte : 12 slides)
S("Titre [10 s]", r'''
x, sr_ = sf.read(R / "c12_aud2.wav")
fig, ax = plt.subplots(figsize=(6, 6))
ax.specgram(x, NFFT=256, Fs=sr_, noverlap=192, cmap="magma"); ax.set_ylim(0, 4000); ax.axis("off")
buf = io.BytesIO(); fig.savefig(buf, format="png", bbox_inches="tight", pad_inches=0, dpi=110); plt.close(fig)
_N[0] += 1
left = ('<div class="tl"><div class="ttl">Séparation monaurale de sources audio<br/>avec Conv-TasNet</div>'
        + take("Étudier la <b>pertinence</b> du modèle <b>Conv-TasNet</b>")
        + '<div style="width:200px">' + cards([au(12, 2, "▶ Un micro, deux voix")]) + "</div>"
        + '<div class="who">Iyed Dammak · Melek Ben Amor</div>'
        + '<div class="crs">Traitement du signal et apprentissage profond : applications industrielles<br/>Enseignant : Thomas Courtat</div>'
        + '<div class="mva">Master MVA — ENS Paris-Saclay · 2026-2027</div></div>')
globe = f'<div class="globe" style="background-image:url(data:image/png;base64,{b64(buf.getvalue())})"></div>'
display(HTML(f'{pres_utils.CSS}{STYLE}<div class="pz cours tt">{left}{globe}</div>'))
''', "★ Lancer le mélange (3 s) : « deux personnes, un seul micro : peut-on rendre à chacun sa voix ? » Annoncer le but : étudier la pertinence de Conv-TasNet (performances, limites, coût).")

S("Section — Problème et méthode [3 s]", r'''
section("Problème et méthode")
''', "Transition.")

S("Problème et protocole [30 s]", r'''
left = col(eq(r"y(t)=s_1(t)+s_2(t)", 26), text("mais pour <b>tout</b> h :", size=17), eq(r"y=(s_1+h)+(s_2-h)", 24, RED),
  text("- Un problème <b>sous-déterminé</b>", "- Conv-TasNet <b>apprend un a priori</b> sur les sources", size=20))
t = tab(["Base", "Rôle"], [["<b>LibriSpeech</b>", "mélanges de 2 voix"], ["<b>ESC-50</b> + bruit blanc", "bruit"], ["<b>FLEURS</b> (fr)", "autre langue"]], size=18)
right = col(t, text("- <b>Mélanges synthétiques</b> : sources connues → mesure objective", "- <b>Un seul facteur</b> modifié à la fois", size=19))
slide(1, "Un micro, deux voix : le problème et le protocole", two(left, right, "48%", "50%"))
''', "Équation rouge : n'importe quelle part peut passer d'une voix à l'autre → il faut un a priori, appris par Conv-TasNet. Protocole : mélanges synthétiques, donc on connaît la vérité ; un seul facteur à la fois.")

S("Métrique : SI-SDR et SI-SDRi [40 s]", r'''
cand = tab(["Métrique", "Ce qu’elle mesure", "Gain ?"], [["MSE", "erreur absolue", "<b style='color:#DC2626'>sensible</b>"], ["SNR", "erreur relative (dB)", "<b style='color:#DC2626'>sensible</b>"],
  ["Cosinus", "alignement signé", "invariant"], ["<b>SI-SDR</b>", "projection / résidu (dB)", "<b style='color:#10B981'>invariante</b>"], ["PESQ", "qualité perçue", "complément"]], size=16)
fig, ax = plt.subplots(figsize=(4.4, 3.0))
s = np.array([1.0, 0.0]); sh = np.array([0.82, 0.5]); p = np.dot(sh, s) * s
ax.annotate("", s * 1.15, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color=NAVY)); ax.text(1.0, -0.12, "$s$", fontsize=18, color=NAVY)
ax.annotate("", sh, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color=BLUE)); ax.text(0.55, 0.47, r"$\hat s$", fontsize=18, color=BLUE)
ax.annotate("", p, (0, 0), arrowprops=dict(arrowstyle="-|>", lw=4, color=GREEN)); ax.text(0.3, -0.12, "$p$", fontsize=16, color=GREEN)
ax.annotate("", sh, p, arrowprops=dict(arrowstyle="-|>", lw=2.5, color=RED)); ax.text(0.85, 0.22, "$e$", fontsize=18, color=RED)
ax.set(xlim=(-.1, 1.3), ylim=(-.2, .6), aspect="equal"); ax.axis("off")
left = col(cand, text("<b>Ce qu’on attend de la métrique :</b>", "- ignorer un changement de volume", "- pénaliser les interférences", size=18))
right = col(fig_html(fig, height=180), eq(r"\mathrm{SI\text{-}SDR}=10\log_{10}\frac{\|p\|^2}{\|e\|^2}", 19),
  eq(r"\mathrm{SI\text{-}SDRi}=\mathrm{SI\text{-}SDR}(s,\hat s)-\mathrm{SI\text{-}SDR}(s,y)", 16),
  text("- <b>SI-SDR</b> : qualité de la voix estimée", "- <b>SI-SDRi</b> : gain par rapport au mélange", "- sorties appariées au mieux aux sources", size=17))
slide(2, "Métrique : SI-SDR (qualité) et SI-SDRi (gain)", two(left, right, "50%", "48%"))
''', "On a listé les candidates et ce qu'on attend : ignorer le volume (le modèle sort un gain arbitraire), pénaliser les interférences. Seule la SI-SDR coche les deux (tests en annexes A1–A2). Projection : p = bonne voix, e = erreur. SI-SDR = qualité, SI-SDRi = gain.")

S("Section — Le modèle Conv-TasNet [3 s]", r'''
section("Le modèle Conv-TasNet")
''', "Transition.")

S("Conv-TasNet : architecture et entraînement [30 s]", r'''
left = col(img(A_ART / "convtasnet_fig1.png", height=330, src="Luo & Mesgarani (2019), Fig. 1"),
  eq(r"W=\mathrm{Conv1D}_U(y),\quad D_i=M_i\odot W,\quad \hat s_i=\mathrm{Dec}(D_i)", 18))
right = col(text("- Encodeur appris → <b>un masque par voix</b> → décodeur", size=17),
  eq(r"\mathcal{L}_{\mathrm{PIT}}=\min_{\pi\in S_2}\ \frac{1}{2}\sum_i -\mathrm{SI\text{-}SNR}(s_i,\hat s_{\pi(i)})", 18),
  text("- PIT : l’ordre des sorties est libre", size=17),
  badges([("Libri2Mix", "2 voix propres"), ("8 kHz", "fréquence"), ("2", "sorties fixes"), ("5,05 M", "paramètres")]),
  hypotheses_html(title="Ce que l’entraînement suppose", size=16))
slide(3, "Conv-TasNet : masquer une représentation apprise", two(left, right, "50%", "48%"))
''', "Encodeur appris, un masque par voix, décodeur. PIT : pas de 'voix 1 = sortie 1', on garde le meilleur appariement. Montrer la carte : ces 4 hypothèses sont le fil rouge de la suite.")

S("Ce que le modèle apprend [20 s]", r'''
body = col(img(A_COMP / "filtres_encodeur.png", width=1100),
  text(f"- {fr(COMP['filtres_pct_sous_1khz'], 0)} % des filtres appris ont leur pic <b>sous 1 kHz</b> : là où vit la voix (STFT : répartition uniforme)", size=20))
slide(3, "Ce que le modèle apprend : des filtres centrés sur la voix", body)
''', "À gauche la STFT : fréquences fixes, régulières. À droite nos 512 filtres triés : la courbe monte très vite sous 1 kHz. Le réseau a redécouvert un banc de filtres adapté à la voix.")

S("Section — Performances [3 s]", r'''
section("Performances")
''', "Transition.")

S("Performances : démonstration et 500 mélanges [40 s]", r'''
d = C1.sdri.to_numpy(); rng = np.random.default_rng(2026)
lo, hi = np.percentile(rng.choice(d, size=(1000, len(d)), replace=True).mean(axis=1), [2.5, 97.5])
grid = audio_grid([("Entrée", [au(60, 5, "mélange")]), ("Voix 1", [au(60, 6, "référence", color=NAVY), au(60, 7, "estimation", color=BLUE)]),
                   ("Voix 2", [au(60, 8, "référence", color=NAVY), au(60, 9, "estimation", color=ORANGE)])], small=False)
left = col(text("Cas <b>médian</b> des 500 mélanges (15,19 dB)", size=18), grid)
fig, ax = plt.subplots(figsize=(6.2, 3.8))
ax.hist(d, bins=30, color=BLUE, alpha=.85); ax.axvline(d.mean(), color=NAVY, ls="--")
ax.set(xlabel="SI-SDRi par mélange (dB)", ylabel="mélanges", title="500 mélanges, voix au même niveau")
right = col(fig_html(fig, height=330),
  text(f"- Moyenne <b>{fr(d.mean())} dB</b>, IC95 [{fr(lo)} ; {fr(hi)}], <b>{(d <= 0).sum()} échecs</b> / 500",
       "- Cohérent avec les 14,76 dB annoncés pour ce checkpoint", size=18))
slide(4, f"Dans son domaine, ça marche : {fr(d.mean())} dB en moyenne", two(left, right, "40%", "58%"))
''', "★ Mélange, puis estimation 1 et 2 (2 s chacune). Puis l'histogramme : 14,91 dB, IC [14,66 ; 15,15], 2 échecs sur 500. Cohérent avec 14,76 dB, sans être une reproduction.")

S("Section — Limites [3 s]", r'''
section("Limites")
''', "Transition.")

S("C4 : écho [25 s]", r'''
fig, ax = plt.subplots(figsize=(5.6, 4.0))
bp = ax.boxplot([C4[C4.gain == g].gain_vs_echo_input for g in (0.2, 0.5, 0.8)], tick_labels=["0,2", "0,5", "0,8"], patch_artist=True, showfliers=False)
for b_, c_ in zip(bp["boxes"], [GREEN, ORANGE, RED]): b_.set_facecolor(c_); b_.set_alpha(.5)
ax.axhline(0, color=GREY, lw=1); ax.set(xlabel="intensité α de l’écho", ylabel="gain vs entrée (dB)", title="Voix + écho : 4 500 conditions")
sec = C4[C4.gain == 0.8].secondary_energy_fraction.mean() * 100
right = text(f"- Écho fort (α = 0,8) : gain ≈ <b>0 dB</b> et ≈ <b>{sec:.0f} %</b> de la voix dans l’autre sortie",
             "- L’écho est une copie <b>corrélée</b> : le modèle la prend pour un 2ᵉ locuteur", size=20)
slide(5, "Écho : le modèle ne sait pas traiter une copie de la voix", two(fig_html(fig, height=390), right, "55%", "43%"))
''', "On ajoute une copie retardée de la voix (intensité α). Plus α grandit, plus le gain s'effondre : à 0,8 il est nul. Hypothèse 'sources indépendantes' cassée.")

S("L1 : bruit [25 s]", r'''
from scipy.signal import welch
fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.3))
g = L1.groupby(["category", "snr_db"]).voice_sdri.mean().unstack()
for cat, c_, lb in [("train", NAVY, "train"), ("gaussian", RED, "bruit blanc")]:
    axes[0].plot(g.columns, g.loc[cat], "o-", color=c_, lw=2.5, label=lb)
axes[0].set(xlabel="SNR d’entrée (dB)", ylabel="SI-SDRi voix (dB)", title="Gain selon le niveau de bruit"); axes[0].legend(loc="upper right", fontsize=11)
for path, lb, c_ in [(R / "c81_aud0.wav", "voix", GREEN), (R / "c81_aud1.wav", "train", NAVY), (R / "c81_aud6.wav", "bruit blanc", RED)]:
    x, sr = sf.read(path); f, p = welch(x, fs=sr, nperseg=512); axes[1].plot(f, 10 * np.log10(p / p.max() + 1e-12), color=c_, lw=2, label=lb)
axes[1].set(xlabel="fréquence (Hz)", ylabel="dB (normalisé)", ylim=(-60, 2), title="Où est l’énergie ?"); axes[1].legend(fontsize=11)
fig.tight_layout()
grid = audio_grid([("Train", [au(81, 2, "mélange 5 dB"), au(81, 3, "sortie voix", "16,7 dB", BLUE)]),
                   ("Bruit<br/>blanc", [au(81, 7, "mélange 5 dB"), au(81, 8, "sortie voix", "6,8 dB", RED)])])
body = col(fig_html(fig, height=300), row(colw("46%", grid), colw("50%", text("- Jamais entraîné à débruiter : <b>3 à 6 dB</b> de gain seulement",
                                         "- Le bruit blanc couvre <b>toute la bande</b> de la voix : plus dur que le train", size=19)), gap=14))
slide(5, "Bruit : débruitage partiel, meilleur pour le train que pour le bruit blanc", body)
''', "Le modèle débruite un peu (3–6 dB), mieux le train que le bruit blanc. ★ Écouter les deux sorties voix (16,7 contre 6,8 dB). Spectres : le bruit blanc recouvre toute la bande de la voix (hypothèse explicative).")

S("L3 : nouvelle langue [15 s]", r'''
m = L3.groupby("dataset").sdri.mean()
left = col(img(R / "c122_img0.png", width=600, cap="200 mélanges par corpus, mêmes conditions"))
right = col(badges([(f"{fr(m['LibriSpeech_EN'])} dB", "anglais"), (f"{fr(m['FLEURS_FR'])} dB", "français")]),
  text("- Écart <b>−0,22 dB</b>, IC95 [−0,83 ; +0,43] : il contient 0, <b>pas de différence significative</b>",
       "- La séparation se généralise à une <b>autre langue</b>", size=20))
slide(5, "Nouvelle langue : la séparation tient en français", two(left, right, "56%", "42%"))
''', "Même protocole sur des voix françaises (FLEURS) : 14,82 dB en anglais contre 14,60 dB en français, l'écart n'est pas significatif. Hypothèse 'domaine LibriSpeech' : robuste. Seul résultat positif des limites.")

S("L2 : trois voix [40 s]", r'''
r = L22[L22.reliable]
fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.4))
for ax, b in zip(axes, (0.5, 1.0, 2.0)):
    w = r[r.beta == b][[f"where{i}{j}" for i in (1, 2) for j in (1, 2, 3)]].mean().to_numpy().reshape(2, 3)
    flow_graph(ax, w, f"β = {fr(b, 1)}")
fig.tight_layout()
fig2, axes2 = plt.subplots(1, 2, figsize=(10.5, 2.9))
for ax, tid, t_ in zip(axes2, ("t0090", "t0121"), ("exemple : regroupement (2+1)", "exemple : voix 3 coupée en deux")):
    rr = L22[(L22.triple_id == tid) & (L22.beta == 1.0)].iloc[0]
    flow_graph(ax, np.array([[rr[f"where{i}{j}"] for j in (1, 2, 3)] for i in (1, 2)]), t_)
fig2.tight_layout()
tot = L22.classification_recomputed.value_counts() / len(L22) * 100
body = col(text("y = s₁ + s₂ + β s₃ · flèches = part de chaque voix envoyée vers chaque sortie", size=16), fig_html(fig, width=1150),
  row(colw("62%", fig_html(fig2, height=230)), colw("36%", text(
    "- En moyenne, la voix 3 se partage ≈ 50/50…",
    f"- … mais cas par cas elle est <b>regroupée</b> ({fr(tot['2+1'], 0)} %) ou <b>coupée en deux</b> ({fr(tot['Répartition fractionnaire'], 0)} %)",
    "- Jamais trois pistes", size=18)), gap=10))
slide(5, "Trois voix, deux sorties : la troisième voix n’a pas de place", body)
''', "Trois voix pour deux sorties, β = volume de la voix 3. Flèches = part de chaque voix vers chaque sortie : la voix 3 semble partagée 50/50, et quand β grandit elle perturbe les autres. En bas, deux cas réels : la voix 3 est soit regroupée avec une autre voix, soit coupée en deux. Transition : et si on re-séparait les sorties ?")

S("L2.3 : séparation récursive [35 s]", r'''
def node(k, lab, val="", c_=NAVY): return au(116, k, lab, val, c_)
arrow = '<div style="font-size:28px;color:#9CA3AF;align-self:center">→</div>'
def stack(*items): return '<div style="display:flex;flex-direction:column;gap:5px;justify-content:center">' + "".join(items) + "</div>"
tree = ('<div class="cards small" style="display:flex;gap:5px;align-items:center">' + stack(node(3, "mélange 3 voix"))
        + arrow + stack(node(4, "étage 1 · ŷ₁", "≈ v1 + ½ v3", BLUE), node(5, "étage 1 · ŷ₂", "≈ v2 + ½ v3", ORANGE))
        + arrow + stack(node(6, "u₁₁", "v3 (0,67)", GREEN), node(7, "u₁₂", "v1 (0,98)", BLUE), node(8, "u₂₁", "v3 (0,67)", GREEN), node(9, "u₂₂", "v2 (0,97)", ORANGE))
        + arrow + stack(node(12, "voix 3 · auto", "u₁₁+u₂₂ : −0,9 dB", RED), node(15, "voix 3 · oracle", "u₁₁+u₂₁ : 7,0 dB", GREEN)) + "</div>")
right = col(tab(["Fusion", "V1", "V2", "V3", "Moy."], [["auto", "14,07", "6,84", "<b style='color:#DC2626'>−0,92</b>", "6,66"], ["oracle", "14,07", "11,88", "<b style='color:#10B981'>7,04</b>", "<b>11,00</b>"]], size=15),
  text("- Les <b>fragments sont bons</b> : chaque sortie redevient un mélange à 2 sources",
       "- Le <b>regroupement échoue</b> : rien ne dit « qui parle »", size=17),
  '<span class="warn">Exploratoire : 1 cas choisi a posteriori (t0197)</span>')
slide(5, "Re-séparer chaque sortie : les fragments sont là, le regroupement échoue", two(col(tree), right, "62%", "36%"))
''', "Contribution exploratoire. ★ u12 (voix 1 propre), puis voix 3 auto contre oracle. Oracle +4,3 dB en moyenne, +8 dB sur la voix 3 : le verrou est l'identité du locuteur.")

S("Section — Coût et bilan [3 s]", r'''
section("Coût et bilan")
''', "Transition.")

S("Coût et comparaison [30 s]", r'''
r3 = CPU.set_index("duree_s").loc[3]
nm, ct = NMF.loc["NMF"], NMF.loc["Conv-TasNet"]
fut = COMP["tcn"]["champ_receptif_ms"] / 2000
r1 = CPU.set_index("duree_s").loc[1]
cpu = CPU[CPU.duree_s <= 10]
figc, axc = plt.subplots(figsize=(5.4, 4.2))
axc.plot(cpu.duree_s, cpu.temps_median_s, "o-", color=BLUE, lw=2.5, label="calcul seul (fichier)")
axc.plot(cpu.duree_s, cpu.temps_median_s + fut, "s-", color=ORANGE, lw=2.5, label=f"calcul + attente du futur ({fr(fut, 2)} s)")
axc.plot([0, 10.5], [0, 10.5], "--", color=RED, lw=1.5, label="temps réel (RTF = 1)")
axc.axhline(0.15, color=GREEN, ls=":", lw=2.5); axc.text(10.4, 0.28, "appel : < 150 ms", color=GREEN, fontsize=11, ha="right", fontweight="bold")
axc.annotate(f"≈ {fr(r1.temps_median_s + fut, 1)} s", (1, r1.temps_median_s + fut), xytext=(-4, 26), textcoords="offset points", color=ORANGE, fontsize=12, fontweight="bold", ha="center", bbox=dict(fc="white", ec="none", pad=1))
axc.set(xlim=(0, 10.5), ylim=(0, 6), xlabel="durée audio (s)", ylabel="temps (s)"); axc.legend(loc="upper left", fontsize=10, frameon=True, framealpha=1, edgecolor="white")
lat = tab(["Latence en direct", "Ordre"], [
    ["Futur à attendre", f"≈ {fr(fut, 2)} s"],
    ["Calcul pour 1 s d’audio", f"≈ {fr(r1.temps_median_s, 2)} s"],
    ["<b>Retard minimal</b>", f"<b style='color:#DC2626'>≈ {fr(r1.temps_median_s + fut, 1)} s</b>"],
    ["Besoin : appel / visio", "< 150 ms"],
    ["Besoin : aide auditive", "< 20 ms"]], size=14)
left = colw("31%", badges([(f"{PAR.parametres.sum() / 1e6:.2f} M".replace(".", ","), "paramètres"), (fr(r3.RTF, 2), "RTF (CPU)")]), lat,
  text("- OK sur un <b>fichier</b>, trop lent pour le <b>direct</b>", size=16), align="center")
mid = colw("37%", fig_html(figc, width=450), align="center")
fig, ax = plt.subplots(figsize=(5.2, 3.6))
ax.scatter([nm.temps_moyen_s], [nm.sdri_moyenne], s=380, color=ORANGE, zorder=3); ax.scatter([ct.temps_moyen_s], [ct.sdri_moyenne], s=380, color=BLUE, zorder=3)
ax.annotate(f"NMF\n{fr(nm.sdri_moyenne, 1)} dB · {fr(nm.temps_moyen_s, 2)} s", (nm.temps_moyen_s, nm.sdri_moyenne), xytext=(15, 18), textcoords="offset points", fontsize=12, color=ORANGE)
ax.annotate(f"Conv-TasNet\n{fr(ct.sdri_moyenne, 1)} dB · {fr(ct.temps_moyen_s, 2)} s", (ct.temps_moyen_s, ct.sdri_moyenne), xytext=(-170, -8), textcoords="offset points", fontsize=12, color=BLUE)
ax.axhline(0, color=GREY, lw=1); ax.set(xlim=(0, 1.1), ylim=(-5, 22), xlabel="temps par mélange de 3 s (s)", ylabel="SI-SDRi (dB)")
right = col(fig_html(fig, width=370), text("- La NMF est plus rapide… mais <b>ne sépare pas</b> les voix", size=16))
slide(6, "Coût : léger, rapide, mais pas temps réel — et bien meilleur que la NMF", row(left, mid, colw("30%", right, align="center"), gap=12))
''', "Gauche : 5 M de paramètres, RTF 0,4 : rapide sur un fichier. Mais en direct, il faut attendre ≈ 0,77 s de futur + le calcul → ≈ 1 s de latence, alors qu'un appel demande < 150 ms et une aide auditive < 20 ms. Droite : sur les mêmes 3 mélanges, la NMF aveugle (spectrogramme = bases × activations) fait −1,1 dB contre +17,6 dB.")

S("Conclusion [30 s]", r'''
d = C1.sdri.mean()
def line(sym, c, t, sub): return (f'<div style="display:flex;gap:18px;align-items:center;margin:18px 0"><b style="font-size:46px;color:{c};width:52px;text-align:center">{sym}</b>'
                                 f'<div><div style="font-size:30px;font-weight:700">{t}</div><div style="font-size:21px;color:#6B7280">{sub}</div></div></div>')
left = colw("52%", line("✔", GREEN, "Efficace", f"{fr(d, 1)} dB, ≫ NMF, robuste en français"),
              line("✘", RED, "Spécialiste", "performances dégradées hors de ses hypothèses d’entraînement"),
              line("⚖", ORANGE, "Léger, mais non causal", "pas de temps réel"))
legend = '<div style="font-size:18px;color:#6B7280;text-align:center;margin-top:6px">✔ tient · ≈ partiellement · ✘ casse</div>'
right = colw("42%", hypotheses_html({"exactement 2 sources": "ko", "sources indépendantes": "ko", "des voix propres": "partiel", "domaine LibriSpeech": "ok"},
                                    "Les hypothèses d’entraînement, testées", 23), align="center")
slide(7, "Excellent séparateur de deux voix… pas un séparateur universel", row(left, right, gap=40), footer='<div style="display:flex;justify-content:center;margin-bottom:30px">' + take("Choisir selon l’application : <b>qualité ↔ robustesse ↔ complexité</b>.") + "</div>")
''', "Trois lignes : efficace, spécialiste, léger mais non causal. Puis les hypothèses de la slide Architecture : non robuste quand le nombre de sources change ou que les sources sont corrélées, partiellement robuste au bruit, robuste à une autre langue. Phrase de fin : le bon modèle est celui qui respecte les contraintes de l'application. Merci.")

S("Références", r'''
refs = [("Luo & Mesgarani (2019)", "Conv-TasNet — IEEE/ACM TASLP, arXiv:1809.07454"), ("van den Oord et al. (2016)", "WaveNet — arXiv:1609.03499"),
 ("Cosentino et al. (2020)", "LibriMix — arXiv:2005.11262"), ("Kolbæk et al. (2017)", "Utterance-level PIT"), ("Le Roux et al. (2019)", "SDR — half-baked or well done?"),
 ("Checkpoint", "JorisCos/ConvTasNet_Libri2Mix_sepclean_8k (Asteroid)"), ("Données", "LibriSpeech · ESC-50 · FLEURS")]
slide(None, "Références", row(text(*[f"- <b>{a}</b> — {b}" for a, b in refs], size=20)))
''', "Hors chronomètre.")

S("Sommaire des annexes", r'''
rows = [
  ["A1", "Métrique", "Test A (invariance au gain)"],
  ["A2", "Métrique", "Test C (SI-SDR et perception)"],
  ["A3", "Modèle", "Dilatations et champ réceptif"],
  ["A4", "Performances", "Meilleur et pire mélange"],
  ["A5", "Performances", "Voix proches en hauteur (F0)"],
  ["A6", "Performances", "Voix minoritaire (C2)"],
  ["A7", "Limites", "Une voix seule (C3)"],
  ["A8", "Limites", "Écho : toutes les conditions (C4)"],
  ["A9", "Limites", "Projection pour les 3 β"],
  ["A10", "Limites", "Nouvelle langue (L3)"],
  ["A11", "Coût", "Complexité détaillée"],
  ["A12", "Coût", "NMF détaillée"]]
slide(None, "Annexes", row(tab(["#", "Partie", "Contenu"], [[f"<b>{a}</b>", b, c] for a, b, c in rows], size=17)))
''', "Hors chronomètre : pour retrouver une annexe pendant les questions.")

S("Annexe A1 — Test A (invariance au gain)", r'''
testA = tab(["Signal", "SNR", "SI-SDR"], [["x = s + 0,2v", "13,98", "13,99"], ["0,5·x", "<b style='color:#DC2626'>5,86</b>", "<b style='color:#10B981'>13,99</b>"],
  ["−x", "<b style='color:#DC2626'>−6,07</b>", "<b style='color:#10B981'>13,99</b>"], ["s + 0,6v", "4,44", "<b>4,46</b>"]], size=18)
body = two(col(text("s = voix cible, v = autre voix au même RMS. Même forme d’onde, gain ou polarité changés, puis plus d’interférence.", size=18), testA),
  box("Observation", text("La SI-SDR reste à 13,99 dB quand on change le volume, le SNR s’effondre ; elle ne baisse qu’avec une vraie interférence.", size=18), GREEN), "50%", "46%")
slide(None, "Annexe A1 — Test A : la SI-SDR ignore le volume, pas l’interférence", body)
''', "Pour une question sur le choix de la SI-SDR.")

S("Annexe A2 — Test C (SI-SDR et perception)", r'''
body = col(text("Trois perturbations au même rapport de 5 dB → SI-SDR ≈ 5 dB pour toutes, mais PESQ de <b>1,46</b> (bruit blanc) à <b>2,73</b> (train).", size=18),
  cards([au(25, 1, "bruit blanc · 5 dB", "PESQ 1,46", RED), au(25, 2, "train · 5 dB", "PESQ 2,73", GREEN)], cols=2),
  box("Décision", text("SI-SDR et SI-SDRi après appariement ; PESQ et écoute en complément perceptif.", size=18), GREEN))
slide(None, "Annexe A2 — Test C : même SI-SDR ≠ même perception", body)
''', "Pour une question sur les limites de la SI-SDR.")

S("Annexe A3 — Dilatations et champ réceptif", r'''
rf = COMP["tcn"]["champ_receptif_ms"]
body = col(img(A_COMP / "champ_receptif.png", height=420), text(f"- Dilatations 1, 2, 4… : <b>{fr(rf / 1000, 1)} s</b> de contexte au lieu de 50 ms, à coût égal", size=20))
slide(None, "Annexe A3 — Dilatations : 1,5 s de contexte", body)
''', "Pour une question sur le séparateur (TCN) ou la causalité.")

S("Annexe A4 — Meilleur et pire mélange", r'''
grid = audio_grid([("Réussite<br/>21,4 dB", [au(60, 0, "mélange"), au(60, 2, "estimation 1", color=BLUE), au(60, 4, "estimation 2", color=ORANGE)]),
                   ("Échec<br/>−1,8 dB", [au(60, 10, "mélange"), au(60, 12, "estimation 1", color=RED), au(60, 14, "estimation 2", color=RED)])], small=True)
slide(None, "Annexe A4 — Meilleur et pire mélange de C1", two(grid, col(img(R / "c60_img1.png", height=240), img(R / "c60_img5.png", height=240)), "36%", "62%"))
''', "Pour une question sur la variabilité.")

S("Annexe A5 — Voix proches en hauteur (F0)", r'''
c = C1.merge(GEN, on="pair_id"); m = c.groupby(pd.qcut(c.ecart_f0, 4), observed=True).sdri.mean()
fig, ax = plt.subplots(figsize=(6.4, 3.8))
labs = [f"{int(max(i.left, 0))}–{int(i.right)}" + chr(10) + "Hz" for i in m.index]
ax.bar(labs, m.values, color=[ORANGE, "#FDBA74", "#93C5FD", BLUE])
for k, v in enumerate(m.values): ax.text(k, v + .04, fr(v), ha="center", fontsize=12, fontweight="bold")
ax.set(ylim=(14, 15.5), ylabel="SI-SDRi moyenne (dB)", xlabel="écart de F0 entre les voix", title="Voix proches en hauteur = plus difficile")
dm = c[c.type == "genres mixtes"].sdri.mean() - c[c.type == "même genre"].sdri.mean()
body = two(fig_html(fig, height=360), box("Exploratoire", text(f"Paires homme/femme : <b>+{fr(dm)} dB</b>. Deux voix de hauteurs proches occupent les mêmes filtres. "
  "Genre estimé par la F0 ; axe vertical à partir de 14 dB.", size=17), PURPLE), "56%", "40%")
slide(None, "Annexe A5 — C1 : les voix proches en hauteur sont plus difficiles", body)
''', "Pour une question sur les paires difficiles.")

S("Annexe A6 — Voix minoritaire (C2)", r'''
agg = C2.groupby("sir_db")[["baseline2", "sisdr2", "sdri2"]].mean()
fig, ax = plt.subplots(figsize=(6.6, 4.2))
ax.plot(agg.index, agg.baseline2, "o--", color=GREY, lw=2, label="mélange (avant)")
ax.plot(agg.index, agg.sisdr2, "s-", color=RED, lw=2.5, label="sortie (après)")
ax.fill_between(agg.index, agg.baseline2, agg.sisdr2, color=GREEN, alpha=.15)
for s in (0, 20):
    ax.annotate("", (s, agg.sisdr2[s]), (s, agg.baseline2[s]), arrowprops=dict(arrowstyle="<->", color=GREEN, lw=2))
    ax.text(s + .6, (agg.sisdr2[s] + agg.baseline2[s]) / 2, f"gain\n{fr(agg.sdri2[s], 1)} dB", color=GREEN, fontsize=11, fontweight="bold")
ax.set(xlabel="SIR (dB) — la voix 2 s’affaiblit →", ylabel="SI-SDR voix 2 (dB)"); ax.legend(fontsize=11, loc="lower left"); ax.grid(alpha=.2)
right = text(f"- À +20 dB, la voix faible gagne <b>{fr(agg.sdri2[20], 1)} dB</b>…",
             f"- … mais reste à <b>{fr(agg.sisdr2[20])} dB</b> : <b>gain ≠ qualité</b>", size=21)
slide(None, "Annexe A6 — Une voix minoritaire est très améliorée… mais reste mal reconstruite", two(fig_html(fig, height=400), right, "60%", "38%"))
''', "Pour une question sur les voix faibles : gain ≠ qualité.")

S("Annexe A7 — Une voix seule (C3)", r'''
def e(n, k): return EIDX[n].get(k)
grid = audio_grid([("Pire cas", [ae("c3_pire_entree.wav", "entrée"), ae("c3_pire_principale.wav", "sortie principale", f"{fr(e('c3_pire_principale.wav', 'sisdr'), 1)} dB", BLUE),
                                 ae("c3_pire_secondaire.wav", "sortie secondaire", f"{fr(e('c3_pire_secondaire.wav', 'energie'), 0)} % énergie", RED)])], small=False)
body = col(badges([(f"{fr(C3.sisdr_voice.mean(), 1)} dB", "voix préservée"), (f"{fr(C3.secondary_energy_fraction.mean() * 100, 1)} %", "énergie sortie 2 (moyenne)"),
                   (f"{fr(C3.secondary_energy_fraction.max() * 100, 0)} %", "pire cas")], GREEN), grid,
  text("- Deux sorties fixes : le modèle ne compte pas les sources et coupe parfois une voix unique en deux.", size=18))
slide(None, "Annexe A7 — C3 : une voix seule en entrée", body)
''', "Pour une question sur le comptage des sources.")

S("Annexe A8 — Écho : toutes les conditions (C4)", r'''
dry = C4.groupby(["gain", "delay_ms"]).agg(sisdr=("sisdr_dry", "mean"), gv=("gain_vs_echo_input", "mean"), sec=("secondary_energy_fraction", "mean")).reset_index()
t = tab(["α", "τ (ms)", "SI-SDR voix sèche", "gain vs entrée", "énergie sortie 2"], [[fr(r.gain, 1), f"{r.delay_ms:.0f}", fr(r.sisdr), f"<b>{fr(r.gv)}</b>", f"{r.sec * 100:.1f} %"] for r in dry.itertuples(index=False)], size=15)
slide(None, "Annexe A8 — C4, toutes les conditions d’écho", two(t, img(R / "c73_img0.png", width=600), "44%", "54%"))
''', "Pour une question sur le retard de l'écho.")

S("Annexe A9 — Projection pour les 3 β", r'''
slide(None, "Annexe A9 — Matrices de contributions (β = 0,5, 1, 2)", col(img(R / "c98_img0.png", height=180), img(R / "c98_img1.png", height=180), img(R / "c98_img2.png", height=180)))
''', "Pour une question sur la méthode de projection.")

S("Annexe A10 — Nouvelle langue (L3)", r'''
m = L3.groupby("dataset").sdri.mean()
left = col(img(R / "c122_img0.png", width=560, cap="200 mélanges par corpus, mêmes conditions"),
  badges([(f"{fr(m['LibriSpeech_EN'])} dB", "anglais"), (f"{fr(m['FLEURS_FR'])} dB", "français"), ("−0,22 dB", "Δ, IC95 [−0,83 ; +0,43]")]))
right = col(audio_grid([("FR", [au(124, 7, "mélange"), au(124, 8, "sortie 1", color=BLUE), au(124, 9, "sortie 2", color=ORANGE)])]),
  text("- <b>Pas de différence significative</b> (l’IC contient 0)",
       "- Généralise aux <b>données</b> ✔, pas à la <b>tâche</b> ✘", size=19))
slide(None, "Annexe A10 — Nouvelle langue : la séparation tient — nouvelle tâche : non", two(left, right, "54%", "44%"))
''', "Pour une question sur la langue.")

S("Annexe A11 — Complexité détaillée", r'''
r3 = CPU.set_index("duree_s").loc[3]
fig, ax = plt.subplots(figsize=(5.8, 3.7))
ax.plot(CPU.duree_s, CPU.temps_median_s, "o-", color=BLUE, lw=2.5, label="Conv-TasNet (CPU)")
ax.plot([0, 30], [0, 30], "--", color=RED, lw=1.5, label="temps réel (RTF = 1)")
ax.set(xlabel="durée audio (s)", ylabel="temps d’inférence (s)", ylim=(0, 16)); ax.legend(loc="upper left")
left = col(badges([(f"{PAR.parametres.sum() / 1e6:.2f} M".replace(".", ","), "paramètres"), (fr(r3.RTF, 2), "RTF (CPU)"), ("1,5 s", "contexte total")]),
  text("- Plus rapide que le temps réel <b>sur un fichier</b>",
       "- Mais <b>RTF ≠ latence</b> : non causal, pas de streaming (version causale : 10,6 dB au lieu de 15,3)", size=18))
slide(None, "Annexe A11 — Léger et rapide sur un fichier… mais pas un système temps réel", two(left, fig_html(fig, height=340), "48%", "50%"))
''', "Pour une question sur le temps de calcul.")

S("Annexe A12 — NMF détaillée", r'''
nm, ct = NMF.loc["NMF"], NMF.loc["Conv-TasNet"]
fig, ax = plt.subplots(figsize=(5.2, 3.6))
ax.scatter([nm.temps_moyen_s], [nm.sdri_moyenne], s=380, color=ORANGE, zorder=3); ax.scatter([ct.temps_moyen_s], [ct.sdri_moyenne], s=380, color=BLUE, zorder=3)
ax.annotate(f"NMF\n{fr(nm.sdri_moyenne)} dB · {fr(nm.temps_moyen_s, 3)} s", (nm.temps_moyen_s, nm.sdri_moyenne), xytext=(15, 18), textcoords="offset points", fontsize=12, color=ORANGE)
ax.annotate(f"Conv-TasNet\n{fr(ct.sdri_moyenne)} dB · {fr(ct.temps_moyen_s)} s", (ct.temps_moyen_s, ct.sdri_moyenne), xytext=(-170, -8), textcoords="offset points", fontsize=12, color=BLUE)
ax.axhline(0, color=GREY, lw=1); ax.set(xlim=(0, 1.1), ylim=(-5, 22), xlabel="temps par mélange de 3 s (s)", ylabel="SI-SDRi (dB)")
left = col(eq(r"|\mathrm{STFT}(y)|\approx WH,\ \ W,H\geq 0", 22),
  text(f"- NMF <b>{fr(nm.sdri_moyenne, 1)} dB</b> contre <b>+{fr(ct.sdri_moyenne, 1)} dB</b> pour Conv-TasNet",
       "- ≈ 5× plus rapide, mais elle optimise le <b>spectre</b>, pas la <b>séparation</b>",
       "- NMF aveugle, 3 mélanges : ordre de grandeur", size=18))
slide(None, "Annexe A12 — NMF : ≈ 5× plus rapide… mais ne sépare pas les voix", two(left, fig_html(fig, height=330), "50%", "48%"))
''', "Pour une question sur la NMF.")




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
    cells[1].source = cells[1].source.replace("__TOTAL__", str(len(notes_md)))
    assert hashlib.md5(REPORT.read_bytes()).hexdigest() == REPORT_MD5
    nb = nbformat.v4.new_notebook(cells=cells)
    nb.metadata.update({"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                        "title": "Conv-TasNet — soutenance 10 min (style du cours)"})
    ExecutePreprocessor(timeout=900, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(HERE)}})
    nbformat.write(nb, HERE / f"{NAME}.ipynb")
    c = Config()
    for k, v in dict(reveal_url_prefix="vendor/reveal.js", reveal_theme="white", reveal_transition="fade", reveal_width="1280",
                     reveal_height="720", reveal_number="", reveal_scroll=True, jquery_url="vendor/jquery.min.js",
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
    total, lines = 0, ["# Notes orales — soutenance de 10 min (version courte, style du cours)", "", "*Iyed Dammak · Melek Ben Amor*", "",
             "Support : `presentation_Conv_TasNet.html` (`S` : vue orateur avec minuteur). ★ = écoute à jouer (2–3 s, couper ensuite). "
             "Durée cible ≈ 6 min sur le papier (≈ 10 min à l'oral) ; les annexes ne sont montrées qu'en réponse aux questions.", "",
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
              "| Pourquoi 14,91 et pas 14,76 dB ? | Mélanges différents (3 s, test-clean) : ordre de grandeur, pas une reproduction. | slide Performances |",
              "| Les voix proches sont-elles plus dures ? | Oui, ≈ +0,7 dB pour les paires homme/femme (exploratoire). | Annexe A5 |",
              "| Et avec une seule voix ? | 32 dB conservés, mais jusqu'à 54 % dans la 2e sortie. | Annexe A7 |",
              "| Pourquoi la SI-SDR ? | Invariante au gain (sorties à gain ≈ 2·10⁴), sensible aux interférences ; PESQ en complément. | slide Métrique, annexes A1–A2 |",
              "| Variabilité, échecs ? | 2 échecs / 500 ; voir meilleur et pire mélange. | Annexe A4 |",
              "| Comment est faite la projection ? | Moindres carrés des sorties sur les 3 références, R² 0,84–0,87, 92 % de cas fiables. | Annexe A9 |",
              "| Effet du retard de l'écho ? | Utile à α ≤ 0,5, plus à α = 0,8. | Annexe A8 |",
              "| Comment séparer 3 voix ? | Modèle à 3 sorties (article : 12,7 dB sur WSJ0-3mix) ou regroupement par identité vocale. | slide récursion |", ""]
    (HERE / "notes_orales.md").write_text("\n".join(lines), encoding="utf-8")
    assert hashlib.md5(REPORT.read_bytes()).hexdigest() == REPORT_MD5
    print("Rapport inchangé.")


if __name__ == "__main__":
    build()
