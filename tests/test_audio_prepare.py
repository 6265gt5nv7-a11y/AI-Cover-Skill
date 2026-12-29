"""MP3 recovery tests. Run with a studio inference Python, not the web venv."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audio_prepare as prep

try:
    import numpy as np
    import soundfile as sf
except ImportError:
    sf = None


@unittest.skipUnless(sf, "Requires core audio dependencies")
class AudioPrepare(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.wav = self.root / "原始 录音.wav"
        self.mp3 = self.root / "输入 音频.MP3"
        # A single pulse marks sample 12000. No recording or model is required.
        buf = np.zeros((48000, 2), dtype="float32")
        buf[12000, :] = .5
        sf.write(self.wav, buf, 48000)

    def test_wav_stays_native_and_range_errors_are_not_retried(self):
        with patch.object(prep.subprocess, "run") as run:
            audio, sr = prep.decode(self.wav, .2, .2)
            self.assertEqual((len(audio), sr), (9600, 48000))
            self.assertEqual(np.argmax(audio[:, 0]), 2400)
            with self.assertRaisesRegex(SystemExit, "超出"):
                prep.decode(self.wav, 2, None)
            with self.assertRaisesRegex(SystemExit, "结尾"):
                prep.decode(self.wav, .9, .4)
            run.assert_not_called()

    @unittest.skipUnless(shutil.which("ffmpeg"), "Requires FFmpeg")
    def test_mp3_retry_preserves_range_and_cleans_up(self):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(self.wav),
                        str(self.mp3)], check=True)
        native = prep.read_frames
        temporary = []

        def fail_mp3_only(path, start, duration):
            if path == self.mp3:
                raise sf.LibsndfileError(1)
            temporary.append(Path(path))
            return native(path, start, duration)

        original = self.mp3.read_bytes()
        with patch.object(prep, "read_frames", side_effect=fail_mp3_only):
            whole, sr = prep.decode(self.mp3, 0, None)
            clip, _ = prep.decode(self.mp3, .2, .2)
            self.assertEqual(sr, 48000)
            self.assertEqual(whole.shape, (48000, 2))
            np.testing.assert_array_equal(whole[9600:19200], clip)
            with self.assertRaisesRegex(SystemExit, "结尾"):
                prep.decode(self.mp3, .9, .4)
        self.assertEqual(len(temporary), 3)
        self.assertFalse(any(p.exists() for p in temporary))
        self.assertEqual(self.mp3.read_bytes(), original)

    def test_missing_decoder_and_non_mp3(self):
        with patch.object(prep, "read_frames", side_effect=sf.LibsndfileError(1)), \
             patch.object(prep.shutil, "which", return_value=None):
            with self.assertRaisesRegex(SystemExit, "未找到 FFmpeg"):
                prep.decode(self.mp3, 0, None)
            with self.assertRaises(sf.LibsndfileError):
                prep.decode(self.wav, 0, None)

    def test_ffmpeg_failure_and_timeout(self):
        with patch.object(prep, "read_frames", side_effect=sf.LibsndfileError(1)), \
             patch.object(prep.shutil, "which", return_value="ffmpeg"):
            for error in [subprocess.CalledProcessError(1, "ffmpeg"), subprocess.TimeoutExpired("ffmpeg", 180)]:
                with patch.object(prep.subprocess, "run", side_effect=error):
                    with self.assertRaisesRegex(SystemExit, "FFmpeg 也未能"):
                        prep.decode(self.mp3, 0, None)


if __name__ == "__main__":
    unittest.main()
