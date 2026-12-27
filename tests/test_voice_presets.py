import argparse
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from voice_presets import resolve


def settings(style, trial=False, **kwargs):
    args = argparse.Namespace(style=style, voice=None, voices=None, pitch=None,
                              protect=None, index_rate=None, lead_gain=None, mix_profile=None)
    vars(args).update(kwargs)
    resolve(args, trial)
    return args


class TestPresets(unittest.TestCase):
    def test_styles(self):
        for text, expected in [("自然女声", "quill"), ("憨厚", "feiyu_v2"), ("少年男声", "boyish"),
                               ("磁性男声", "juan"), ("清亮女声", "narrator")]:
            self.assertEqual(settings(text).voice, expected)
            self.assertEqual(settings(text, True).voices, expected)

    def test_quill(self):
        a = settings("温柔", True)
        self.assertEqual((a.pitch, a.index_rate, a.protect, a.lead_gain), ("0", .23, .22, -3.42))
        self.assertIn("deesser.threshold_db=-27", a.eq_flags)
        self.assertIn("lead.mud_db=-2.5", a.eq_flags)

    def test_overrides(self):
        a = settings(None, voice="quill", index_rate=0, lead_gain=0, mix_profile="standard")
        self.assertEqual((a.index_rate, a.lead_gain, a.eq_flags), (0, 0, []))
        self.assertEqual(settings(None, True, voices="quill,juan").pitch, "7")
        with self.assertRaises(SystemExit):
            settings("自然", voice="juan")
        with self.assertRaises(SystemExit):
            settings("未知")


if __name__ == "__main__":
    unittest.main()
