import argparse
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import finish


class FinishTest(unittest.TestCase):
    def parse(self, flags):
        parser = argparse.ArgumentParser()
        finish.add_options(parser)
        return finish.plan(parser.parse_args(flags.split()), duration=17)

    def test_opt_in(self):
        self.assertIsNone(self.parse("")["finish"])
        self.assertEqual(self.parse("--finish k")["edits"], [])
        plan = self.parse("--legato 4:9 --soften 2:3 --legato 11:13")
        self.assertEqual(plan["finish"], "l")
        self.assertEqual(plan["edits"][0]["kind"], "soften")

    def test_ranges(self):
        for flags in ["--legato 10:18", "--legato 2:4 --soften 3:5",
                      "--sustain 2:2.1:3", "--soften nan:3", "--finish l",
                      "--finish k --legato 3:7", "--legato 5:3"]:
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                self.parse(flags)

    def test_audio(self):
        sr = finish.SR
        t = np.arange(sr) / sr
        x = .3 * np.sin(2 * np.pi * 220 * t)
        y = finish.spectral_match(x, x)
        self.assertEqual(y.shape, x.shape)
        self.assertTrue(np.isfinite(y).all())
        with self.assertRaises(ValueError):
            finish.spectral_match(x, x * 0)
        stereo = np.stack([x, x], axis=1)
        lead, backing = finish.soften_tracks(stereo, stereo)
        self.assertEqual(lead.shape, backing.shape)
        self.assertLess(np.linalg.norm(backing), np.linalg.norm(stereo))
        lead[sr // 3:] = 0
        result = finish.sustain(lead, sr // 4)
        self.assertEqual(result.shape, lead.shape)
        self.assertGreater(result[sr // 2:].std(), .02)
        with self.assertRaises(ValueError):
            finish.sustain(lead * 0, sr // 4)


if __name__ == "__main__":
    unittest.main()
