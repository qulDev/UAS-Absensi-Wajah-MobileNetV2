import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from backend.app.legacy_participant_pilot import audit_legacy, single_session_reference
from backend.app.participant_validation import Probe


class LegacyAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("latih1", "latih2", "validasi", "uji"):
            session = self.root / name
            session.mkdir()
            (session / "sample.jpg").write_bytes(name.encode())

    def test_test_split_not_read_or_hashed(self):
        (self.root / "uji/sample.jpg").write_bytes(b"latih1")
        entries, counts = audit_legacy(self.root)
        self.assertEqual(counts["uji"], 1)
        self.assertEqual({e.session for e in entries}, {"latih1", "latih2", "validasi"})

    def test_duplicate_opened_split_rejected(self):
        (self.root / "validasi/sample.jpg").write_bytes(b"latih1")
        with self.assertRaisesRegex(ValueError, "Duplikat"):
            audit_legacy(self.root)

    def test_single_session_does_not_read_latih1_or_uji(self):
        for name in ("latih1", "uji"):
            (self.root / name / "sample.jpg").write_bytes(b"latih2")
        entries, counts = audit_legacy(self.root, single_session=True)
        self.assertEqual(counts["latih1"], 1)
        self.assertEqual({e.session for e in entries}, {"latih2", "validasi"})

    def test_single_session_reference_uses_only_latih2(self):
        for i in range(9):
            (self.root / "latih2" / f"{i}.jpg").write_bytes(str(i).encode())
        entries, _ = audit_legacy(self.root)
        feature = np.zeros((3, 2, 512), dtype=np.float32)
        feature[:, :, 0] = 1
        with patch("backend.app.legacy_participant_pilot.observe", return_value=Probe("p001", feature)) as observe:
            refs, rejected, usable = single_session_reference(entries, None, None)
        self.assertEqual(usable, 10)
        self.assertEqual(rejected, {})
        self.assertTrue(all(call.args[0].session == "latih2" for call in observe.call_args_list))
        np.testing.assert_allclose(refs["p001"], feature)

    def test_single_session_reference_rejects_insufficient_samples(self):
        entries, _ = audit_legacy(self.root)
        with patch("backend.app.legacy_participant_pilot.observe", return_value=Probe("p001", None, "tanpa_wajah")):
            with self.assertRaisesRegex(ValueError, "minimal 10"):
                single_session_reference(entries, None, None)

    def test_non_jpg_rejected(self):
        (self.root / "latih1/other.txt").touch()
        with self.assertRaisesRegex(ValueError, "Berkas"):
            audit_legacy(self.root)
