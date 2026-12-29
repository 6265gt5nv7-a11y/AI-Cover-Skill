"""Stage tracking from real CLI formats, without loading audio models."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import studio_progress as progress


class TestProgress(unittest.TestCase):
    def task(self, action="preview", mode="lite"):
        return progress.initial("id", SimpleNamespace(
            action=action, mode=mode, seconds=130, duration=20))

    def test_lite(self):
        job = self.task()
        self.assertEqual(job["seconds"], 20)
        for line, expected in [
            (r"  $ C:\python.exe -B C:\声屿 工作室\scripts\separate_lite.py --input demo.wav", 5),
            ("Separating track demo.wav", 8),
            (" 50%|####     |", 20),
            ("100%|#########|", 33),
            ("  $ python -B /home/studio/scripts/rvc_convert.py --input vocals.wav", 35),
            ("Loading weights: 100%|########|", 35),
            ("  $ python -B /home/studio/scripts/mix_master.py --out master.wav", 90),
        ]:
            progress.observe(job, line)
            self.assertEqual(job["percent"], expected)
        progress.begin(job,"测量响度","verify_mix")
        self.assertEqual(job["percent"],98)

    def test_full_and_setup(self):
        job = self.task("full","standard")
        self.assertEqual(job["seconds"],130)
        progress.observe(job,"  $ python -B /p/scripts/separate.py karaoke --input a.wav")
        self.assertEqual(job["percent"],22)
        self.assertIsNone(self.task("install")["percent"])

    def test_mp3_recovery(self):
        job = self.task("full", "pro")
        progress.observe(job, "[decode-retry] SoundFile: error")
        self.assertIn("FFmpeg", job["stage"])
        progress.observe(job, "[decode-ok] FFmpeg")
        self.assertEqual(job["stage"], "准备音频")
        progress.observe(job, "  $ python -B /p/scripts/separate.py vocals --input song.wav")
        self.assertEqual(job["stage"], "分离人声与伴奏")

    def test_pro_preview(self):
        job = self.task("preview", "pro")
        progress.observe(job, "  $ python -B /p/scripts/denoise.py --strength 0.4")
        self.assertEqual(job["percent"], 32)
        self.assertEqual(job["mode"], "pro")
        self.assertIn("底噪", job["stage"])

    def test_reload(self):
        with patch.object(progress.time,"monotonic",return_value=10):
            job = self.task()
        with patch.object(progress.time,"monotonic",return_value=20):
            progress.begin(job,"转换音色","trial")
        with patch.object(progress.time,"monotonic",return_value=90):
            a = progress.snapshot(job)
            self.assertEqual(a, progress.snapshot(job))
            self.assertEqual((a["elapsed"],a["stageSeconds"]),(80,70))
            self.assertNotIn("started",a)


if __name__=="__main__":
    unittest.main()
