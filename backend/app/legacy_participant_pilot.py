"""Pilot deskriptif lokal satu peserta; tidak membuka split uji lama."""
import argparse
from collections import Counter
import hashlib
import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from .participant_pilot import (Entry, ROOT, evaluate_split, load_detector,
                                load_feature_models, load_local_detector,
                                observe, print_aggregate, references)
from .participant_validation import normalize


def audit_legacy(root, single_session=False):
    entries, seen, counts = [], set(), {}
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Folder peserta tidak tersedia atau tidak sah.")
    for name in ("latih1", "latih2", "validasi", "uji"):
        session = root / name
        if not session.is_dir() or session.is_symlink():
            raise ValueError("Sesi tidak tersedia atau tidak sah.")
        paths = sorted(session.iterdir())
        counts[name] = len(paths)
        for path in paths:
            if not path.is_file() or path.is_symlink() or path.suffix.lower() != ".jpg":
                raise ValueError("Berkas sesi tidak sah.")
            if name == "uji" or (single_session and name == "latih1"):
                continue
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest in seen:
                raise ValueError("Duplikat byte ditemukan pada sesi yang dibuka.")
            seen.add(digest)
            entries.append(Entry("p001", name, path, digest))
    return entries, counts


def quality(entries):
    import cv2
    detector, _ = load_local_detector()
    result = {}
    for name in ("latih1", "latih2", "validasi"):
        counts, sharpness = Counter(), []
        for entry in entries:
            if entry.session != name:
                continue
            data = entry.path.read_bytes()
            if hashlib.sha256(data).hexdigest() != entry.sha256:
                raise ValueError("Isi koleksi berubah setelah audit.")
            try:
                with Image.open(io.BytesIO(data)) as image:
                    if image.format != "JPEG" or image.width * image.height > 32_000_000:
                        raise UnidentifiedImageError()
                    rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
            except (OSError, Image.DecompressionBombError):
                counts["decode_gagal"] += 1
                continue
            count, crop = detector(rgb)
            if count != 1 or crop is None or not crop.size:
                counts["tanpa_wajah" if count == 0 else "wajah_ganda" if count > 1 else "crop_gagal"] += 1
                continue
            counts["satu_wajah"] += 1
            gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
            sharpness.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
        result[name] = {**counts, "median_varians_laplacian": float(np.median(sharpness)) if sharpness else None}
    return result


def single_session_reference(entries, models, detector):
    """Eksplorasi satu sesi; tidak memenuhi protokol referensi dua sesi."""
    probes = [observe(e, models, detector) for e in entries if e.session == "latih2"]
    usable = [p.feature for p in probes if p.feature is not None]
    if len(usable) < 10:
        raise ValueError("Sesi latih2 tidak memiliki minimal 10 sampel layak.")
    centroid = normalize(normalize(np.stack(usable)).mean(axis=0))
    return {"p001": centroid}, dict(Counter(p.failure for p in probes if p.failure)), len(usable)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("audit", "pilot", "pilot-single"))
    args = parser.parse_args()
    if input("Izinkan foto lama milik peserta untuk pilot lokal (tanpa uji)? Ketik YA: ").strip() != "YA":
        raise SystemExit("Dibatalkan.")
    try:
        single = args.phase == "pilot-single"
        entries, counts = audit_legacy(ROOT / "machine-learning/datasets/p001", single_session=single)
        print_aggregate({"jumlah": counts, "uji_hanya_metadata": True, "latih1_hanya_metadata": single,
                         "duplikat_byte_sesi_dibuka": 0})
        if args.phase == "audit":
            print_aggregate({"kualitas": quality(entries), "warning": "Varians Laplacian deskriptif; bukan ambang kualitas universal."})
            return
        detector, version = load_detector()
        models = load_feature_models()
        print("Model asli dimuat; membangun referensi sementara.", flush=True)
        if single:
            refs, rejected, usable = single_session_reference(entries, models, detector)
        else:
            refs, rejected = references(entries, models, detector)
            usable = counts["latih1"] + counts["latih2"] - sum(rejected.values())
        print("Referensi siap; mengevaluasi sesi validasi.", flush=True)
        _, _, scores, timing = evaluate_split(entries, "validasi", refs, models, detector)
        values = scores[np.isfinite(scores)]
        print_aggregate({"pilot_only": True, "single_session": single, "jumlah_model": len(models),
                         "reference_usable": usable, "probe_dengan_skor": len(values),
                         "mean_cosine": float(np.mean(values)) if len(values) else None,
                         "min_cosine": float(np.min(values)) if len(values) else None,
                         "median_cosine": float(np.median(values)) if len(values) else None,
                         "max_cosine": float(np.max(values)) if len(values) else None,
                         "reference_failures": rejected, "timing": timing, "detector": version,
                         "warning": "Deskriptif saja; near-duplicate belum ditinjau, tanpa ambang atau FAR/FRR."})
    except (ValueError, OSError, ImportError):
        raise SystemExit("Pilot berhenti: struktur, kualitas atau dependensi tidak memenuhi syarat.") from None


if __name__ == "__main__":
    main()
