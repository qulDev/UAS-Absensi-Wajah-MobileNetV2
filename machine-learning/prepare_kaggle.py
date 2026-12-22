"""Bangun manifest lokal Kaggle untuk training dan validasi."""
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from preprocessing import crop_single_face

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "machine-learning/results/kaggle_split.json"
SEED = 17
MAX_DISTANCE = 4


def fingerprint(image):
    pixels = np.asarray(image.convert("L").resize((9, 8), Image.Resampling.LANCZOS))
    return int.from_bytes(np.packbits(pixels[:, 1:] > pixels[:, :-1]).tobytes(), "big")


def inspect_images():
    with (ROOT / "datasets/Dataset.xls").open(encoding="utf-8-sig", newline="") as stream:
        metadata = list(csv.DictReader(stream))
    if len({row["id"] for row in metadata}) != len(metadata):
        raise ValueError("ID Kaggle berulang pada metadata.")
    rows, excluded = [], Counter()
    for row in sorted(metadata, key=lambda item: item["id"]):
        name, label = row["id"], row["label"]
        if not label or Path(name).name != name or Path(name).stem.rsplit("_", 1)[0] != label:
            raise ValueError("ID dan label Kaggle tidak cocok.")
        original = ROOT / "datasets/Original Images" / label / name
        face = ROOT / "datasets/Faces" / name
        try:
            with Image.open(original) as source, Image.open(face) as paired:
                rgb = ImageOps.exif_transpose(source).convert("RGB")
                count, _ = crop_single_face(np.asarray(rgb))
                hashes = (fingerprint(rgb), fingerprint(paired))
            exact = tuple(hashlib.sha256(path.read_bytes()).digest() for path in (original, face))
        except (OSError, ValueError, Image.DecompressionBombError):
            excluded["berkas_hilang_atau_rusak"] += 1
            continue
        rows.append((original.relative_to(ROOT).as_posix(), label, count, hashes, exact))
    return rows, excluded


def group_duplicates(rows):
    parents = list(range(len(rows)))

    def root(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for index, (_, _, _, (full, crop), (full_sha, crop_sha)) in enumerate(rows):
        for earlier in range(index):
            _, _, _, (other_full, other_crop), (other_full_sha, other_crop_sha) = rows[earlier]
            if (full_sha == other_full_sha or crop_sha == other_crop_sha
                    or (full ^ other_full).bit_count() <= MAX_DISTANCE
                    or (crop ^ other_crop).bit_count() <= MAX_DISTANCE):
                parents[root(index)] = root(earlier)
    groups = defaultdict(list)
    for index, row in enumerate(rows):
        groups[root(index)].append(row)
    return groups.values()


def make_manifest(rows, excluded):
    by_label = defaultdict(list)
    for group in group_duplicates(rows):
        if len({row[1] for row in group}) != 1:
            excluded["kelompok_lintas_label"] += len(group)
            continue
        eligible = [row for row in group if row[2] == 1]
        excluded["tanpa_deteksi"] += sum(row[2] == 0 for row in group)
        excluded["beberapa_deteksi"] += sum(row[2] > 1 for row in group)
        if eligible:
            path, label, *_ = eligible[0]
            by_label[label].append(path)
            excluded["duplikat"] += len(eligible) - 1
    randomizer = random.Random(SEED)
    records, classes = [], []
    for label, paths in sorted(by_label.items()):
        if len(paths) < 2:
            excluded["kelas_kurang_sampel"] += len(paths)
            continue
        label_id = len(classes)
        classes.append(label)
        randomizer.shuffle(paths)
        val_count = max(1, round(len(paths) * 0.2))
        for index, path in enumerate(paths):
            records.append({"path": path, "label_id": label_id,
                            "split": "validasi" if index < val_count else "latih"})
    if len(classes) < 2:
        raise ValueError("Dataset perlu sedikitnya dua kelas yang memenuhi syarat.")
    return {"seed": SEED, "dhash_max_distance": MAX_DISTANCE, "classes": classes,
            "records": records, "excluded": dict(excluded)}


if __name__ == "__main__":
    rows, excluded = inspect_images()
    manifest = make_manifest(rows, excluded)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    temporary.replace(OUTPUT)
    print("Kelas:", len(manifest["classes"]))
    print("Jumlah per split:", dict(Counter(record["split"] for record in manifest["records"])))
    print("Penyaringan:", manifest["excluded"])
