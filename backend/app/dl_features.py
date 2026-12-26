"""Calon ekstraksi fitur DL R1 untuk validasi tim ML, bukan endpoint absensi."""
import os

import numpy as np

from backend.app.dl_inference import FINAL, TF_VERSION, KERAS_VERSION, load_config, verify_final_members


def load_feature_models():
    """Muat tiga bobot asli dan keluaran Dense 512 sebelum dropout/classifier."""
    labels, paths = load_config(FINAL)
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
