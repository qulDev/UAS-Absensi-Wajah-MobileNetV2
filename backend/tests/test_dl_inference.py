import json
import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path

HAS_IMAGE_DEPS = all(importlib.util.find_spec(name) is not None for name in ("numpy", "PIL"))
if HAS_IMAGE_DEPS:
    import numpy as np
    from PIL import Image
    from backend.app.dl_inference import (
        audit_reference, check_archive, confusion, load_config, macro_f1,
        predict_proba, preprocess, single_proba, verify_final_members, FINAL_SHA256,
    )


@unittest.skipUnless(HAS_IMAGE_DEPS, "Dependensi inferensi opsional belum terpasang.")
class DLInferenceTests(unittest.TestCase):
    def test_preprocessing_rgb_nhwc(self):
        result = preprocess(Image.new("RGB", (45, 30), (255, 0, 128)))
        self.assertEqual(result.shape, (224, 224, 3))
        self.assertEqual(result.dtype, np.float32)
        np.testing.assert_allclose(result[0, 0], [1, -1, 128 / 127.5 - 1], atol=1e-7)

    def test_ensemble_and_flip(self):
        batch = np.zeros((2, 224, 224, 3), dtype=np.float32)
        batch[:, :, 0, 0] = 1

        def model_factory(score):
            def model(views, training):
                self.assertFalse(training)
                np.testing.assert_array_equal(views[:2], batch)
                np.testing.assert_array_equal(views[2:], batch[:, :, ::-1, :])
                return np.array([[score, 1 - score]] * 2 + [[0.2, 0.8]] * 2)
            return model

        result = predict_proba([model_factory(s) for s in (0.9, 0.7, 0.5)], batch, 2)
        np.testing.assert_allclose(result, [[0.45, 0.55]] * 2, atol=1e-7)

    def test_invalid_output_rejected(self):
        batch = np.zeros((1, 224, 224, 3), dtype=np.float32)
        model = lambda views, training: np.full((2, 2), np.nan)
        with self.assertRaises(ValueError):
            predict_proba([model] * 3, batch, 2)

    def test_single_model_uses_no_flip(self):
        batch = np.zeros((2, 224, 224, 3), dtype=np.float32)
        def model(views, training):
            self.assertIs(views, batch)
            self.assertFalse(training)
            return np.array([[0.8, 0.2], [0.3, 0.7]])
        np.testing.assert_allclose(single_proba(model, batch, 2), [[0.8, 0.2], [0.3, 0.7]])

    def test_confusion_matrix_preserves_order(self):
        matrix = confusion(["a", "b"], ["a", "b", "b"], ["a", "a", "b"])
        np.testing.assert_array_equal(matrix, [[1, 0], [1, 1]])
        self.assertAlmostEqual(macro_f1(matrix), 2/3)
        with self.assertRaises(ValueError):
            confusion(["a", "b"], ["a"], ["other"])

    def test_archive_preflight_checks_metadata_and_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.keras"
            config = {"class_name": "Functional", "config": {"layers": [
                {"class_name": "InputLayer", "config": {"batch_shape": [None, 224, 224, 3]}},
                {"class_name": "Dense", "config": {"units": 2, "activation": "softmax"}},
            ]}}
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("metadata.json", json.dumps({"keras_version": "3.15.1"}))
                archive.writestr("config.json", json.dumps(config))
                archive.writestr("model.weights.h5", b"placeholder, structural test only")
            check_archive(path, 2)
            with self.assertRaises(ValueError):
                check_archive(path, 3)

    def test_preflight_checks_manifest_reference_and_matrix(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = root / "batches" / "FINAL_sample"
            ev = run / "evaluasi"
            ev.mkdir(parents=True)
            faces = root / "faces"
            faces.mkdir()
            for name in ("a.png", "b.png", "c.png"):
                (faces / name).touch()
            members = [run / f"model{i}.keras" for i in range(3)]
            (root / "test_sudah_dievaluasi.json").write_text(json.dumps({
                "best_experiment": "FINAL_ENS_SEED_TTA",
                "members": [p.name for p in members],
            }), encoding="utf-8")
            (run / "konfigurasi_terbaik.json").write_text(json.dumps({
                "metrics_internal_test": {"n_test": 2, "test_accuracy": 1.0, "f1_macro": 1.0}
            }), encoding="utf-8")
            manifest = ev / "daftar_file_split.csv"
            manifest.write_text("file,kelas,group,split\na.png,a,g1,val\nb.png,a,g2,test\nc.png,b,g3,test\n", encoding="utf-8")
            reference = ev / "prediksi_test.csv"
            reference.write_text("file,aktual,prediksi,confidence\nb.png,a,a,0.9\nc.png,b,b,0.8\n", encoding="utf-8")
            matrix = ev / "confusion_matrix.csv"
            matrix.write_text(",a,b\na,1,0\nb,0,1\n", encoding="utf-8")
            counts, val, test, rows = audit_reference(run, faces, ["a", "b"], members)
            self.assertEqual(counts, {"val": 1, "test": 2})
            self.assertEqual(len(val) + len(test), 3)
            self.assertEqual(len(rows), 2)
            matrix.write_text(",a,b\na,0,1\nb,0,1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_reference(run, faces, ["a", "b"], members)
            matrix.write_text(",a,b\na,1,0\nb,0,1\n", encoding="utf-8")
            manifest.write_text("file,kelas,group,split\na.png,a,g2,val\nb.png,a,g2,test\nc.png,b,g3,test\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_reference(run, faces, ["a", "b"], members)

    def test_reject_other_model_and_replaced_weights(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / name for name in FINAL_SHA256]
            with self.assertRaisesRegex(ValueError, "Anggota"):
                verify_final_members([Path(directory) / "other.keras", *paths[1:]])
            paths[0].write_bytes(b"synthetic")
            with self.assertRaisesRegex(ValueError, "Isi arsip"):
                verify_final_members(paths)

    def test_config_uses_three_local_members(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            members = [f"model{i}.keras" for i in range(3)]
            for filename in members:
                (run / filename).touch()
            path = run / "konfigurasi_terbaik.json"
            config = {
                "best_experiment": {"id": "FINAL_ENS_SEED_TTA"},
                "img_size": [224, 224], "resize": "bilinear",
                "input_preprocessing": "mobilenet_v2.preprocess_input",
                "face_crop": False, "tta": "flip",
                "class_names": ["class_a", "class_b"],
                "ensemble_members": members,
            }
            path.write_text(json.dumps(config), encoding="utf-8")
            labels, paths = load_config(run)
            self.assertEqual(labels, config["class_names"])
            self.assertEqual([p.name for p in paths], members)
            config["ensemble_members"] = [members[0]] * 3
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config(run)
