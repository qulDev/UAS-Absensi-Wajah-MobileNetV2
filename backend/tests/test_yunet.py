import unittest
from unittest.mock import Mock
import numpy as np

from backend.app import yunet
from backend.app.participant_pilot import load_local_detector


class YuNetTests(unittest.TestCase):
    def setUp(self):
        self.rgb = np.full((480, 640, 3), [1, 2, 3], dtype=np.uint8)
        self.detector = Mock()

    def run_crop(self, boxes):
        faces = np.array([list(box) + [0] * 10 + [.95] for box in boxes])
        self.detector.detect.return_value = (1, faces if boxes else None)
        return yunet.crop(self.rgb, self.detector)

    def test_letterbox_and_rgb(self):
        count, crop = self.run_crop([(50, 90, 50, 50)])
        self.assertEqual(count, 1)
        np.testing.assert_array_equal(crop, self.rgb[85:215, 85:215])
        frame = self.detector.detect.call_args.args[0]
        np.testing.assert_array_equal(frame[40, 0], [3, 2, 1])
        self.assertFalse(frame[:40].any())

    def test_empty_or_multiple(self):
        self.assertEqual(self.run_crop([]), (0, None))
        self.assertEqual(self.run_crop([(0, 50, 50, 50)] * 2), (2, None))

    def test_invalid_boxes(self):
        for x in (np.nan, -100, 330):
            self.assertEqual(self.run_crop([(x, 90, 50, 50)]), (1, None))
        self.assertEqual(self.run_crop([(20, 0, 50, 30)]), (1, None))

    def test_edge_clamped(self):
        self.assertEqual(self.run_crop([(0, 40, 50, 50)])[1].shape, (115, 115, 3))

    def test_invalid_model_or_detector(self):
        with self.assertRaises(ValueError):
            yunet.verify(b"invalid")
        with self.assertRaises(ValueError):
            load_local_detector("unknown")

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            yunet.crop(self.rgb[:, :, 0], self.detector)
        self.detector.detect.assert_not_called()
