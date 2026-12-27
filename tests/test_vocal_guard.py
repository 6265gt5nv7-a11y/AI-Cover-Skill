import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vocal_guard import inspect


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.sr = 16000
        t = np.arange(4*self.sr)/self.sr
        self.safe = (.22*np.sin(2*np.pi*230*t))[:, None]
        self.bad = self.safe.copy()
        self.bad[32600:35200] = 0

    def test_dropout_and_locality(self):
        y, events = inspect(self.bad, self.sr, self.safe)
        self.assertEqual(len(events), 1)
        self.assertIn('dropout', events[0]['frames'])
        np.testing.assert_allclose(y, self.safe, atol=1e-7)

    def test_clean(self):
        y, events = inspect(self.safe, self.sr, self.safe)
        self.assertFalse(events)
        np.testing.assert_array_equal(y, self.safe)

    def test_review_only(self):
        x = self.bad.copy()
        x[1000:1050] = 1
        y, events = inspect(x, self.sr)
        self.assertEqual(events[0]['action'], 'review')
        np.testing.assert_array_equal(y, x)

    def test_noise(self):
        x = self.safe.copy()
        x[20000:23000] = np.random.default_rng(1).normal(0, .12, (3000, 1))
        _, events = inspect(x, self.sr, self.safe)
        self.assertIn("periodicity_loss", events[0]["frames"])

    def test_invalid_reference(self):
        for ref in (self.safe[:-1], self.safe*0, self.safe*4, self.safe*np.nan):
            with self.assertRaises(ValueError):
                inspect(self.bad, self.sr, ref)


if __name__ == '__main__':
    unittest.main()
