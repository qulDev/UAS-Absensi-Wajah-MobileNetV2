import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import numpy as np
from PIL import Image

from backend.app.participant_validation import (UNKNOWN, Limits, Probe, Stability, calibrate, identification,
    make_reference, normalize, score_probes, similarities, verification)
from backend.app.participant_pilot import Entry, audit, ensure_full, fingerprint, observe, summary


def vector(axis):
    value = np.zeros((3, 2, 512), dtype=np.float32)
    value[:, :, axis] = 1
    return value


class CandidateTests(unittest.TestCase):
    def setUp(self):
        first, second = vector(0), vector(1)
        self.refs = {"p001": make_reference([first], [first]), "p002": make_reference([second], [second])}
        self.limits = Limits(0, .5, 0, 1000)

    def test_two_sessions_equal_weight_and_views_separate(self):
        reference = make_reference([vector(0)] * 8, [vector(1)])
        np.testing.assert_allclose(reference[:, :, :2], np.ones((3, 2, 2)) / np.sqrt(2))
        features = np.zeros((3, 2, 512), dtype=np.float32)
        for seed in range(3):
            for view in range(2):
                features[seed, view, seed*2+view] = 1
        ref = make_reference([features], [features])
        np.testing.assert_allclose(ref, features)
        np.testing.assert_allclose(similarities([ref], features), [1])

    def test_invalid_features_fail_closed(self):
        for bad in (np.zeros((3, 2, 512)), np.full((3, 2, 512), np.nan), np.ones((3, 512))):
            with self.assertRaises(ValueError):
                normalize(bad)
        with self.assertRaises(ValueError):
            make_reference([], [vector(0)])
        with self.assertRaises(ValueError):
            score_probes(self.refs, [Probe("p001", None)])

    def test_calibration_and_locked_test_are_distinct(self):
        val = [Probe("p001", vector(0)), Probe("p002", vector(1)), Probe("u001", vector(2))]
        labels, actual, scores = score_probes(self.refs, val)
        frozen = calibrate(labels, actual, scores, self.limits)
        self.assertGreater(frozen["identification"], 0)
        self.assertEqual(identification(labels, actual, scores, frozen["identification"])["accuracy"], 1)
        test = [Probe("p001", vector(0)), Probe("p002", None, "tanpa_wajah"), Probe("u002", vector(0))]
        labels, actual, scores = score_probes(self.refs, test)
        metrics = identification(labels, actual, scores, frozen["identification"])
        self.assertEqual(metrics["far"], 1)
        self.assertEqual(metrics["frr"], .5)
        self.assertEqual(metrics["matrix_labels"], ["P01", "P02", "Asing"])
        self.assertEqual(sum(map(sum, metrics["matrix"])), 3)
        self.assertEqual(metrics["wrong_identity"], 0)

    def test_missing_foreign_or_impossible_limits(self):
        labels, actual, scores = score_probes(self.refs, [Probe("p001", vector(0)), Probe("p002", vector(1))])
        with self.assertRaises(ValueError):
            calibrate(labels, actual, scores, self.limits)
        labels, actual, scores = score_probes(self.refs,
            [Probe("p001", vector(0)), Probe("p002", vector(1)), Probe("u001", vector(0)), Probe("u001", vector(1))])
        with self.assertRaises(ValueError):
            calibrate(labels, actual, scores, self.limits)

    def test_tie_wrong_identity_and_detection_outcomes(self):
        tied = vector(0) + vector(1)
        labels, actual, scores = score_probes(self.refs, [
            Probe("p001", tied), Probe("p001", vector(1)), Probe("u001", None, "wajah_ganda")])
        metrics = identification(labels, actual, scores, .5)
        self.assertEqual(metrics["false_reject"], 1)
        self.assertEqual(metrics["wrong_identity"], 1)
        self.assertEqual(metrics["far"], 0)
        self.assertEqual(metrics["false_nonmatch"], 1)
        self.assertEqual(metrics["coverage"], 1/3)

    def test_verification_claim_pair_denominators(self):
        labels, actual, scores = score_probes(self.refs, [
            Probe("p001", vector(0)), Probe("p002", None, "tanpa_wajah"), Probe("u001", vector(0))])
        metrics = verification(labels, actual, scores, .5)
        self.assertEqual(metrics["genuine"], 2)
        self.assertEqual(metrics["impostor"], 4)
        self.assertEqual(metrics["foreign_pairs"], 2)
        self.assertEqual(metrics["far"], .25)
        self.assertEqual(metrics["foreign_far"], .5)
        self.assertEqual(metrics["frr"], .5)

    def test_invalid_split_scores_and_limits(self):
        with self.assertRaises(ValueError):
            identification(("p001", "p002"), ("p001",), np.array([[.5, np.nan]]), .5)
        with self.assertRaises(ValueError):
            identification(("p001",), ("p001",), np.array([[1.]]), float("nan"))
        with self.assertRaises(ValueError):
            Limits(1, .5, 0, 1000)

    def test_stability_resets_on_unknown_change_gap_and_repeat_time(self):
        stable = Stability(3, 2)
        self.assertFalse(stable.push("p001", 1))
        self.assertFalse(stable.push("p001", 2))
        self.assertTrue(stable.push("p001", 3))
        self.assertFalse(stable.push(UNKNOWN, 4))
        self.assertFalse(stable.push("p001", 5))
        self.assertFalse(stable.push("p002", 6))
        self.assertFalse(stable.push("p002", 9))
        self.assertFalse(stable.push("p002", 9))
        self.assertFalse(stable.push("p002", 10))
        self.assertTrue(stable.push("p002", 11))
        self.assertFalse(stable.push(None, 12))


class PilotAuditTests(unittest.TestCase):
    def add(self, root, person, sessions):
        for name in sessions:
            folder = root / person / name
            folder.mkdir(parents=True)
            file = folder / (uuid4().hex + ".jpg")
            file.write_bytes(uuid4().bytes)  # Audit byte-only; bukan foto.

    def test_audit_counts_and_fingerprint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.add(root, "p001", ("latih1", "latih2", "validasi", "uji"))
            entries = audit(root, minimum=1)
            self.assertEqual(summary(entries)["peserta"], 1)
            with self.assertRaises(ValueError):
                ensure_full(entries)
            self.add(root, "p002", ("latih1", "latih2", "validasi", "uji"))
            self.add(root, "u001", ("validasi",))
            self.add(root, "u002", ("uji",))
            entries = audit(root, minimum=1)
            ensure_full(entries)
            before = fingerprint(entries, root)
            entries[-1].path.write_bytes(b"changed")
            self.assertNotEqual(before, fingerprint(audit(root, minimum=1), root))

    def test_audit_rejects_cross_split_and_duplicates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.add(root, "p001", ("latih1", "latih2", "validasi", "uji"))
            entries = audit(root, minimum=1)
            entries[-1].path.write_bytes(entries[0].path.read_bytes())
            with self.assertRaisesRegex(ValueError, "Duplikat"):
                audit(root, minimum=1)
            entries[-1].path.write_bytes(b"new")
            self.add(root, "u001", ("validasi", "uji"))
            with self.assertRaisesRegex(ValueError, "melintasi"):
                audit(root, minimum=1)

    def test_probe_no_inference_on_zero_or_multiple_faces(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"pattern.jpg"
            Image.fromarray(np.zeros((64,64,3), dtype=np.uint8)).save(path)
            entry=Entry("p001","validasi",path,sha256(path.read_bytes()).hexdigest())
            for count, reason in ((0,"tanpa_wajah"),(2,"wajah_ganda")):
                probe=observe(entry, [], lambda rgb: (count,None))
                self.assertIsNone(probe.feature)
                self.assertEqual(probe.failure,reason)
            def synthetic_model(views, training):
                self.assertEqual(views.shape,(2,224,224,3))
                self.assertFalse(training)
                return np.ones((len(views),512),dtype=np.float32)
            probe=observe(entry,[synthetic_model]*3,lambda rgb:(1,rgb))
            self.assertEqual(probe.feature.shape,(3,2,512))
            self.assertIsNone(probe.failure)
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"berubah"):
                observe(entry,[],lambda rgb:(0,None))
