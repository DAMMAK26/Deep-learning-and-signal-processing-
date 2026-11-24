"""Téléchargement des corpus publics (LibriSpeech test-clean, ESC-50) dans data/.

Usage (depuis la racine du dépôt) : python scripts/download_data.py --speech --esc50
                                     python scripts/download_data.py --speech
"""
from __future__ import annotations
import argparse
import csv
import shutil
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # racine du dépôt
DATA = ROOT / "data"
OPENS_AUDIO = [
    "https://www.openslr.org/resources/12/test-clean.tar.gz",
    "https://openslr.elda.org/resources/12/test-clean.tar.gz",
]
ESC_URLS = [
    "https://codeload.github.com/karolpiczak/ESC-50/zip/refs/heads/master",
]


def download(urls: list[str], dest: Path, tries: int = 3) -> Path:
    """Téléchargement avec reprise HTTP Range si serveur compatible."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    for url in urls:
        for attempt in range(1, tries + 1):
            try:
                offset = part.stat().st_size if part.exists() else 0
                request = urllib.request.Request(url, headers={"User-Agent": "sep-audio-study/1.0"})
                if offset:
                    request.add_header("Range", f"bytes={offset}-")
                with urllib.request.urlopen(request, timeout=90) as resp:
                    status = resp.status
                    mode = "ab" if offset and status == 206 else "wb"
                    size = int(resp.headers.get("Content-Length", "0"))
                    with part.open(mode) as out:
                        copied = 0
                        while True:
                            block = resp.read(1024 * 1024)
                            if not block:
                                break
                            out.write(block)
                            copied += len(block)
                            if copied % (32 * 1024 * 1024) < 1024 * 1024:
                                print(f"  {part.name}: {(offset if mode=='ab' else 0)+copied} octets")
                if size and copied != size:
                    raise IOError(f"Téléchargement incomplet ({copied}/{size} octets)")
                part.replace(dest)
                return dest
            except Exception as exc:
                print(f"Échec {url}, tentative {attempt}: {exc}")
                time.sleep(2 * attempt)
    raise RuntimeError(f"Impossible de télécharger {dest.name}; relancez la commande plus tard.")


def fetch_speech() -> None:
    target = DATA / "librispeech" / "LibriSpeech" / "test-clean"
    if target.exists() and len(list(target.rglob("*.flac"))) >= 100:
        print("LibriSpeech test-clean déjà présent.")
        return
    archive = download(OPENS_AUDIO, DATA / "_archives" / "test-clean.tar.gz")
    base = DATA / "librispeech"
    base.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tar:
        # Archive officielle : ne sortir que les fichiers du sous-arbre prévu.
        for member in tar:
            parts = Path(member.name).parts
            if (len(parts) < 3 or parts[:2] != ("LibriSpeech", "test-clean")
                    or not (member.isfile() or member.isdir()) or member.issym() or member.islnk()):
                continue
            output = base.joinpath(*parts)
            if member.isdir():
                output.mkdir(parents=True, exist_ok=True)
            else:
                output.parent.mkdir(parents=True, exist_ok=True)
                fileobj = tar.extractfile(member)
                if fileobj:
                    with output.open("wb") as fh:
                        shutil.copyfileobj(fileobj, fh)
    print("LibriSpeech: extraction terminée ->", target)
    archive.unlink(missing_ok=True)


def fetch_esc50() -> None:
    target = DATA / "esc50"
    if (target / "meta" / "esc50.csv").exists() and len(list((target / "audio").glob("*.wav"))) >= 10:
        print("ESC-50 déjà présent.")
        return
    archive = download(ESC_URLS, DATA / "_archives" / "ESC-50.zip")
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        candidates = zf.namelist()
        meta = next((s for s in candidates if s.endswith("/meta/esc50.csv")), None)
        if meta is None:
            raise RuntimeError("Métadonnées ESC-50 absentes de l'archive.")
        (target / "meta").mkdir(parents=True, exist_ok=True)
        with zf.open(meta) as src, (target / "meta" / "esc50.csv").open("wb") as dst:
            shutil.copyfileobj(src, dst)
        with (target / "meta" / "esc50.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        # Seules les deux catégories de l'étude sont extraites.
        selected = {r["filename"] for r in rows if r["category"] in {"train", "chirping_birds"}}
        (target / "audio").mkdir(parents=True, exist_ok=True)
        for entry in candidates:
            if "/audio/" in entry and Path(entry).name in selected:
                with zf.open(entry) as src, (target / "audio" / Path(entry).name).open("wb") as dst:
                    shutil.copyfileobj(src, dst)
    print(f"ESC-50: {len(selected)} sons train/oiseaux extraits -> {target}")
    archive.unlink(missing_ok=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--speech", action="store_true", help="LibriSpeech test-clean (~346 Mo compressé)")
    ap.add_argument("--esc50", action="store_true", help="ESC-50 (~600 Mo compressé), ne conserve que train/oiseaux")
    args = ap.parse_args()
    if not (args.speech or args.esc50):
        ap.print_help()
    else:
        if args.speech:
            fetch_speech()
        if args.esc50:
            fetch_esc50()
        print("Préparation des données terminée.")
