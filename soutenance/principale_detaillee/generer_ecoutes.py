"""Écoutes complémentaires C2 / C3 / C4 et estimation du genre (F0) — sans nouvelle campagne.

Reprend EXACTEMENT le protocole du rapport (cellules 54, 70, 73 : p5_unit_voice, p5_mix, p5_echo,
pic 0,7) sur les paires réelles de `selection_paires.csv`. Chaque exemple est ré-inféré puis son score
est comparé au CSV de la campagne (tolérance 0,1 dB) : on entend donc bien le cas mesuré.

Sorties : assets/ecoutes/*.wav, index.json, genres.csv
Usage   : python "soutenance/principale_detaillee/generer_ecoutes.py"   (env. audio_sep, checkpoint en cache)
"""
from __future__ import annotations

import json
import os
from math import gcd
from pathlib import Path

os.environ.setdefault("MKL_THREADING_LAYER", "SEQUENTIAL")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
import pandas as pd
import soundfile as sf
import torch
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # racine du dépôt
P5 = ROOT / "results" / "partie5" / "seed2026_n500_sr8000_dur3"
OUT = HERE / "assets" / "ecoutes"
SR, N = 8000, 24000
TOL = 0.1


# ----------------------------------------------------------------- protocole du rapport (cellule 54)
def rms(x):
    a = np.asarray(x, np.float64); return float(np.sqrt(np.mean(a * a)))


def read(path):
    x, sr = sf.read(path, dtype="float32", always_2d=False)
    if x.ndim > 1: x = x.mean(axis=1)
    if sr != SR:
        d = gcd(sr, SR); x = resample_poly(x, SR // d, sr // d)
    return np.pad(np.asarray(x[:N], np.float32), (0, max(0, N - len(x)))).astype(np.float32)


def unit_voice(path):
    x = read(path); x -= x.mean(); return (x / rms(x)).astype(np.float32)


def mix(pair, sir=0):
    a = unit_voice(pair["voice1"]); b = unit_voice(pair["voice2"]) * (10 ** (-sir / 20))
    y = a + b; s = 0.7 / max(float(np.max(np.abs(y))), 1e-7)
    return a * s, b * s, y * s


def echo(a, gain, delay_ms):
    k = int(round(SR * delay_ms / 1000)); d = np.zeros_like(a)
    if k < len(a): d[k:] = a[:-k]
    return (a + gain * d).astype(np.float32)


def sisdr(est, ref):
    a = np.asarray(est, np.float64) - np.mean(est); b = np.asarray(ref, np.float64) - np.mean(ref)
    p = np.dot(a, b) / (np.dot(b, b) + 1e-12) * b; e = a - p
    return float(10 * np.log10((np.dot(p, p) + 1e-12) / (np.dot(e, e) + 1e-12)))


def load_model():
    from asteroid.models import BaseModel
    try:
        from numpy._core.multiarray import scalar
    except ImportError:
        from numpy.core.multiarray import scalar
    with torch.serialization.safe_globals([(scalar, "numpy.core.multiarray.scalar"), scalar, np.dtype, type(np.dtype("float64"))]):
        return BaseModel.from_pretrained("JorisCos/ConvTasNet_Libri2Mix_sepclean_8k").eval()


def infer(model, y):
    with torch.inference_mode():
        return model(torch.from_numpy(np.asarray(y, np.float32))[None])[0].numpy()[:, :len(y)]


def save(name, x, index, **meta):
    sf.write(OUT / name, 0.9 * x / (np.max(np.abs(x)) + 1e-12), SR, subtype="PCM_16")
    index[name] = meta


def check(label, got, ref):
    assert abs(got - ref) < TOL, f"{label} : {got:.3f} recalculé contre {ref:.3f} sauvegardé"


# ----------------------------------------------------------------- F0 (estimation du genre)
def median_f0(x):
    f = 400; h = 160; vals = []
    for i in range(0, len(x) - f, h):
        fr = x[i:i + f] - x[i:i + f].mean()
        if rms(fr) < 0.3 * rms(x): continue
        ac = np.correlate(fr, fr, "full")[f - 1:]
        lo, hi = SR // 400, SR // 60
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.3 * ac[0]: vals.append(SR / k)
    return float(np.median(vals)) if vals else np.nan


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pairs = pd.read_csv(P5 / "selection_paires.csv", dtype=str).set_index("pair_id")
    C2 = pd.read_csv(P5 / "C2.csv"); C3 = pd.read_csv(P5 / "C3.csv"); C4 = pd.read_csv(P5 / "C4.csv")
    model = load_model(); index = {}

    # C2 : la paire médiane p0191 à plusieurs SIR — mélange + 2 sorties appariées
    pid = "p0191"; pr = pairs.loc[pid]
    for sir in (-10, 0, 10, 20):
        a, b, y = mix(pr, sir); out = infer(model, y)
        if sisdr(out[1], a) + sisdr(out[0], b) > sisdr(out[0], a) + sisdr(out[1], b): out = out[::-1]
        row = C2[(C2.pair_id == pid) & (C2.sir_db == sir)].iloc[0]
        q1, q2 = sisdr(out[0], a), sisdr(out[1], b)
        check(f"C2 {sir} v1", q1, row.sisdr1); check(f"C2 {sir} v2", q2, row.sisdr2)
        save(f"c2_sir{sir:+d}_melange.wav", y, index, sir=sir)
        save(f"c2_sir{sir:+d}_sortie1.wav", out[0], index, sir=sir, sisdr=round(q1, 2), sdri=round(float(row.sdri1), 2))
        save(f"c2_sir{sir:+d}_sortie2.wav", out[1], index, sir=sir, sisdr=round(q2, 2), sdri=round(float(row.sdri2), 2))

    # C3 : cas typique (médiane) et pire cas (énergie secondaire maximale)
    typ = C3.iloc[(C3.sisdr_voice - C3.sisdr_voice.median()).abs().argmin()]
    worst = C3.loc[C3.secondary_energy_fraction.idxmax()]
    for tag, row in [("typique", typ), ("pire", worst)]:
        a = unit_voice(pairs.loc[row.pair_id, "voice1"]); a = (a * (0.7 / np.max(np.abs(a)))).astype(np.float32)
        out = infer(model, a); sc = [sisdr(o, a) for o in out]; m = int(np.argmax(sc))
        ee = np.array([np.mean(np.asarray(o, np.float64) ** 2) for o in out]); frac = float(ee[1 - m] / ee.sum())
        check(f"C3 {tag}", sc[m], row.sisdr_voice); assert abs(frac - row.secondary_energy_fraction) < 0.01
        save(f"c3_{tag}_entree.wav", a, index, pair=row.pair_id)
        save(f"c3_{tag}_principale.wav", out[m], index, pair=row.pair_id, sisdr=round(sc[m], 2))
        save(f"c3_{tag}_secondaire.wav", out[1 - m], index, pair=row.pair_id, energie=round(frac * 100, 1))

    # C4 : même voix (p0191), alpha = 0,2 / 0,5 / 0,8 à 100 ms, et alpha = 0,8 à 200 ms
    for g, dms in [(0.2, 100), (0.5, 100), (0.8, 100), (0.8, 200)]:
        clean = unit_voice(pr["voice1"]); y = echo(clean, g, dms); f = 0.7 / np.max(np.abs(y)); clean, y = clean * f, y * f
        out = infer(model, y); sc = [sisdr(o, clean) for o in out]; m = int(np.argmax(sc))
        ee = np.array([np.mean(np.asarray(o, np.float64) ** 2) for o in out]); frac = float(ee[1 - m] / ee.sum())
        row = C4[(C4.pair_id == pid) & (C4.gain == g) & (C4.delay_ms == dms)].iloc[0]
        check(f"C4 {g}/{dms}", sc[m], row.sisdr_dry)
        tag = f"c4_a{int(g * 10)}_t{dms}"
        save(f"{tag}_entree.wav", y, index, alpha=g, tau=dms, sisdr_entree=round(sisdr(y, clean), 2))
        save(f"{tag}_principale.wav", out[m], index, alpha=g, tau=dms, sisdr=round(sc[m], 2), gain=round(float(row.gain_vs_echo_input), 2))
        save(f"{tag}_secondaire.wav", out[1 - m], index, alpha=g, tau=dms, energie=round(frac * 100, 1))
    save("c4_voix_seche.wav", unit_voice(pr["voice1"]), index, pair=pid)

    # Genre estimé par F0 médiane pour les 1 000 voix de C1 (exploratoire)
    rows = []
    for p, r in pairs.iterrows():
        f1, f2 = median_f0(read(r.voice1)), median_f0(read(r.voice2))
        rows.append(dict(pair_id=p, f0_1=f1, f0_2=f2))
    g = pd.DataFrame(rows)
    for k in (1, 2): g[f"genre_{k}"] = np.where(g[f"f0_{k}"] < 165, "H", "F")
    g["type"] = np.where(g.genre_1 == g.genre_2, "même genre", "genres mixtes")
    g["ecart_f0"] = (g.f0_1 - g.f0_2).abs()
    g.to_csv(OUT / "genres.csv", index=False)
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(index)} écoutes vérifiées ; genres : {g.type.value_counts().to_dict()}")


if __name__ == "__main__":
    main()
