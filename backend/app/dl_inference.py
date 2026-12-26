"""Reproduksi lokal model DL R1 pada foto Faces, tanpa akses database."""
import argparse
import csv
import hashlib
import json
import os
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[2]
FINAL = ROOT / "machine-learning/DL/hasil_absensi/perbaikan_r1/batches/FINAL_20261225_124828"
TF_VERSION = "2.22.0"
KERAS_VERSION = "3.15.1"


# Sidik jari arsip asli dari paket FINAL lokal, sesuai urutan konfigurasi.
FINAL_SHA256 = {
    "IMP02_FT60.keras": "ad779f503def4d2a64efcded1469f738f4572be462816b1979f5d1d8b89897d0",
    "IMP02_FT60_S124.keras": "1e85b7f861bf174b59c358f27d27d6d2018cee43a6779c98619b38710782c380",
    "IMP02_FT60_S125.keras": "9468ddbe688e981fade18fca711c6e215e5c7c925c73faf551161bf18ede3375",
}


def verify_final_members(paths):
    if [path.name for path in paths] != list(FINAL_SHA256):
        raise ValueError("Anggota atau urutan model berbeda dari DL R1 FINAL.")
    for path in paths:
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != FINAL_SHA256[path.name]:
                raise ValueError("Isi arsip berbeda dari bobot asli DL R1 FINAL.")


def load_config(run):
    run = run.resolve()
    config = json.loads((run / "konfigurasi_terbaik.json").read_text(encoding="utf-8-sig"))
    if (
        config["best_experiment"]["id"] != "FINAL_ENS_SEED_TTA"
        or config["img_size"] != [224, 224]
        or config["resize"] != "bilinear"
        or config["input_preprocessing"] != "mobilenet_v2.preprocess_input"
        or config["face_crop"] is not False
        or config["tta"] != "flip"
    ):
        raise ValueError("Konfigurasi berbeda dari DL R1 FINAL.")
    labels = config["class_names"]
    if not labels or len(set(labels)) != len(labels):
        raise ValueError("Urutan label tidak sah.")
    paths = [(run / name).resolve() for name in config["ensemble_members"]]
    if len(set(paths)) != 3 or len(paths) != 3 or any(
        not p.is_relative_to(run) or p.suffix != ".keras" or not p.is_file()
        for p in paths
    ):
        raise ValueError("Tiga anggota ensemble Keras harus tersedia di direktori FINAL.")
    return labels, paths


def preprocess(image):
    rgb = ImageOps.exif_transpose(image).convert("RGB")
    resized = rgb.resize((224, 224), Image.Resampling.BILINEAR)
    return np.asarray(resized, dtype=np.float32) / 127.5 - 1.0


def check_archive(path, num_classes):
    """Periksa integritas ZIP dan kontrak bentuk, tanpa memuat bobot."""
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or not {
            "metadata.json", "config.json", "model.weights.h5"
        }.issubset(archive.namelist()):
            raise ValueError("Arsip Keras tidak lengkap atau rusak.")
        metadata = json.loads(archive.read("metadata.json"))
        layers = json.loads(archive.read("config.json"))["config"]["layers"]
        if (metadata["keras_version"] != KERAS_VERSION
            or layers[0]["class_name"] != "InputLayer"
            or layers[0]["config"]["batch_shape"] != [None, 224, 224, 3]
            or layers[-1]["class_name"] != "Dense"
            or layers[-1]["config"]["units"] != num_classes
            or layers[-1]["config"]["activation"] != "softmax"):
            raise ValueError("Metadata atau kontrak tensor Keras berbeda.")


def single_proba(model, batch, num_classes):
    if batch.ndim != 4 or batch.shape[1:] != (224, 224, 3):
        raise ValueError("Tensor NHWC tidak sesuai.")
    output = np.asarray(model(batch, training=False), dtype=np.float32)
    if (
        output.shape != (len(batch), num_classes)
        or not np.isfinite(output).all()
        or (output < 0).any()
        or not np.allclose(output.sum(axis=1), 1, atol=1e-5)
    ):
        raise ValueError("Keluaran probabilitas model tidak sah.")
    return output


def predict_proba(models, batch, num_classes):
    """Rata-rata probabilitas asli dan cermin per model, kemudian antar model."""
    if len(models) != 3 or batch.ndim != 4 or batch.shape[1:] != (224, 224, 3):
        raise ValueError("Ensemble atau tensor NHWC tidak sesuai.")
    views = np.concatenate((batch, batch[:, :, ::-1, :]), axis=0)
    predictions = []
    for model in models:
        output = single_proba(model, views, num_classes)
        predictions.append((output[:len(batch)] + output[len(batch):]) / 2)
    return np.mean(predictions, axis=0)


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def confusion(labels, actual, predicted):
    if len(actual) != len(predicted):
        raise ValueError("Jumlah label aktual dan prediksi berbeda.")
    index = {name: i for i, name in enumerate(labels)}
    matrix = np.zeros((len(labels), len(labels)), dtype=np.int64)
    for a, p in zip(actual, predicted):
        if a not in index or p not in index:
            raise ValueError("Label di luar konfigurasi model.")
        matrix[index[a], index[p]] += 1
    return matrix


def macro_f1(matrix):
    denominator = matrix.sum(axis=0) + matrix.sum(axis=1)
    scores = np.divide(2 * matrix.diagonal(), denominator,
                       out=np.zeros(len(matrix)), where=denominator != 0)
    return float(scores.mean())


def audit_reference(run, faces, labels, members):
    ev = run / "evaluasi"
    lock = json.loads((run.parent.parent / "test_sudah_dievaluasi.json").read_text(encoding="utf-8-sig"))
    if (lock["best_experiment"] != "FINAL_ENS_SEED_TTA"
        or [Path(name.replace("\\", "/")).name for name in lock["members"]]
        != [path.name for path in members]):
        raise ValueError("Anggota model berbeda dari konfigurasi uji terkunci.")
    faces = faces.resolve()
    manifest = read_rows(ev / "daftar_file_split.csv")
    groups, seen = {}, set()
    counts = Counter()
    for row in manifest:
        path = (faces / row["file"]).resolve()
        group, split = row["group"], row["split"]
        if (not path.is_relative_to(faces) or not path.is_file() or path in seen
            or row["kelas"] not in labels or not group
            or split not in {"train", "val", "cal", "test"}
            or groups.setdefault(group, split) != split):
            raise ValueError("Manifest tidak sah atau grup melintasi split.")
        seen.add(path)
        counts[split] += 1
    val = [row for row in manifest if row["split"] == "val"]
    test = [row for row in manifest if row["split"] == "test"]
    reference = read_rows(ev / "prediksi_test.csv")
    if not val or not test or [(row["file"], row["kelas"]) for row in test] != [
        (row["file"], row["aktual"]) for row in reference
    ]:
        raise ValueError("Manifest dan referensi uji tidak sesuai.")
    confidence = np.asarray([float(row["confidence"]) for row in reference])
    if not np.isfinite(confidence).all() or ((confidence < 0) | (confidence > 1)).any():
        raise ValueError("Confidence referensi tidak sah.")
    matrix = confusion(labels, [r["aktual"] for r in reference], [r["prediksi"] for r in reference])
    with (ev / "confusion_matrix.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream))
    if (rows[0][1:] != labels or [row[0] for row in rows[1:]] != labels
        or not np.array_equal(matrix, [[int(x) for x in row[1:]] for row in rows[1:]])):
        raise ValueError("Confusion matrix tidak cocok dengan referensi.")
    metrics = json.loads((run / "konfigurasi_terbaik.json").read_text(encoding="utf-8-sig"))["metrics_internal_test"]
    if (metrics["n_test"] != len(test)
        or not np.isclose(metrics["test_accuracy"], matrix.trace() / len(test), atol=1e-8, rtol=0)
        or not np.isclose(metrics["f1_macro"], macro_f1(matrix), atol=1e-8, rtol=0)):
        raise ValueError("Metrik agregat referensi tidak cocok.")
    return dict(counts), val, test, reference


def evaluate(models, labels, faces, rows, batch_size):
    faces = faces.resolve()
    predicted, confidence = [], []
    for start in range(0, len(rows), batch_size):
        images = []
        for row in rows[start:start + batch_size]:
            path = (faces / row["file"]).resolve()
            if not path.is_relative_to(faces):
                raise ValueError("Path gambar di luar folder Faces.")
            with Image.open(path) as image:
                images.append(preprocess(image))
        batch = np.stack(images)
        probabilities = (single_proba(models[0], batch, len(labels)) if len(models) == 1
                         else predict_proba(models, batch, len(labels)))
        predicted.extend(labels[i] for i in probabilities.argmax(axis=1))
        confidence.extend(probabilities.max(axis=1))
    return predicted, np.asarray(confidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=FINAL)
    parser.add_argument("--faces", type=Path, default=ROOT / "datasets/Faces")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--audit-only", action="store_true", help="Periksa artefak tanpa TensorFlow atau inferensi.")
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("Batch size minimal satu.")
    labels, paths = load_config(args.run)
    verify_final_members(paths)
    for path in paths:
        check_archive(path, len(labels))
    counts, val, test, reference = audit_reference(args.run, args.faces, labels, paths)
    print(f"Audit artefak: {len(paths)} arsip, {len(labels)} kelas, split {counts}.", flush=True)
    matrix = confusion(labels, [row["aktual"] for row in reference], [row["prediksi"] for row in reference])
    print(f"Referensi tersimpan: {matrix.trace()}/{len(test)} benar, macro F1 {macro_f1(matrix):.4f}.", flush=True)
    if args.audit_only:
        print("Audit struktural lulus. Belum menjalankan inferensi.")
        return 0
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    os.environ["KERAS_BACKEND"] = "tensorflow"
    try:
        import tensorflow as tf
        import keras
    except ImportError:
        parser.exit(1, "Runtime TensorFlow belum tersedia. Gunakan environment Keras terpisah.\n")

    if tf.__version__ != TF_VERSION or keras.__version__ != KERAS_VERSION or keras.backend.backend() != "tensorflow":
        parser.exit(1, "Versi runtime berbeda dari konfigurasi asli.\n")
    tf.config.set_visible_devices([], "GPU")
    experiments = {row["id"]: row for row in read_rows(args.run / "hasil_eksperimen.csv")}
    with tf.device("/CPU:0"):
        models = [tf.keras.models.load_model(path, compile=False, safe_mode=True) for path in paths]
        for experiment, selected in [(p.stem, [m]) for p, m in zip(paths, models)] + [("FINAL_ENS_SEED_TTA", models)]:
            predicted, _ = evaluate(selected, labels, args.faces, val, args.batch_size)
            validated = confusion(labels, [row["kelas"] for row in val], predicted)
            accuracy, f1 = validated.trace() / len(val), macro_f1(validated)
            print(f"Validasi {experiment}: accuracy {accuracy:.4f}, macro F1 {f1:.4f}")
            expected = experiments[experiment]
            if not (np.isclose(accuracy, float(expected["val_acc"]), atol=1e-5, rtol=0)
                    and np.isclose(f1, float(expected["val_macro_f1"]), atol=1e-5, rtol=0)):
                parser.exit(1, "Validasi berbeda dari referensi. Uji terkunci tidak dijalankan.\n")
        predicted, confidence = evaluate(models, labels, args.faces, test, args.batch_size)
    actual = [row["kelas"] for row in test]
    observed = confusion(labels, actual, predicted)
    print(f"Uji terkunci: {observed.trace()}/{len(test)} benar, macro F1 {macro_f1(observed):.4f}.")
    agreement = sum(p == row["prediksi"] for p, row in zip(predicted, reference))
    delta = np.max(np.abs(confidence - [float(row["confidence"]) for row in reference]))
    print(f"TensorFlow {tf.__version__}; kecocokan dengan referensi: {agreement}/{len(reference)}")
    print(f"Selisih confidence maksimum: {delta:.8f}")
    print("Mode evaluasi Kaggle. Tidak melakukan absensi.")
    return 0 if agreement == len(reference) and delta <= 1e-4 and np.array_equal(matrix, observed) else 1


if __name__ == "__main__":
    raise SystemExit(main())
