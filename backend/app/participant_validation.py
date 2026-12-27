"""Metode kandidat UAS-13B, hanya untuk eksperimen offline. Tidak mencatat absensi."""
from dataclasses import dataclass
import math

import numpy as np

from .dl_inference import confusion, macro_f1

PROTOCOL = "r1-dense512-session-centroid-cosine-v1"
SHAPE = (3, 2, 512)
UNKNOWN = "-"
TIE_MARGIN = 1e-6


def normalize(features):
    """Normalisasi L2 tiap seed dan view; ruang fitur antar-seed tidak dicampur."""
    v = np.asarray(features, dtype=np.float64)
    if v.shape[-3:] != SHAPE or not np.isfinite(v).all():
        raise ValueError("Bentuk atau nilai fitur tidak sah.")
    norms = np.linalg.norm(v, axis=-1, keepdims=True)
    if (norms <= 1e-12).any() or not np.isfinite(norms).all():
        raise ValueError("Fitur kosong atau tidak sah.")
    return v / norms


def make_reference(first, second):
    """Dua sesi referensi terpisah dan berbobot sama, tanpa training bobot."""
    centroids = []
    for session in (first, second):
        values = np.asarray(session)
        if values.ndim != 4 or not len(values):
            raise ValueError("Kedua sesi referensi harus berisi sampel sah.")
        centroids.append(normalize(normalize(values).mean(axis=0)))
    return normalize(np.mean(centroids, axis=0))


def similarities(reference, feature):
    """Skor kosinus per anggota/view, kemudian rata-rata enam skor."""
    refs = np.asarray(reference)
    if refs.ndim != 4 or not len(refs):
        raise ValueError("Referensi kosong.")
    query = np.asarray(feature)
    if query.shape != SHAPE:
        raise ValueError("Bentuk fitur query tidak sah.")
    return np.clip(np.sum(normalize(refs) * normalize(query)[None, ...], axis=-1).mean(axis=(1, 2)), -1, 1)


@dataclass(frozen=True)
class Probe:
    identity: str
    feature: np.ndarray | None
    failure: str | None = None
    latency_ms: float = 0.0


def score_probes(references, probes):
    """Kolom hanya berisi peserta referensi; kegagalan deteksi diberi NaN."""
    labels = tuple(sorted(references))
    if not labels or UNKNOWN in labels or not probes:
        raise ValueError("Referensi dan probe diperlukan.")
    stack = np.stack([references[key] for key in labels])
    normalize(stack)
    scores = np.full((len(probes), len(labels)), np.nan)
    actual = []
    for i, probe in enumerate(probes):
        if (probe.feature is None) != (probe.failure is not None):
            raise ValueError("Status fitur probe tidak konsisten.")
        actual.append(probe.identity if probe.identity in references else UNKNOWN)
        if probe.feature is not None:
            scores[i] = similarities(stack, probe.feature)
    return labels, tuple(actual), scores


def validate_scores(labels, actual, scores):
    scores = np.asarray(scores, dtype=np.float64)
    if (not labels or UNKNOWN in labels or len(set(labels)) != len(labels)
            or scores.shape != (len(actual), len(labels)) or not len(actual)
            or not set(actual).issubset(set(labels) | {UNKNOWN})
            or np.isinf(scores).any()
            or ((~np.isnan(scores)).any(axis=1) != (~np.isnan(scores)).all(axis=1)).any()
            or ((scores[np.isfinite(scores)] < -1) | (scores[np.isfinite(scores)] > 1)).any()):
        raise ValueError("Tabel skor tidak sah.")
    return scores


def best_matches(labels, scores):
    """Satu baris kosong atau skor seri tidak boleh memutuskan identitas."""
    valid = np.isfinite(scores).all(axis=1)
    safe = np.where(np.isfinite(scores), scores, -np.inf)
    best = safe.argmax(axis=1)
    strength = safe[np.arange(len(scores)), best]
    if len(labels) > 1:
        ordered = np.sort(safe, axis=1)
        gap = np.zeros(len(scores))
        gap[valid] = ordered[valid, -1] - ordered[valid, -2]
        valid &= gap > TIE_MARGIN
    return tuple(labels[i] if ok else UNKNOWN for i, ok in zip(best, valid)), np.where(valid, strength, -np.inf)


def ratio(count, total):
    return count / total if total else None


def identification(labels, actual, scores, threshold):
    scores = validate_scores(labels, actual, scores)
    validate_threshold(threshold)
    best, strength = best_matches(labels, scores)
    predicted = tuple(p if s >= threshold else UNKNOWN for p, s in zip(best, strength))
    known = sum(a != UNKNOWN for a in actual)
    foreign = len(actual) - known
    rejected = sum(a != UNKNOWN and p == UNKNOWN for a, p in zip(actual, predicted))
    wrong = sum(a != UNKNOWN and p not in (a, UNKNOWN) for a, p in zip(actual, predicted))
    accepted_foreign = sum(a == UNKNOWN and p != UNKNOWN for a, p in zip(actual, predicted))
    matrix = confusion((*labels, UNKNOWN), actual, predicted)
    return {
        "known": known, "foreign": foreign, "false_accept": accepted_foreign,
        "false_reject": rejected, "wrong_identity": wrong,
        "far": ratio(accepted_foreign, foreign), "frr": ratio(rejected, known),
        "misidentification": ratio(wrong, known), "false_nonmatch": ratio(rejected + wrong, known),
        "accuracy": float(matrix.trace() / len(actual)), "macro_f1": macro_f1(matrix),
        "coverage": ratio(sum(p != UNKNOWN for p in predicted), len(actual)),
        "matrix": matrix.tolist(), "matrix_labels": [f"P{i+1:02}" for i in range(len(labels))] + ["Asing"],
    }


def verification(labels, actual, scores, threshold):
    """Open set 1:1: skor hanya terhadap referensi yang diklaim, bukan label Kaggle."""
    scores = validate_scores(labels, actual, scores)
    validate_threshold(threshold)
    genuine = np.asarray([[a == label for label in labels] for a in actual])
    foreign = np.asarray([a == UNKNOWN for a in actual])[:, None] & np.ones_like(genuine)
    accepted = np.isfinite(scores) & (scores >= threshold)
    impostor = ~genuine
    fn = int((genuine & ~accepted).sum())
    fp = int((impostor & accepted).sum())
    fp_foreign = int((foreign & accepted).sum())
    n_genuine, n_impostor, n_foreign = map(int, (genuine.sum(), impostor.sum(), foreign.sum()))
    return {"genuine": n_genuine, "impostor": n_impostor, "foreign_pairs": n_foreign,
            "false_reject": fn, "false_accept": fp, "foreign_accept": fp_foreign,
            "frr": ratio(fn, n_genuine), "far": ratio(fp, n_impostor),
            "foreign_far": ratio(fp_foreign, n_foreign)}


def validate_threshold(value):
    if not math.isfinite(value) or not -1 <= value <= np.nextafter(1., np.inf):
        raise ValueError("Ambang kosinus tidak sah.")


@dataclass(frozen=True)
class Limits:
    far: float
    frr: float
    wrong: float
    p95_ms: float

    def __post_init__(self):
        if (any(not math.isfinite(x) or not 0 <= x <= 1 for x in (self.far, self.frr, self.wrong))
                or self.frr >= 1 or self.far >= 1 or not math.isfinite(self.p95_ms) or self.p95_ms <= 0):
            raise ValueError("Batas penerimaan tidak sah.")


def thresholds(scores):
    # Kandidat di batas keputusan, termasuk ambang yang menolak semua.
    finite = scores[np.isfinite(scores)]
    return sorted(set([-1., float(np.nextafter(1., np.inf)), *map(float, finite),
                       *map(float, np.nextafter(finite, np.inf))]))


def passes_identification(m, limits):
    return (m["far"] is not None and m["false_nonmatch"] is not None
            and m["far"] <= limits.far and m["false_nonmatch"] <= limits.frr
            and m["misidentification"] <= limits.wrong)


def passes_verification(m, limits):
    return (m["far"] is not None and m["frr"] is not None and m["foreign_far"] is not None
            and max(m["far"], m["foreign_far"]) <= limits.far and m["frr"] <= limits.frr)


def calibrate(labels, actual, scores, limits):
    """Hanya split validasi. Jangan memanggil dengan data uji akhir."""
    scores = validate_scores(labels, actual, scores)
    if UNKNOWN not in actual or not all(label in actual for label in labels):
        raise ValueError("Validasi membutuhkan peserta dan relawan asing.")
    candidates = thresholds(scores)
    ids, checks = [], []
    for value in candidates:
        ident = identification(labels, actual, scores, value)
        check = verification(labels, actual, scores, value)
        if passes_identification(ident, limits):
            ids.append((ident["false_nonmatch"], ident["far"], -value, value))
        if passes_verification(check, limits):
            checks.append((check["frr"], max(check["far"], check["foreign_far"]), -value, value))
    if not ids or not checks:
        raise ValueError("Tidak ada ambang yang memenuhi batas validasi; uji akhir ditahan.")
    return {"identification": min(ids)[-1], "verification": min(checks)[-1]}


class Stability:
    """Kandidat aturan berurutan; tidak membuktikan kestabilan kamera fisik."""
    def __init__(self, frames, max_gap_seconds):
        if type(frames) is not int or frames < 2 or not math.isfinite(max_gap_seconds) or max_gap_seconds <= 0:
            raise ValueError("Aturan stabilitas tidak sah.")
        self.frames, self.max_gap = frames, max_gap_seconds
        self.reset()

    def reset(self):
        self.identity, self.count, self.last = None, 0, None

    def push(self, identity, instant):
        if not math.isfinite(instant) or identity in (None, UNKNOWN):
            self.reset()
            return False
        if (self.identity != identity or self.last is None or instant <= self.last
                or instant - self.last > self.max_gap):
            self.reset()
        self.identity, self.last = identity, instant
        self.count += 1
        return self.count >= self.frames
