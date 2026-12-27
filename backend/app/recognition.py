"""Inferensi pengenalan wajah live dengan 3 bobot asli MobileNetV2 DL R1 FINAL."""
from dataclasses import dataclass
from io import BytesIO
import logging
import math
import os
from pathlib import Path
from threading import Lock, Thread

from fastapi import HTTPException
import numpy as np
from PIL import Image, ImageOps

from .dl_features import extract_features, load_feature_models
from .dl_inference import FINAL, KERAS_VERSION, TF_VERSION, preprocess
from .participant_validation import PROTOCOL, SHAPE, TIE_MARGIN, normalize, similarities

MAX_BYTES = 2 * 1024 * 1024
VECTOR_BYTES = 3 * 2 * 512 * 4


class EngineUnavailableError(RuntimeError):
    """Dipicu ketika model atau detektor belum siap pada perangkat ini."""


def enabled() -> bool:
    return os.getenv("ACCOUNTS_ENABLED") == "1" and os.getenv("RECOGNITION_ENABLED") == "1"


def _parse_float(name: str, default: float, low: float, high: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{name} harus berupa angka.") from None
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} di luar rentang yang diizinkan.")
    return value


def _parse_int(name: str, default: int, low: int, high: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} harus berupa bilangan bulat.") from None
    if not low <= value <= high:
        raise ValueError(f"{name} di luar rentang yang diizinkan.")
    return value


@dataclass(frozen=True)
class RecognitionConfig:
    model_dir: Path = FINAL
    detector: str = "haar"
    threshold: float = 0.80
    stable_frames: int = 3
    enroll_target: int = 12
    yunet_path: Path | None = None
    preload: bool = False

    @classmethod
    def from_env(cls) -> "RecognitionConfig":
        model_raw = os.getenv("RECOGNITION_MODEL_DIR", "").strip()
        model_dir = Path(model_raw) if model_raw else FINAL
        detector = os.getenv("RECOGNITION_DETECTOR", "haar").strip().lower() or "haar"
        if detector not in ("haar", "yunet"):
            raise ValueError("RECOGNITION_DETECTOR harus haar atau yunet.")
        yunet_raw = os.getenv("RECOGNITION_YUNET_PATH", "").strip()
        yunet_path = Path(yunet_raw) if yunet_raw else None
        return cls(
            model_dir=model_dir,
            detector=detector,
            threshold=_parse_float("RECOGNITION_THRESHOLD", 0.80, -1.0, 1.0),
            stable_frames=_parse_int("RECOGNITION_STABLE_FRAMES", 3, 2, 10),
            enroll_target=_parse_int("RECOGNITION_ENROLL_TARGET", 12, 4, 20),
            yunet_path=yunet_path,
            preload=os.getenv("RECOGNITION_PRELOAD", "0") == "1",
        )

    @property
    def pipeline_version(self) -> str:
        return f"{PROTOCOL}|det={self.detector}|tf={TF_VERSION}|keras={KERAS_VERSION}"


def decode_image(data: bytes, content_type: str) -> np.ndarray:
    """Validasi dan decode satu frame JPEG/PNG di memori tanpa menyimpan file."""
    expected = {"image/jpeg": "JPEG", "image/png": "PNG"}.get(content_type)
    if expected is None:
        raise HTTPException(415, "Gunakan gambar JPEG atau PNG.")
    if not data:
        raise HTTPException(422, "Gambar kosong.")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Ukuran gambar melebihi 2 MiB.")
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format != expected:
                raise HTTPException(415, "Format isi gambar berbeda dari Content-Type.")
            if not (1 <= image.width <= 2048 and 1 <= image.height <= 2048
                    and image.width * image.height <= 2_000_000):
                raise HTTPException(422, "Dimensi gambar tidak didukung.")
            if getattr(image, "n_frames", 1) != 1:
                raise HTTPException(422, "Hanya satu gambar yang diterima.")
            image.verify()
        with Image.open(BytesIO(data)) as image:
            return np.asarray(ImageOps.exif_transpose(image).convert("RGB"), dtype=np.uint8)
    except HTTPException:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "Gambar rusak atau tidak dapat dibaca.") from None


def crop_haar(rgb: np.ndarray, cascade) -> tuple[int, np.ndarray | None]:
    """Deteksi satu wajah Haar dengan margin 15%, mandiri untuk Docker/lokal."""
    import cv2
    height, width = rgb.shape[:2]
    ratio = min(1.0, 800 / max(height, width))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if ratio < 1:
        gray = cv2.resize(gray, None, fx=ratio, fy=ratio, interpolation=cv2.INTER_AREA)
    boxes = cascade.detectMultiScale(gray, 1.1, 5, minSize=(32, 32))
    if len(boxes) != 1:
        return len(boxes), None
    x, y, w, h = (round(value / ratio) for value in boxes[0])
    pad = round(min(w, h) * 0.15)
    face = rgb[max(0, y - pad):min(height, y + h + pad), max(0, x - pad):min(width, x + w + pad)]
    if not face.size:
        return 1, None
    return 1, face


def load_detector(kind: str, model_dir: Path, yunet_path: Path | None = None):
    import cv2
    if kind == "haar":
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if cascade.empty():
            raise EngineUnavailableError("Detektor Haar OpenCV tidak tersedia.")
        return lambda rgb: crop_haar(rgb, cascade)
    if kind == "yunet":
        from .yunet import MODEL as DEFAULT_YUNET, NMS, SCORE, SIZE, TOP_K, crop as crop_yunet, verify
        candidate = yunet_path or (model_dir / DEFAULT_YUNET.name)
        if not candidate.is_file():
            candidate = DEFAULT_YUNET
        verify(candidate.read_bytes())
        detector = cv2.FaceDetectorYN.create(
            str(candidate), "", (SIZE, SIZE), SCORE, NMS, TOP_K,
            cv2.dnn.DNN_BACKEND_OPENCV, cv2.dnn.DNN_TARGET_CPU,
        )
        return lambda rgb: crop_yunet(rgb, detector)
    raise EngineUnavailableError("Detektor wajah tidak didukung.")


def pack_reference(reference: np.ndarray) -> bytes:
    """Serialisasi referensi (3, 2, 512) ternormalisasi ke float32 little-endian."""
    normed = normalize(reference)
    if normed.shape != SHAPE:
        raise ValueError("Bentuk referensi tidak sesuai.")
    blob = np.asarray(normed, dtype="<f4").tobytes()
    if len(blob) != VECTOR_BYTES:
        raise ValueError("Ukuran vektor referensi tidak sesuai.")
    return blob


def unpack_reference(blob: bytes | memoryview) -> np.ndarray:
    raw = bytes(blob)
    if len(raw) != VECTOR_BYTES:
        raise ValueError("Ukuran vektor referensi di database tidak valid.")
    arr = np.frombuffer(raw, dtype="<f4").reshape(SHAPE)
    return normalize(arr)


def build_reference(samples: list[np.ndarray]) -> np.ndarray:
    """Gabungkan sampel fitur ternormalisasi menjadi satu centroid per seed/view."""
    if not samples:
        raise ValueError("Daftar sampel fitur kosong.")
    stacked = np.stack(samples)
    if stacked.ndim != 4 or stacked.shape[1:] != SHAPE:
        raise ValueError("Bentuk kumpulan sampel tidak sah.")
    return normalize(normalize(stacked).mean(axis=0))


def match_profile(
    feature: np.ndarray,
    profiles: list[tuple[int, str, str, np.ndarray]],
    threshold: float,
) -> tuple[tuple[int, str, str] | None, float | None]:
    """Cocokkan 1:N terhadap profil aktif dengan penolakan ambang dan skor seri."""
    if not profiles:
        return None, None
    refs = np.stack([item[3] for item in profiles])
    scores = similarities(refs, feature)
    best_index = int(np.argmax(scores))
    best_score = float(scores[best_index])
    if len(profiles) > 1:
        ordered = np.sort(scores)
        if ordered[-1] - ordered[-2] <= TIE_MARGIN:
            return None, best_score
    if best_score < threshold:
        return None, best_score
    student_id, name, nim, _ = profiles[best_index]
    return (student_id, name, nim), best_score


def _default_loader(config: RecognitionConfig):
    detector = load_detector(config.detector, config.model_dir, config.yunet_path)
    models = load_feature_models(config.model_dir)
    # Pemanasan 1 kali agar inferensi pertama tidak terlalu lambat.
    blank = np.zeros((1, 224, 224, 3), dtype=np.float32)
    extract_features(models, blank)
    return detector, lambda batch: extract_features(models, batch)


class RecognitionEngine:
    """Memuat 3 model MobileNetV2 FINAL sekali dan menjalankan 1 inferensi pada satu waktu."""

    def __init__(self, config: RecognitionConfig | None = None, loader=None):
        self.config = config or RecognitionConfig.from_env()
        self._loader = loader or _default_loader
        self._load_lock = Lock()
        self._infer_lock = Lock()
        self._detector = None
        self._extractor = None
        self._ready = False
        self._failed = False

    @property
    def is_ready(self) -> bool:
        return self._ready

    def start_preload(self) -> None:
        if not self.config.preload or self._ready:
            return
        Thread(target=self._try_preload, daemon=True, name="recognition-preload").start()

    def _try_preload(self) -> None:
        try:
            self._ensure_loaded()
        except EngineUnavailableError:
            pass

    def _ensure_loaded(self):
        if self._ready:
            return self._detector, self._extractor
        with self._load_lock:
            if self._ready:
                return self._detector, self._extractor
            try:
                detector, extractor = self._loader(self.config)
            except Exception:
                self._failed = True
                logging.getLogger(__name__).exception("Gagal memuat model pengenalan wajah.")
                raise EngineUnavailableError("Model pengenalan belum siap.") from None
            self._detector = detector
            self._extractor = extractor
            self._ready = True
            self._failed = False
            return detector, extractor

    def extract(self, rgb: np.ndarray) -> tuple[str, np.ndarray | None]:
        """Ekstrak fitur satu wajah (3, 2, 512) ternormalisasi dari frame RGB."""
        detector, extractor = self._ensure_loaded()
        with self._infer_lock:
            try:
                count, face = detector(rgb)
                if count == 0:
                    return "tanpa_wajah", None
                if count > 1:
                    return "banyak_wajah", None
                if face is None or not getattr(face, "size", 0):
                    return "tanpa_wajah", None
                batch = preprocess(Image.fromarray(face))[None, ...]
                features = extractor(batch)
                feature = normalize(features[0])
                return "ok", feature
            except EngineUnavailableError:
                raise
            except Exception:
                raise EngineUnavailableError("Proses pengenalan gagal.") from None
