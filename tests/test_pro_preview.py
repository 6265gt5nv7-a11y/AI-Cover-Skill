"""Exercise trial orchestration without invoking models or reading user audio."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import trial


class Preview(unittest.TestCase):
    def render(self, mode, *args, fail=False):
        commands = []
        def capture(cmd, retries):
            name = Path(cmd[2]).stem
            commands.append((name, cmd[3:]))
            if name == "denoise" and fail:
                return 1
            if name == "vocal_guard":
                folder = Path(cmd[cmd.index("--out-dir")+1])
                folder.mkdir()
                (folder / "guard.json").write_text('{"events":[]}')
            return 0
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            argv = ["trial.py", "--input", "song.wav", "--out-dir", str(out),
                    "--mode", mode, "--voices", "juan", "--pitch", "-8", *args]
            with patch.object(sys, "argv", argv), patch.object(trial, "run", capture):
                if fail:
                    with self.assertRaisesRegex(SystemExit, "降噪"):
                        trial.main()
                    self.assertNotIn("rvc_convert", dict(commands))
                    return
                self.assertEqual(trial.main(), 0)
            report = json.loads((out/"trial_report.json").read_text(encoding="utf8"))
            self.assertEqual(report["mode"], mode)
            return report, commands

    def test_pro_with_and_without_soft_backing(self):
        for opts in ([], ["--finish", "k"]):
            with self.subTest(opts=opts):
                report, commands = self.render("pro", *opts)
                self.assertEqual(report["denoise"], 0.4)
                self.assertEqual([args[0] for name, args in commands if name=="separate"],
                                 ["vocals", "karaoke"])
                self.assertEqual([name for name, _ in commands][:5],
                                 ["audio_prepare", "separate", "separate", "denoise", "rvc_convert"])
                args = dict(commands)
                clean = args["denoise"]
                self.assertEqual(clean[clean.index("--strength")+1], "0.4")
                original = clean[clean.index("--in")+1]
                self.assertEqual(Path(original).name, "Vocals.wav")
                self.assertEqual(clean[clean.index("--out")+1],
                                 args["rvc_convert"][args["rvc_convert"].index("--input")+1])
                self.assertEqual(original, args["audio_post"][args["audio_post"].index("--source-vocal")+1])
                self.assertEqual("finish" in args, bool(opts))

    def test_stems_denoised_once_for_multiple_candidates(self):
        _, steps = self.render("pro", "--stems-dir", "stems", "--pitch=-8,-7")
        names = [name for name, _ in steps]
        self.assertNotIn("separate", names)
        self.assertEqual(names.count("denoise"), 1)
        self.assertEqual(names.count("rvc_convert"), 2)

    def test_other_modes_unchanged(self):
        for mode in ["lite", "standard"]:
            report, commands = self.render(mode, "--finish", "k")
            self.assertIsNone(report["denoise"])
            self.assertNotIn("denoise", dict(commands))

    def test_denoise_failure_stops_before_conversion(self):
        self.render("pro", fail=True)


if __name__ == "__main__":
    unittest.main()
