"""YuNet CPU untuk evaluasi lokal UAS-13D. Tidak memuat bobot pengenal."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
from time import perf_counter
from urllib.request import urlopen

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "machine-learning/models/face_detection_yunet_2023mar.onnx"
URL = "https://huggingface.co/opencv/face_detection_yunet/resolve/main/" + MODEL.name
SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
SIZE, SCORE, NMS, TOP_K, MARGIN = 320, .9, .3, 5000, .15


def verify(data):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Checksum YuNet berbeda. Model tidak digunakan.")


def download():
    if MODEL.exists():
        verify(MODEL.read_bytes())
        return
    with urlopen(URL, timeout=30) as response:
        data = response.read(1_000_000)
    verify(data)
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    with MODEL.open("xb") as stream:
        stream.write(data)


def crop(rgb, detector):
    import cv2
    if (rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3
            or not 0 < rgb.shape[0] * rgb.shape[1] <= 32_000_000):
        raise ValueError("Masukan RGB tidak sah.")
    h, w = rgb.shape[:2]
    scale = SIZE / max(h, w)
    rw, rh = max(1, round(w * scale)), max(1, round(h * scale))
    left, top = (SIZE - rw) // 2, (SIZE - rh) // 2
    frame = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
    frame[top:top+rh, left:left+rw] = cv2.resize(rgb, (rw, rh))[:, :, ::-1]
    _, faces = detector.detect(frame)
    if faces is None or len(faces) == 0:
        return 0, None
    if len(faces) != 1:
        return len(faces), None
    if faces.shape != (1, 15) or not np.isfinite(faces).all():
        return 1, None
    x, y, width, height = map(float, faces[0, :4])
    if width <= 0 or height <= 0 or float(faces[0, -1]) + 1e-6 < SCORE:
        return 1, None
    x, y = (x - left) * w / rw, (y - top) * h / rh
    width, height = width * w / rw, height * h / rh
    if min(x + width, w) - max(0, x) < 32 or min(y + height, h) - max(0, y) < 32:
        return 1, None
    pad = min(width, height) * MARGIN
    return 1, rgb[max(0, round(y-pad)):min(h, round(y+height+pad)),
                  max(0, round(x-pad)):min(w, round(x+width+pad))]


def load():
    import cv2
    verify(MODEL.read_bytes())
    detector = cv2.FaceDetectorYN.create(str(MODEL), "", (SIZE, SIZE), SCORE, NMS, TOP_K,
                                        cv2.dnn.DNN_BACKEND_OPENCV, cv2.dnn.DNN_TARGET_CPU)
    version = f"yunet:{SHA256}|cv={cv2.__version__}|cpu|pad={SIZE}|score={SCORE}|nms={NMS}|top={TOP_K}|margin={MARGIN}"
    return lambda rgb: crop(rgb, detector), version


def compare(detectors):
    import cv2
    from PIL import Image, ImageOps
    from .legacy_participant_pilot import audit_legacy
    entries, _ = audit_legacy(ROOT / "machine-learning/datasets/p001", single_session=True)
    stats = {}
    for i, entry in enumerate(entries):
        if entry.session not in ("latih2", "validasi"):
            raise ValueError("Sesi di luar izin.")
        data = entry.path.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry.sha256:
            raise ValueError("Koleksi berubah.")
        with Image.open(io.BytesIO(data)) as image:
            if image.format != "JPEG" or image.width * image.height > 32_000_000:
                raise ValueError("JPEG tidak sah.")
            rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
        for name, detect in list(detectors.items())[::1 if i % 2 else -1]:
            counts, times, sharpness = stats.setdefault(name + "_" + entry.session, (Counter(), [], []))
            start = perf_counter()
            count, face = detect(rgb)
            times.append((perf_counter() - start) * 1000)
            if count == 1 and face is not None and face.size:
                counts["tunggal"] += 1
                gray = cv2.cvtColor(cv2.resize(face, (224, 224)), cv2.COLOR_RGB2GRAY)
                sharpness.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
            else:
                counts["kosong" if not count else "ganda" if count > 1 else "crop_gagal"] += 1
    return {key: {**counts, "n": len(times), "median_ms": float(np.median(times)),
                  "p95_ms": float(np.percentile(times, 95)),
                  "median_laplacian_224": float(np.median(sharp)) if sharp else None}
            for key, (counts, times, sharp) in stats.items()}


def main():
    import cv2
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("download", "preflight", "compare"))
    args = parser.parse_args()
    try:
        if args.phase == "download":
            download()
        detect, version = load()
        blank = np.zeros((480, 640, 3), dtype=np.uint8)
        if detect(blank)[0] != 0:
            raise ValueError("Deteksi tak terduga pada gambar kosong.")
        print(version, "preflight CPU lulus")
        if args.phase == "compare":
            if input("Izin perbandingan lokal latih2 dan validasi lama saja? Ketik YA: ").strip() != "YA":
                raise SystemExit("Dibatalkan.")
            from .participant_pilot import load_local_detector
            haar, _ = load_local_detector()
            haar(blank)
            print(json.dumps(compare({"haar": haar, "yunet": detect}), indent=2, allow_nan=False))
    except FileNotFoundError:
        raise SystemExit("File model atau koleksi belum tersedia.") from None
    except (OSError, cv2.error):
        raise SystemExit("Unduhan, pembacaan atau inferensi OpenCV gagal.") from None
    except ValueError as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
