"""UAS-13B: audit, kalibrasi dan uji offline pada koleksi pilot-r1 yang berizin."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError, __version__ as PIL_VERSION

from .dl_features import extract_features, load_feature_models, synthetic_batch
from .dl_inference import ROOT, FINAL_SHA256, TF_VERSION, KERAS_VERSION, preprocess
from .participant_validation import (PROTOCOL, UNKNOWN, Limits, Probe, calibrate, identification,
                                     make_reference, normalize, passes_identification, passes_verification,
                                     score_probes, similarities, verification)

COLLECTION = ROOT / "machine-learning/datasets/pilot-r1"
RESULTS = ROOT / "machine-learning/results/pilot-r1"
SESSIONS = ("latih1", "latih2", "validasi", "uji")


@dataclass(frozen=True)
class Entry:
    identity: str
    session: str
    path: Path
    sha256: str


def audit(root, minimum=20):
    """Baca hash file saja; nama dan fingerprint per foto tidak dicetak."""
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Koleksi pilot-r1 baru belum tersedia.")
    entries, seen = [], set()
    for person in sorted(root.iterdir()):
        if person.is_symlink() or not person.is_dir() or not re.fullmatch(r"[pu][0-9]{3}", person.name):
            raise ValueError("Struktur koleksi tidak sah; gunakan kode internal.")
        sessions = sorted(person.iterdir())
        names = {s.name for s in sessions}
        if (person.name.startswith("p") and names != set(SESSIONS)
                or person.name.startswith("u") and names not in ({"validasi"}, {"uji"})):
            raise ValueError("Sesi peserta/relawan belum lengkap atau relawan melintasi split.")
        for session in sessions:
            if not session.is_dir() or session.is_symlink():
                raise ValueError("Direktori sesi tidak sah.")
            files = sorted(session.iterdir())
            if len(files) < minimum:
                raise ValueError("Satu atau lebih sesi belum mencapai target 20 sampel.")
            for path in files:
                if (not path.is_file() or path.is_symlink() or path.suffix.lower() != ".jpg"
                        or not re.fullmatch(r"[0-9a-f]{32}", path.stem)):
                    raise ValueError("Hanya JPG keluaran capture.py diizinkan.")
                with path.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                if digest in seen:
                    raise ValueError("Duplikat byte ditemukan; tinjau koleksi sebelum evaluasi.")
                seen.add(digest)
                entries.append(Entry(person.name, session.name, path, digest))
    if not any(e.identity.startswith("p") for e in entries):
        raise ValueError("Belum ada peserta baru.")
    return entries


def fingerprint(entries, root):
    payload = [(e.path.relative_to(root).as_posix(), e.sha256) for e in entries]
    return hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


def summary(entries):
    counts = Counter(("peserta" if e.identity.startswith("p") else "asing", e.session) for e in entries)
    return {"peserta": len({e.identity for e in entries if e.identity.startswith("p")}),
            "asing_validasi": len({e.identity for e in entries if e.identity.startswith("u") and e.session == "validasi"}),
            "asing_uji": len({e.identity for e in entries if e.identity.startswith("u") and e.session == "uji"}),
            "jumlah": {f"{key[0]}_{key[1]}": value for key, value in sorted(counts.items())}}


def ensure_full(entries):
    counts = summary(entries)
    if counts["peserta"] < 2 or not counts["asing_validasi"] or not counts["asing_uji"]:
        raise ValueError("Kalibrasi penuh perlu minimal dua peserta dan relawan asing berbeda pada validasi/uji.")


def load_local_detector(kind="haar"):
    if kind == "yunet":
        from .yunet import load
        return load()
    if kind != "haar":
        raise ValueError("Detektor tidak dikenal.")
    import cv2
    spec = importlib.util.spec_from_file_location("pilot_preprocessing", ROOT / "machine-learning/preprocessing.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.DETECTOR.empty():
        raise ValueError("Detektor crop tidak tersedia.")
    return module.crop_single_face, cv2.__version__


def load_detector(kind="haar"):
    """Jika OpenCV terpisah dari Keras, jalankan crop lokal melalui pipe memori."""
    try:
        detector, version = load_local_detector(kind)
        return detector, version + "|in-process"
    except ModuleNotFoundError as error:
        if error.name != "cv2":
            raise
    python = ROOT / ".venv/Scripts/python.exe"
    if not python.is_file():
        python = ROOT / ".venv/bin/python"
    if not python.is_file():
        raise ValueError("Environment OpenCV proyek belum tersedia.")
    command = [str(python), "-B", "-m", "backend.app.pilot_crop_worker", kind]
    version = subprocess.run(command + ["--version"], cwd=ROOT, capture_output=True, timeout=20)
    if version.returncode or not version.stdout.strip():
        raise ValueError("Detektor OpenCV di environment utama tidak tersedia.")

    def detect(rgb):
        h, w = rgb.shape[:2]
        if rgb.shape != (h, w, 3) or rgb.dtype != np.uint8 or not 0 < h*w <= 32_000_000:
            raise ValueError("Gambar RGB untuk detektor tidak sah.")
        payload = struct.pack("!II", w, h) + rgb.tobytes()
        result = subprocess.run(command, cwd=ROOT, input=payload, capture_output=True, timeout=20)
        if result.returncode or len(result.stdout) < 12:
            raise ValueError("Worker deteksi gagal.")
        count, width, height = struct.unpack("!III", result.stdout[:12])
        raw = result.stdout[12:]
        if count == 1 and 0 < width <= w and 0 < height <= h and len(raw) == width*height*3:
            return count, np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3)
        if width == height == 0 and not raw:
            return count, None
        raise ValueError("Respons detektor tidak sah.")

    return detect, version.stdout.decode("ascii").strip() + "|local-worker"


def observe(entry, models, detector):
    start = perf_counter()
    feature, reason = None, None
    try:
        # Ikat gambar yang dibaca ke audit, tanpa menyimpan crop atau fitur.
        import io
        data = entry.path.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry.sha256:
            raise ValueError("Isi koleksi berubah setelah audit.")
        with Image.open(io.BytesIO(data)) as image:
            if image.format != "JPEG" or image.width * image.height > 32_000_000:
                raise UnidentifiedImageError("Format/dimensi tidak sah.")
            rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        reason = "decode_gagal"
    if reason is None:
        count, crop = detector(rgb)
        if count != 1 or crop is None or not crop.size:
            reason = "tanpa_wajah" if count == 0 else "wajah_ganda" if count > 1 else "crop_gagal"
        else:
            # Gunakan preprocessing Keras FINAL, bukan normalisasi PyTorch.
            feature = extract_features(models, preprocess(Image.fromarray(crop))[None, ...])[0]
            try:
                normalize(feature)
            except ValueError:
                feature, reason = None, "fitur_tidak_sah"
    return Probe(entry.identity, feature, reason, (perf_counter() - start) * 1000)


def references(entries, models, detector, min_usable=10):
    refs, rejected = {}, Counter()
    for identity in sorted({e.identity for e in entries if e.identity.startswith("p")}):
        sessions = []
        for name in ("latih1", "latih2"):
            values = [observe(e, models, detector) for e in entries if e.identity == identity and e.session == name]
            rejected.update(p.failure for p in values if p.failure)
            usable = [p.feature for p in values if p.feature is not None]
            if len(usable) < min_usable:
                raise ValueError("Sesi referensi tidak memiliki minimal 10 sampel layak.")
            sessions.append(usable)
        refs[identity] = make_reference(*sessions)
    return refs, dict(rejected)


def evaluate_split(entries, split, refs, models, detector):
    probes, times, rows, actual = [], [], [], []
    for entry in entries:
        if entry.session != split:
            continue
        probe = observe(entry, models, detector)
        start = perf_counter()
        labels, identity, scores = score_probes(refs, [probe])
        times.append(probe.latency_ms + (perf_counter() - start) * 1000)
        probes.append(probe)
        rows.append(scores[0])
        actual.append(identity[0])
    if not rows:
        raise ValueError("Split evaluasi kosong.")
    return labels, tuple(actual), np.stack(rows), {
        "attempts": len(probes),
        "failures": dict(Counter(p.failure for p in probes if p.failure)),
        "failures_known": dict(Counter(p.failure for p in probes if p.failure and p.identity in refs)),
        "failures_foreign": dict(Counter(p.failure for p in probes if p.failure and p.identity not in refs)),
        "median_ms": float(np.median(times)), "p95_ms": float(np.percentile(times, 95)),
    }


def peak_memory_mib():
    # Peak working set Windows / peak RSS Linux, bukan hanya ukuran model.
    import sys
    if sys.platform == "win32":
        import ctypes as c
        from ctypes import wintypes as w
        class Counters(c.Structure):
            _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD)] + [
                (name, c.c_size_t) for name in ("PeakWorkingSetSize", "WorkingSetSize",
                    "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
        counters = Counters()
        counters.cb = c.sizeof(counters)
        process = c.windll.kernel32.GetCurrentProcess
        process.restype = w.HANDLE
        get_info = c.windll.psapi.GetProcessMemoryInfo
        get_info.argtypes = [w.HANDLE, c.POINTER(Counters), w.DWORD]
        if not get_info(process(), c.byref(counters), counters.cb):
            return None
        return counters.PeakWorkingSetSize / 2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == "darwin" else 1024)


def report(labels, actual, scores, timing, thresholds, limits):
    ident = identification(labels, actual, scores, thresholds["identification"])
    check = verification(labels, actual, scores, thresholds["verification"])
    return {"identification": ident, "verification": check, "timing": timing,
            "criteria_met": (passes_identification(ident, limits) and passes_verification(check, limits)
                             and timing["p95_ms"] <= limits.p95_ms),
            "stable_frames_not_validated": True}


def contract_for(manifest, cv_version):
    sources = ("backend/app/participant_validation.py", "backend/app/participant_pilot.py",
               "backend/app/pilot_crop_worker.py", "backend/app/dl_features.py",
               "backend/app/dl_inference.py", "machine-learning/preprocessing.py")
    if "yunet:" in cv_version:
        sources += ("backend/app/yunet.py",)
    return {"protocol": PROTOCOL, "models": FINAL_SHA256, "tensorflow": TF_VERSION,
            "keras": KERAS_VERSION, "opencv": cv_version, "numpy": np.__version__,
            "pillow": PIL_VERSION, "python": list(sys.version_info[:3]), "dataset": manifest,
            "sources": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in sources}}


def print_aggregate(value):
    print(json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False), flush=True)


def write_once(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)


def synthetic_check():
    """Menguji sambungan ekstraktor asli dan skor tanpa data wajah."""
    start = perf_counter()
    models = load_feature_models()
    load_seconds = perf_counter() - start
    pattern = synthetic_batch()
    features = extract_features(models, pattern)
    reference = make_reference(features, features)
    repeat = extract_features(models, pattern)[0]
    same = float(similarities([reference], repeat)[0])
    inverse = extract_features(models, -pattern)[0]
    other = float(similarities([reference], inverse)[0])
    if not np.isclose(same, 1, rtol=1e-5, atol=1e-5):
        raise ValueError("Skor pola ulangan tidak konsisten.")
    print_aggregate({"synthetic_only": True, "models": len(models), "feature_shape": list(features.shape),
                     "repeat_cosine": same, "inverse_pattern_cosine": other,
                     "load_seconds": load_seconds, "peak_memory_mib": peak_memory_mib(),
                     "warning": "Pola RGB bukan wajah; tidak mengukur akurasi atau FAR/FRR."})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("synthetic", "audit", "pilot", "calibrate", "test"))
    parser.add_argument("--detector", choices=("haar", "yunet"), default="haar")
    parser.add_argument("--max-far", type=float)
    parser.add_argument("--max-frr", type=float)
    parser.add_argument("--max-wrong", type=float)
    parser.add_argument("--max-p95-ms", type=float)
    args = parser.parse_args()
    limits_values = (args.max_far, args.max_frr, args.max_wrong, args.max_p95_ms)
    if args.phase == "calibrate":
        if any(v is None for v in limits_values):
            parser.error("Tetapkan empat batas yang disepakati sebelum kalibrasi.")
        limits = Limits(*limits_values)
    elif any(v is not None for v in limits_values):
        parser.error("Batas hanya boleh ditetapkan pada calibrate.")
    if args.detector == "yunet" and args.phase in ("synthetic", "audit"):
        parser.error("Gunakan backend.app.yunet preflight untuk detektor.")
    if args.phase == "synthetic":
        synthetic_check()
        return
    if input("Semua foto pilot-r1 baru berizin untuk fase ini, split dan near-duplicate telah ditinjau? Ketik YA: ").strip() != "YA":
        raise SystemExit("Dibatalkan; tidak membaca koleksi.")
    try:
        entries = audit(COLLECTION)
        print_aggregate(summary(entries))
        if args.phase == "audit":
            return
        lock_path = RESULTS / "validation-lock.json"
        marker = RESULTS / "test-started.json"
        if args.phase in ("calibrate", "test"):
            ensure_full(entries)
        if args.phase == "calibrate" and (lock_path.exists() or marker.exists()):
            raise ValueError("Kalibrasi sudah dikunci; jangan memilih ulang berdasarkan uji.")
        if args.phase == "test" and (not lock_path.is_file() or marker.exists()):
            raise ValueError("Kunci validasi diperlukan dan uji akhir hanya boleh dimulai sekali.")
        if args.phase == "pilot" and marker.exists():
            raise ValueError("Uji akhir sudah dimulai; evaluasi tambahan memerlukan keputusan tim.")
        detector, cv_version = load_detector(args.detector)
        manifest = fingerprint(entries, COLLECTION)
        contract = contract_for(manifest, cv_version)
        if args.phase == "test":
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            if lock["contract"] != contract or not lock["validation"]["criteria_met"]:
                raise ValueError("Kontrak atau hasil validasi terkunci tidak sesuai.")
            limits = Limits(**lock["limits"])
        start = perf_counter()
        models = load_feature_models()
        load_seconds = perf_counter() - start
        for _ in range(2):
            extract_features(models, synthetic_batch())
        refs, reference_failures = references(entries, models, detector)
        if args.phase == "test":
            write_once(marker, {"protocol": PROTOCOL, "dataset": manifest})
        split = "uji" if args.phase == "test" else "validasi"
        labels, actual, scores, timing = evaluate_split(entries, split, refs, models, detector)
        timing.update({"load_seconds": load_seconds, "peak_memory_mib": peak_memory_mib(),
                       "reference_failures": reference_failures, "detector": cv_version})
        if args.phase == "pilot":
            values = [float(scores[i, labels.index(a)]) for i, a in enumerate(actual)
                      if a != UNKNOWN and np.isfinite(scores[i, labels.index(a)])]
            print_aggregate({"pilot_only": True, "genuine_probes_scored": len(values),
                             "mean_cosine": float(np.mean(values)) if values else None, "timing": timing,
                             "warning": "Tidak mengukur FAR/FRR terkunci atau membuktikan identitas."})
            return
        frozen = calibrate(labels, actual, scores, limits) if args.phase == "calibrate" else lock["thresholds"]
        result = report(labels, actual, scores, timing, frozen, limits)
        print_aggregate({"phase": args.phase, "thresholds": frozen, "result": result})
        if args.phase == "calibrate" and result["criteria_met"]:
            write_once(lock_path, {"contract": contract, "thresholds": frozen,
                                   "limits": asdict(limits), "validation": result})
        elif args.phase == "test":
            write_once(RESULTS / "test-aggregate.json", result)
        if not result["criteria_met"]:
            raise ValueError("Kriteria tidak terpenuhi. Tahan integrasi nyata.")
        print("Kriteria foto terpenuhi; aturan antarframe tetap perlu uji fisik. Belum boleh aktivasi.")
    except (OSError, ValueError, ImportError, subprocess.SubprocessError) as error:
        # Pesan OSError dapat memuat path personal, jangan dicetak.
        raise SystemExit(str(error) if isinstance(error, ValueError) else
                         "Berkas atau dependensi pilot tidak tersedia.") from None


if __name__ == "__main__":
    main()
