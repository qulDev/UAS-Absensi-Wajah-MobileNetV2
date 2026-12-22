"""Audit baca-saja. Keluaran hanya berisi statistik agregat."""
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "datasets"


def audit_folder(folder, labels):
    files = [p for p in folder.rglob("*") if p.is_file()]
    ids = Counter(p.name for p in files)
    hashes = defaultdict(list)
    damaged = mismatched = 0
    for path in files:
        label = labels.get(path.name)
        if path.stem.rsplit("_", 1)[0] != label or (
            folder.name == "Original Images" and path.parent.name != label
        ):
            mismatched += 1
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").digest()
        hashes[digest].append(path.name)
        try:
            with Image.open(path) as image:
                image.convert("RGB").load()
        except (OSError, ValueError, Image.DecompressionBombError):
            damaged += 1

    repeated = [group for group in hashes.values() if len(group) > 1]
    conflicts = sum(len({labels.get(i) for i in group}) > 1 for group in repeated)
    print(f"{folder.name} | {len(files)} berkas | ID hilang {len(labels.keys() - ids.keys())}"
          f" | ID ekstra {len(ids.keys() - labels.keys())} | ID berulang {len(files) - len(ids)}"
          f" | label tidak cocok {mismatched} | gagal decode {damaged}")
    print(f"Grup SHA-256 berulang {len(repeated)} | salinan tambahan {len(files) - len(hashes)}"
          f" | grup lintas label {conflicts}")
    return hashes


def main():
    with (ROOT / "Dataset.xls").open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows, None) != ["id", "label"]:
            raise ValueError("Header metadata harus id,label")
        labels = {}
        for key, label in rows:
            if not key.strip() or not label.strip() or key in labels:
                raise ValueError("ID berulang atau kolom kosong pada metadata")
            labels[key] = label
    counts = sorted(Counter(labels.values()).values())
    print(f"{len(labels)} ID | {len(counts)} kelas | median {median(counts)}")
    print("Jumlah per kelas, terurut:", counts)
    faces = audit_folder(ROOT / "Faces", labels)
    originals = audit_folder(ROOT / "Original Images", labels)
    common = faces.keys() & originals.keys()
    print("Hash sama antar-folder:", len(common))
    print("Konflik label antar-folder:", sum(
        len({labels.get(key) for key in faces[h] + originals[h]}) > 1 for h in common
    ))


if __name__ == "__main__":
    main()
