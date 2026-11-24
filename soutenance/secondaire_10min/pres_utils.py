"""Outils de mise en page pour les slides de soutenance (HTML autonome, sans MathJax).

Chaque slide est un bloc HTML : bandeau de progression, titre-assertion, puis un corps
composé de figures (PNG base64), cartes audio (mini-spectrogramme + lecteur) et badges.
Les équations sont rendues par matplotlib (mathtext) : le diaporama fonctionne hors ligne.
"""
from __future__ import annotations

import base64
import html
import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from IPython.display import HTML, display
from scipy.signal import stft

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # racine du dépôt
RES = ROOT / "results"
P5 = RES / "partie5" / "seed2026_n500_sr8000_dur3"
P6 = RES / "partie6" / "checkpoint_original_v1_n200_seed2026"
P7, P8 = RES / "partie7", RES / "partie8"
ASSETS = HERE / "assets"
A_RAP, A_COMP, A_ART = ASSETS / "rapport", ASSETS / "complements", ASSETS / "articles"

NAVY, BLUE, ORANGE, GREEN = "#1B2A41", "#2563EB", "#F97316", "#10B981"
RED, GREY, LIGHT, PURPLE = "#DC2626", "#6B7280", "#F3F4F6", "#7C3AED"
PARTS = ["0 Intro", "1 Problème", "2 Données", "3 Métriques", "4 Conv-TasNet", "5 Validation", "6 Limites", "7 Complexité", "8 NMF", "9 Bilan"]

plt.rcParams.update({
    "font.size": 14, "axes.titlesize": 15, "axes.titleweight": "bold", "axes.labelsize": 14,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#9CA3AF",
    "axes.titlecolor": NAVY, "figure.dpi": 110, "savefig.dpi": 150, "legend.frameon": False,
})

CSS = f"""
<style>
.reveal .slides {{ text-align:left; }}
.reveal section {{ padding:0 !important; }}
.reveal .jp-Cell, .reveal .jp-OutputArea-output, .reveal .jp-RenderedHTMLCommon {{ padding:0 !important; margin:0 !important; }}
.reveal .jp-OutputArea-child {{ display:block; }}
.reveal .jp-RenderedHTMLCommon {{ font-size:inherit; max-width:none; }}
.reveal .jp-RenderedHTMLCommon img {{ max-width:100%; }}
.pz {{ font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif; color:{NAVY}; width:1240px; height:700px;
       display:flex; flex-direction:column; gap:10px; box-sizing:border-box; padding:6px 10px; }}
.pz .bar {{ display:flex; gap:4px; font-size:11.5px; }}
.pz .bar span {{ flex:1; text-align:center; padding:3px 0; border-radius:4px; background:{LIGHT}; color:#9CA3AF; }}
.pz .bar span.on {{ background:{NAVY}; color:white; font-weight:600; }}
.pz .bar span.done {{ background:#CBD5E1; color:{NAVY}; }}
.pz h2.t {{ font-size:30px; line-height:1.15; margin:4px 0 2px 0; font-weight:700; color:{NAVY}; text-transform:none; }}
.pz .sub {{ font-size:19px; color:{GREY}; margin:0; }}
.pz .body {{ flex:1; display:flex; gap:18px; align-items:center; justify-content:center; min-height:0; }}
.pz .col {{ display:flex; flex-direction:column; gap:10px; align-items:center; justify-content:center; min-height:0; }}
.pz .fig {{ display:flex; flex-direction:column; align-items:center; min-height:0; }}
.pz .fig img {{ max-width:100%; object-fit:contain; border-radius:4px; }}
.pz .cap {{ font-size:13px; color:{GREY}; margin-top:3px; text-align:center; }}
.pz .src {{ font-size:12px; color:{GREY}; font-style:italic; }}
.pz .cards {{ display:grid; gap:8px; }}
.reveal .pz img, .reveal .pz audio, .reveal .pz p, .reveal .pz ul {{ margin:0 !important; }}
.pz .card {{ display:flex; flex-direction:column; gap:3px; background:white; border:1px solid #E5E7EB; border-radius:8px; padding:5px 7px; width:178px;
             box-shadow:0 1px 3px rgba(0,0,0,.08); }}
.pz .card .lab {{ font-size:14px; font-weight:600; line-height:1.2; }}
.pz .cards.small .card {{ width:128px; padding:3px 4px; }}
.pz .cards.small .card .lab {{ font-size:12px; }}
.pz .cards.small .card img {{ height:32px; }}
.pz .cards.small .card audio {{ height:26px; }}
.pz .rowlab {{ font-size:13px; font-weight:700; color:{NAVY}; align-self:center; text-align:right; padding-right:4px; min-width:66px; max-width:90px; white-space:normal; line-height:1.15; }}
.pz .card .val {{ font-size:13px; color:{GREY}; }}
.pz .card audio {{ width:100%; height:30px; display:block; }}
.pz .card img {{ width:100%; height:42px; border-radius:4px; display:block; }}
.pz .badges {{ display:flex; gap:10px; flex-wrap:wrap; justify-content:center; }}
.pz .badge {{ background:{LIGHT}; border-radius:10px; padding:5px 12px; text-align:center; min-width:90px; line-height:1.15; }}
.pz .badge b {{ display:block; font-size:24px; color:{BLUE}; }}
.pz .badge span {{ font-size:13px; color:{GREY}; }}
.pz .take {{ background:{NAVY}; color:white; border-radius:8px; padding:9px 16px; font-size:21px; }}
.pz .take b {{ color:#FCD34D; }}
.pz .warn {{ display:inline-block; background:#FEF3C7; color:#92400E; border-radius:6px; padding:2px 8px; font-size:14px; font-weight:600; }}
.pz ul.k {{ font-size:21px; margin:0; padding-left:22px; line-height:1.35; }}
.pz table.tb {{ border-collapse:collapse; font-size:16px; }}
.pz .txt {{ font-size:18px; line-height:1.38; }}
.pz .txt ul {{ padding-left:20px; margin:0 !important; }}
.pz .txt li {{ margin-bottom:3px; }}
.reveal .pz .txt p {{ margin:0 0 7px 0 !important; }}
.pz .fig img {{ max-height:560px; }}
.pz .box {{ border-left:5px solid {BLUE}; background:#F9FAFB; padding:7px 12px; border-radius:6px; font-size:17px; line-height:1.35; }}
.pz .box h4 {{ margin:0 0 3px 0 !important; font-size:17px; font-weight:700; text-transform:none; letter-spacing:0; }}
.pz .steps {{ display:flex; gap:4px; font-size:13px; }}
.pz .steps span {{ padding:2px 10px; border-radius:12px; background:{LIGHT}; color:#9CA3AF; }}
.pz .steps span.on {{ background:{BLUE}; color:white; font-weight:600; }}
.pz table.tb td, .pz table.tb th {{ padding:5px 12px; border-bottom:1px solid #E5E7EB; text-align:center; }}
.pz table.tb th {{ background:{LIGHT}; }}
</style>
"""


# --------------------------------------------------------------------------- primitives
def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def fig_html(fig, height: int | None = None, width: int | None = None) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return img_bytes(buf.getvalue(), height, width)


def img_bytes(data: bytes, height=None, width=None, cap: str = "", src: str = "") -> str:
    style = (f"max-height:{height}px;" if height else "") + (f"max-width:{width}px;" if width else "")
    extra = (f'<div class="cap">{cap}</div>' if cap else "") + (f'<div class="src">{src}</div>' if src else "")
    return f'<div class="fig"><img style="{style}" src="data:image/png;base64,{b64(data)}"/>{extra}</div>'


def img(path: Path, height=None, width=None, cap="", src="") -> str:
    return img_bytes(Path(path).read_bytes(), height, width, cap, src)


def eq(latex: str, size: int = 26, color: str = NAVY) -> str:
    """Équation rendue en PNG (mathtext), affichée en ligne."""
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${latex}$", fontsize=size, color=color)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=118, bbox_inches="tight", pad_inches=0.04, transparent=True)
    plt.close(fig)
    h = int(size * 1.9)
    return f'<img style="height:auto;max-height:{h * 2}px;vertical-align:middle" src="data:image/png;base64,{b64(buf.getvalue())}"/>'


def mini_spec(x: np.ndarray, sr: int, color_map: str = "magma") -> bytes:
    f, t, Z = stft(x, fs=sr, nperseg=256, noverlap=192)
    S = 20 * np.log10(np.abs(Z) + 1e-9)
    S -= S.max()
    fig = plt.figure(figsize=(2.6, 0.8))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.pcolormesh(t, f, S, shading="auto", cmap=color_map, vmin=-70, vmax=0)
    ax.set_axis_off()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return buf.getvalue()


def audio_card(path: Path, label: str, value: str = "", color: str = NAVY) -> str:
    data = Path(path).read_bytes()
    x, sr = sf.read(io.BytesIO(data), dtype="float32")
    spec = mini_spec(x, sr)
    return (f'<div class="card" style="border-top:4px solid {color}">'
            f'<div class="lab" style="color:{color}">{html.escape(label)}</div>'
            f'<img src="data:image/png;base64,{b64(spec)}"/>'
            f'<audio controls preload="auto" src="data:audio/wav;base64,{b64(data)}"></audio>'
            + (f'<div class="val">{value}</div>' if value else "") + "</div>")


def cards(items: list[str], cols: int = 1, small: bool = False) -> str:
    return f'<div class="cards{" small" if small else ""}" style="grid-template-columns:repeat({cols},auto)">{"".join(items)}</div>'


def badges(items: list[tuple[str, str]], color: str = BLUE) -> str:
    return '<div class="badges">' + "".join(
        f'<div class="badge"><b style="color:{color}">{v}</b><span>{k}</span></div>' for v, k in items) + "</div>"


def take(text: str) -> str:
    return f'<div class="take">{text}</div>'


def col(*parts: str, width: str | None = None) -> str:
    w = f"width:{width};" if width else ""
    return f'<div class="col" style="{w}">{"".join(parts)}</div>'


def row(*parts: str, gap: int = 18) -> str:
    return f'<div class="body" style="gap:{gap}px">{"".join(parts)}</div>'


def slide(part: int | None, title: str, body: str, sub: str = "", footer: str = "") -> None:
    """Affiche une slide complète. part : indice dans PARTS (None = sans bandeau)."""
    bar = ""
    if part is not None:
        bar = '<div class="bar">' + "".join(
            f'<span class="{"on" if i == part else "done" if i < part else ""}">{p}</span>'
            for i, p in enumerate(PARTS)) + "</div>"
    sub_html = f'<p class="sub">{sub}</p>' if sub else ""
    display(HTML(f'{CSS}<div class="pz">{bar}<h2 class="t">{title}</h2>{sub_html}{body}{footer}</div>'))


# --------------------------------------------------------------------------- fil rouge
HYPOTHESES = ["exactement 2 sources", "sources indépendantes", "des voix propres", "domaine LibriSpeech"]


def hypotheses_html(states: dict[str, str] | None = None, title: str = "Ce que le modèle suppose", size: int = 15) -> str:
    """Carte des hypothèses d'entraînement : état 'ok', 'ko', 'partiel', 'focus'."""
    states = states or {}
    sym = {"ok": ("✔", GREEN, "#ECFDF5"), "ko": ("✘", RED, "#FEF2F2"), "partiel": ("≈", ORANGE, "#FFF7ED"),
           "focus": ("?", PURPLE, "#F5F3FF")}
    items = []
    for h in HYPOTHESES:
        s, c, bg = sym[states.get(h, "ok")]
        items.append(f'<div style="background:{bg};border:2px solid {c};border-radius:7px;padding:2px 9px;'
                     f'font-size:{size}px;display:flex;gap:7px;align-items:center;white-space:nowrap">'
                     f'<b style="color:{c};font-size:{size + 3}px">{s}</b>{h}</div>')
    return (f'<div style="display:flex;flex-direction:column;gap:4px;align-items:stretch">'
            f'<div style="font-size:15px;color:{GREY};font-weight:600;text-align:center">{title}</div>{"".join(items)}</div>')


# --------------------------------------------------------------------------- blocs texte (version détaillée)
def text(*items: str, size: int = 18) -> str:
    """Paragraphes (str) ; une chaîne commençant par '- ' devient une puce."""
    out, bullets = [], []
    def flush():
        if bullets:
            out.append("<ul>" + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>")
            bullets.clear()
    for it in items:
        if it.startswith("- "):
            bullets.append(it[2:])
        else:
            flush(); out.append(f"<p>{it}</p>")
    flush()
    return f'<div class="txt" style="font-size:{size}px">{"".join(out)}</div>'


def box(title: str, body: str, color: str = BLUE) -> str:
    return f'<div class="box" style="border-left-color:{color}"><h4 style="color:{color}">{title}</h4>{body}</div>'


def tab(header: list[str], rows: list[list], highlight: int | None = None, size: int = 16) -> str:
    th = "".join(f"<th>{h}</th>" for h in header)
    trs = "".join("<tr" + (' style="background:#FEF3C7;font-weight:700"' if i == highlight else "") + ">" +
                  "".join(f"<td>{c}</td>" for c in r) + "</tr>" for i, r in enumerate(rows))
    return f'<table class="tb" style="font-size:{size}px"><tr>{th}</tr>{trs}</table>'


def steps(active: int) -> str:
    names = ["Question", "Protocole", "Résultat", "Interprétation"]
    return '<div class="steps">' + "".join(f'<span class="{"on" if i == active else ""}">{n}</span>' for i, n in enumerate(names)) + "</div>"


def colw(width: str, *parts: str, align: str = "stretch") -> str:
    return f'<div class="col" style="width:{width};align-items:{align}">{"".join(parts)}</div>'

def audio_grid(rows: list[tuple[str, list[str]]], small: bool = True) -> str:
    """Grille d'écoutes avec une étiquette par ligne : rows = [(étiquette, [cartes...]), ...]."""
    ncol = max(len(r[1]) for r in rows)
    cells = "".join(f'<div class="rowlab">{lab}</div>' + "".join(items) + "<div></div>" * (ncol - len(items)) for lab, items in rows)
    return f'<div class="cards{" small" if small else ""}" style="grid-template-columns:auto repeat({ncol},auto)">{cells}</div>'


def flow_graph(ax, where, title="", src_labels=("Voix 1", "Voix 2", "Voix 3"), colors=None):
    """Graphe à noeuds : where[i][j] = part (%) de la voix j envoyée vers la sortie i (colonnes à 100 %)."""
    from matplotlib.patches import FancyArrowPatch, Circle
    colors = colors or [BLUE, ORANGE, GREEN]
    ys, yo = [2.4, 1.2, 0.0], [1.9, 0.5]
    ax.set(xlim=(-0.5, 4.4), ylim=(-0.6, 3.0)); ax.axis("off")
    if title: ax.set_title(title, fontsize=14)
    for j in range(3):
        for i in range(2):
            w = where[i][j]
            if w < 3: continue
            ax.add_patch(FancyArrowPatch((0.35, ys[j]), (2.65, yo[i]), arrowstyle="-|>", mutation_scale=14,
                         lw=0.4 + w / 7, color=colors[j], alpha=0.75, connectionstyle="arc3,rad=0.0"))
            t = 0.33 if i == 0 else 0.62
            x, y = 0.35 + t * 2.3, ys[j] + t * (yo[i] - ys[j])
            ax.text(x, y + 0.08, f"{w:.0f} %", fontsize=11, color=colors[j], fontweight="bold", ha="center",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
    for j in range(3):
        ax.add_patch(Circle((0.1, ys[j]), 0.28, color=colors[j])); ax.text(0.1, ys[j], src_labels[j].split()[-1], color="white", ha="center", va="center", fontsize=14, fontweight="bold")
        ax.text(-0.25, ys[j], src_labels[j].split()[0], ha="right", va="center", fontsize=11, color=GREY)
    for i in range(2):
        ax.add_patch(FancyBboxPatchLike(ax, 2.9, yo[i], f"Sortie {i + 1}"))


def FancyBboxPatchLike(ax, x, y, label):
    from matplotlib.patches import FancyBboxPatch
    ax.text(x + 0.35, y, label, ha="center", va="center", fontsize=12, fontweight="bold", color="white", zorder=3)
    return FancyBboxPatch((x - 0.3, y - 0.3), 1.3, 0.6, boxstyle="round,pad=0.05", fc=NAVY, ec=NAVY, zorder=0)
