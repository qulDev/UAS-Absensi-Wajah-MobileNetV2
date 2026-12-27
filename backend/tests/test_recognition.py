from io import BytesIO
import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
import numpy as np
from PIL import Image

from backend.app.participant_validation import SHAPE
from backend.app.recognition import (
    EngineUnavailableError,
    RecognitionConfig,
    RecognitionEngine,
    VECTOR_BYTES,
    build_reference,
    decode_image,
    enabled,
    match_profile,
    pack_reference,
    unpack_reference,
)


def make_image_bytes(size=(64, 64), fmt="JPEG", color=(120, 140, 160)) -> bytes:
    out = BytesIO()
    Image.new("RGB", size, color).save(out, format=fmt)
    return out.getvalue()


def unit_feature(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.standard_normal(SHAPE).astype(np.float32)


class RecognitionUnitTests(unittest.TestCase):
    def test_feature_flag_and_config_env(self):
        with patch.dict(os.environ, ACCOUNTS_ENABLED="1", RECOGNITION_ENABLED="1"):
            self.assertTrue(enabled())
        with patch.dict(os.environ, ACCOUNTS_ENABLED="0", RECOGNITION_ENABLED="1"):
            self.assertFalse(enabled())
        with patch.dict(os.environ, ACCOUNTS_ENABLED="1", RECOGNITION_ENABLED="0"):
            self.assertFalse(enabled())
        with patch.dict(
            os.environ,
            RECOGNITION_DETECTOR="yunet",
            RECOGNITION_THRESHOLD="0.85",
            RECOGNITION_STABLE_FRAMES="4",
            RECOGNITION_ENROLL_TARGET="10",
        ):
            cfg = RecognitionConfig.from_env()
            self.assertEqual(cfg.detector, "yunet")
            self.assertAlmostEqual(cfg.threshold, 0.85)
            self.assertEqual(cfg.stable_frames, 4)
            self.assertEqual(cfg.enroll_target, 10)
            self.assertIn("det=yunet", cfg.pipeline_version)
        with patch.dict(os.environ, RECOGNITION_DETECTOR="sface"):
            with self.assertRaises(ValueError):
                RecognitionConfig.from_env()
        with patch.dict(os.environ, RECOGNITION_THRESHOLD="1.5"):
            with self.assertRaises(ValueError):
                RecognitionConfig.from_env()

    def test_decode_image_validation(self):
        jpg = make_image_bytes((80, 60), "JPEG")
        rgb = decode_image(jpg, "image/jpeg")
        self.assertEqual(rgb.shape, (60, 80, 3))
        self.assertEqual(rgb.dtype, np.uint8)

        png = make_image_bytes((40, 40), "PNG")
        self.assertEqual(decode_image(png, "image/png").shape, (40, 40, 3))

        with self.assertRaises(HTTPException) as err:
            decode_image(png, "image/jpeg")
        self.assertEqual(err.exception.status_code, 415)

        with self.assertRaises(HTTPException) as err:
            decode_image(jpg, "image/gif")
        self.assertEqual(err.exception.status_code, 415)

        with self.assertRaises(HTTPException) as err:
            decode_image(b"x" * (2 * 1024 * 1024 + 1), "image/jpeg")
        self.assertEqual(err.exception.status_code, 413)

        with self.assertRaises(HTTPException) as err:
            decode_image(b"not-an-image", "image/jpeg")
        self.assertEqual(err.exception.status_code, 422)

    def test_pack_unpack_and_build_reference(self):
        samples = [unit_feature(1), unit_feature(1) + 0.05 * unit_feature(2)]
        ref = build_reference(samples)
        blob = pack_reference(ref)
        self.assertEqual(len(blob), VECTOR_BYTES)
        restored = unpack_reference(blob)
        self.assertTrue(np.allclose(ref, restored, atol=1e-5))
        with self.assertRaises(ValueError):
            unpack_reference(b"short")
        with self.assertRaises(ValueError):
            build_reference([])

    def test_match_profile_accept_reject_and_tie(self):
        ref_a = build_reference([unit_feature(10)])
        ref_b = build_reference([unit_feature(20)])
        profiles = [
            (1, "Andrian", "220101", ref_a),
            (2, "Rizqullah", "220102", ref_b),
        ]
        matched, score = match_profile(ref_a, profiles, threshold=0.80)
        self.assertEqual(matched, (1, "Andrian", "220101"))
        self.assertGreater(score, 0.99)

        foreign = build_reference([unit_feature(99)])
        matched_f, score_f = match_profile(foreign, profiles, threshold=0.80)
        self.assertIsNone(matched_f)
        self.assertIsNotNone(score_f)

        # Skor seri antara dua profil harus ditolak.
        tied_profiles = [
            (1, "Satu", "1", ref_a),
            (2, "Dua", "2", ref_a.copy()),
        ]
        matched_tie, _ = match_profile(ref_a, tied_profiles, threshold=0.50)
        self.assertIsNone(matched_tie)

        self.assertEqual(match_profile(ref_a, [], threshold=0.50), (None, None))

    def test_engine_extract_once_and_face_counts(self):
        loads = []
        feat = unit_feature(7)
        face_count = {"n": 1}

        def fake_loader(cfg):
            loads.append(cfg)
            def detect(rgb):
                if face_count["n"] == 1:
                    return 1, rgb[:32, :32]
                return face_count["n"], None
            def extract(batch):
                self.assertEqual(batch.shape, (1, 224, 224, 3))
                return feat[None, ...]
            return detect, extract

        engine = RecognitionEngine(RecognitionConfig(), loader=fake_loader)
        self.assertFalse(engine.is_ready)
        frame = np.full((64, 64, 3), 128, dtype=np.uint8)

        status, out = engine.extract(frame)
        self.assertEqual(status, "ok")
        self.assertEqual(out.shape, SHAPE)
        self.assertTrue(engine.is_ready)
        self.assertEqual(len(loads), 1)

        # Pemanggilan kedua tidak memuat ulang model.
        face_count["n"] = 0
        self.assertEqual(engine.extract(frame), ("tanpa_wajah", None))
        face_count["n"] = 2
        self.assertEqual(engine.extract(frame), ("banyak_wajah", None))
        self.assertEqual(len(loads), 1)

    def test_engine_unavailable_hides_internal_error(self):
        def broken_loader(_):
            raise RuntimeError("secret-internal-path")

        engine = RecognitionEngine(RecognitionConfig(), loader=broken_loader)
        with self.assertRaises(EngineUnavailableError) as err:
            engine.extract(np.zeros((64, 64, 3), dtype=np.uint8))
        self.assertNotIn("secret-internal-path", str(err.exception))
