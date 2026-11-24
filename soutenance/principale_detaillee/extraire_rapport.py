"""Extraction en LECTURE SEULE des sorties (figures, tableaux, écoutes) du rapport final.

Pour chaque cellule listée, toutes les sorties sont copiées dans `assets/rapport/` :
  c{cellule}_img{k}.png      figures
  c{cellule}_tab{k}.html     tableaux HTML (relus avec pandas.read_html)
  c{cellule}_aud{k}.wav      écoutes (libellé et section dans index.json)
Aucune inférence n'est relancée ; le MD5 du rapport est vérifié avant et après.
Usage : python "soutenance/principale_detaillee/extraire_rapport.py"
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE.parents[1] / "rapport_final.ipynb"
OUT = HERE / "assets" / "rapport"
CELLS = [11, 12, 19, 22, 25, 41, 43, 45, 47, 53, 56, 58, 60, 70, 73, 79, 81, 85, 87, 93, 96,
         98, 99, 101, 103, 107, 109, 111, 113, 114, 116, 122, 124, 131, 132, 135, 144, 146, 148, 150]


def main() -> None:
    before = hashlib.md5(REPORT.read_bytes()).hexdigest()
    nb = json.loads(REPORT.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    index = {}
    for c in CELLS:
        section, label, ni, nt, na = "", "", 0, 0, 0
        for o in nb["cells"][c].get("outputs", []):
            d = o.get("data", {})
            if "text/markdown" in d:
                txt = "".join(d["text/markdown"]).strip()
                if txt.startswith("#"):
                    section = txt.lstrip("# ").strip()
                else:
                    label = txt.strip("*").strip()
            if "image/png" in d:
                name = f"c{c}_img{ni}.png"; ni += 1
                (OUT / name).write_bytes(base64.b64decode("".join(d["image/png"])))
                index[name] = {"cellule": c, "section": section}
            html = "".join(d.get("text/html", ""))
            m = re.search(r'data:audio/wav;base64,([A-Za-z0-9+/=\s]+)"', html)
            if m:
                name = f"c{c}_aud{na}.wav"; na += 1
                (OUT / name).write_bytes(base64.b64decode(m.group(1)))
                index[name] = {"cellule": c, "section": section, "libelle": label}
            elif "<table" in html:
                name = f"c{c}_tab{nt}.html"; nt += 1
                (OUT / name).write_text(html, encoding="utf-8")
                index[name] = {"cellule": c, "section": section}
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False), encoding="utf-8")
    assert hashlib.md5(REPORT.read_bytes()).hexdigest() == before, "Rapport modifié !"
    print(f"{len(index)} éléments extraits ; rapport inchangé ({before}).")


if __name__ == "__main__":
    main()
