import importlib.util
import unittest


HAS_DEPS = all(importlib.util.find_spec(name) is not None for name in ("numpy", "PIL"))
if HAS_DEPS:
    import numpy as np
    from backend.app.dl_features import extract_features


@unittest.skipUnless(HAS_DEPS, "Dependensi inferensi opsional belum terpasang.")
class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.batch = np.zeros((1, 224, 224, 3), dtype=np.float32)
        self.batch[:, :, 0, :] = 1

    def test_members_and_views_remain_separate(self):
        def member(offset):
            def model(views, training):
                self.assertFalse(training)
                return np.repeat(views[:, 0, 0, :1] + offset, 512, axis=1)
            return model
        output = extract_features([member(i) for i in range(3)], self.batch)
        self.assertEqual(output.shape, (1, 3, 2, 512))
        np.testing.assert_array_equal(output[0, :, :, 0], [[1, 0], [2, 1], [3, 2]])

    def test_invalid_input_rejected(self):
        models = [None] * 3
        for batch in (self.batch.astype(np.float64), self.batch[:, :10], self.batch + 2,
                      np.full_like(self.batch, np.nan), self.batch[:0]):
            with self.subTest(shape=batch.shape, dtype=batch.dtype), self.assertRaises(ValueError):
                extract_features(models, batch)
        with self.assertRaises(ValueError):
            extract_features(models[:2], self.batch)

    def test_invalid_output_rejected(self):
        for model in (lambda x, training: np.zeros((len(x), 31)),
                      lambda x, training: np.full((len(x), 512), np.nan)):
            with self.assertRaises(ValueError):
                extract_features([model] * 3, self.batch)
