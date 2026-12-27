"""Calon ekstraksi fitur DL R1 untuk validasi tim ML, bukan endpoint absensi."""
import argparse
import os
from time import perf_counter

from PIL import Image

import numpy as np

from .dl_inference import FINAL, TF_VERSION, KERAS_VERSION, load_config, verify_final_members, preprocess


def load_feature_models(run=FINAL):
    """Muat tiga bobot asli dan keluaran Dense 512 sebelum dropout/classifier."""
    labels, paths = load_config(run)
    verify_final_members(paths)
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    os.environ["KERAS_BACKEND"] = "tensorflow"
    import tensorflow as tf
    import keras

    if tf.__version__ != TF_VERSION or keras.__version__ != KERAS_VERSION or keras.backend.backend() != "tensorflow":
        raise ValueError("Runtime berbeda dari DL R1 FINAL.")
    tf.config.set_visible_devices([], "GPU")
    models = []
    with tf.device("/CPU:0"):
        for path in paths:
            model = keras.models.load_model(path, compile=False, safe_mode=True)
            layer = model.layers[-3]
            if (len(model.inputs) != 1 or model.output_shape[-1] != len(labels) or not isinstance(layer, keras.layers.Dense)
                    or layer.units != 512 or layer.activation.__name__ != "relu"):
                raise ValueError("Kontrak layer fitur DL R1 berbeda.")
            models.append(keras.Model(inputs=model.inputs[0], outputs=layer.output))
    return models


def extract_features(models, batch):
    """Keluaran N x 3 x 2 x 512: anggota FINAL dan view asli/cermin terpisah.

    Input crop wajah yang diproses dengan dl_inference.preprocess. Agregasi,
    normalisasi referensi dan ambang belum ditetapkan; jangan untuk absensi.
    """
    if (len(models) != 3 or batch.ndim != 4 or not len(batch)
            or batch.shape[1:] != (224, 224, 3) or batch.dtype != np.float32
            or not np.isfinite(batch).all() or (batch < -1).any() or (batch > 1).any()):
        raise ValueError("Tensor input DL R1 tidak sesuai.")
    views = np.concatenate((batch, batch[:, :, ::-1, :]), axis=0)
    features = []
    for model in models:
        output = np.asarray(model(views, training=False), dtype=np.float32)
        if output.shape != (2 * len(batch), 512) or not np.isfinite(output).all():
            raise ValueError("Keluaran fitur DL R1 tidak sah.")
        features.append(np.stack((output[:len(batch)], output[len(batch):]), axis=1))
    return np.stack(features, axis=1)


def synthetic_batch():
    """Pola RGB asimetris tanpa wajah, melalui preprocessing asli."""
    horizontal = np.broadcast_to(np.arange(224, dtype=np.uint8), (224, 224))
    vertical = horizontal.T
    rgb = np.stack((horizontal, vertical, horizontal ^ vertical), axis=-1)
    return preprocess(Image.fromarray(rgb))[None, ...]


def benchmark_features(models, iterations=10, warmup=2):
    if not 2 <= iterations <= 100 or not 1 <= warmup <= 10:
        raise ValueError("Gunakan 2-100 iterasi dan 1-10 warmup.")
    batch = synthetic_batch()
    for _ in range(warmup):
        reference = extract_features(models, batch)
    durations = []
    for _ in range(iterations):
        start = perf_counter()
        output = extract_features(models, batch)
        durations.append((perf_counter() - start) * 1000)
        if not np.allclose(output, reference, rtol=1e-5, atol=1e-5):
            raise ValueError("Keluaran input sintetis berulang tidak konsisten.")
    return {"shape": output.shape, "iterations": iterations, "warmup": warmup,
            "median_ms": float(np.median(durations)), "p95_ms": float(np.percentile(durations, 95))}


def main():
    parser = argparse.ArgumentParser(description="Preflight CPU ekstraktor DL R1 FINAL, tanpa foto, dataset atau database.")
    parser.add_argument("--iterations", type=int, default=10, choices=range(2, 101), metavar="2-100")
    parser.add_argument("--warmup", type=int, default=2, choices=range(1, 11), metavar="1-10")
    args = parser.parse_args()
    print("Memverifikasi tiga arsip asli dan memuat ekstraktor CPU...", flush=True)
    start = perf_counter()
    models = load_feature_models()
    load_seconds = perf_counter() - start
    result = benchmark_features(models, args.iterations, args.warmup)
    print(f"Runtime: TensorFlow {TF_VERSION}, Keras {KERAS_VERSION}, CPU.")
    print(f"Verifikasi dan muat tiga anggota: {load_seconds:.2f} detik.")
    print(f"Bentuk tensor: {result['shape']}; keluaran finite dan konsisten.")
    print(f"{result['iterations']} iterasi setelah {result['warmup']} warmup: median {result['median_ms']:.2f} ms, p95 {result['p95_ms']:.2f} ms.")
    print("Preflight teknis lulus; bukan evaluasi akurasi, penolakan wajah asing, atau latensi absensi lengkap.")


if __name__ == "__main__":
    main()
