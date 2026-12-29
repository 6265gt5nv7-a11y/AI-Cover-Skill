"""Offline checks. Use the studio's web Python for the integration cases."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import install
import studio_env as runtimes
import studio_progress


class Sources(unittest.TestCase):
    def setUp(self):
        self.args = SimpleNamespace(torch_mirror=None, torch_index=None, pip_mirror=None, insecure=False)

    def test_cuda_fallback(self):
        with patch.object(install, "run", side_effect=[SystemExit(1), None]) as run:
            install.install_torch(["python", "-m", "pip", "install"], "cu128", self.args)
        first, second = [call.args[0] for call in run.call_args_list]
        for cmd, url in zip([first, second], [install.CU128_INDEX, install.CU128_INDEX_FALLBACK]):
            self.assertEqual(cmd.count("--index-url"), 1)
            self.assertEqual(cmd[cmd.index("--index-url")+1], url)
            self.assertEqual(cmd[-2:], install.parse_torch_lock(install.TORCH_LOCK_CU128))
            self.assertNotIn("--trusted-host", cmd)

    def test_custom_source_no_fallback(self):
        self.args.torch_mirror = "https://example.invalid/custom"
        with patch.object(install, "run", side_effect=SystemExit(1)) as run:
            with self.assertRaises(SystemExit):
                install.install_torch(["pip", "install"], "cu128", self.args)
            self.assertEqual(run.call_count, 1)
            self.assertIn(self.args.torch_mirror, run.call_args.args[0])

    def test_pypi_retry_limited(self):
        self.args.insecure = True
        with patch.object(install, "run", side_effect=SystemExit(1)) as run:
            with self.assertRaises(SystemExit):
                install.indexed_pip(["pip", "install"], ["-r", "requirements.txt"], self.args)
            self.assertEqual(run.call_count, 2)
            self.assertIn(install.PIP_MIRRORS["official"], run.call_args.args[0])
            self.assertNotIn("--trusted-host", run.call_args.args[0])

    def test_progress(self):
        job = dict(stage="", percent=None)
        studio_progress.observe(job, "[retry-index] PyTorch")
        self.assertIn("官方源", job["stage"])
        self.assertIsNone(job["percent"])


class Discovery(unittest.TestCase):
    def test_broken_default_does_not_hide_usable_modes(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            files = [root / name for name in ("incomplete", "cpu", "cuda")]
            for f in files:
                f.touch()
            broken, cpu, cuda = map(str, files)
            (root / ".studio-python").write_text(cpu, encoding="utf8")
            packages = {cpu: runtimes.REQUIRED["lite"], cuda: runtimes.REQUIRED["standard"]}
            with patch.object(runtimes, "PKG_ROOT", root), patch.object(runtimes, "registered",
                    side_effect=lambda m: cuda if m == "standard" else None), patch.object(
                    runtimes, "venv_python_path", return_value=broken), patch.object(
                    runtimes, "packages", side_effect=lambda p: packages.get(p, set())):
                result = runtimes.discover()
            self.assertEqual(result["lite"], (cpu, []))
            self.assertEqual(result["standard"], (cuda, []))
            self.assertEqual(result["pro"][1], ["noisereduce"])

    def test_retry_avoids_active_directory(self):
        current = install.studio_dir("standard", "a") / "Scripts" / "python.exe"
        with patch.object(runtimes, "registered", return_value=str(current)):
            self.assertEqual(runtimes.pending_slot("standard"), "b")


class Activation(unittest.TestCase):
    def setUp(self):
        try:
            import studio
        except ModuleNotFoundError as exc:
            if exc.name not in ("fastapi", "uvicorn", "pydantic"):
                raise
            self.skipTest("Run with the web Python to test studio activation")
        self.studio = studio

    def test_only_verified_install_is_activated(self):
        s = self.studio
        task = s.Task(action="install", mode="standard", voice="quill")
        for failure in ("deps", "imports", "models", "missing", None):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as folder:
                dest = Path(folder) / "record.json"
                s.save(dest, {"python": "old"})
                def run(*args, **kwargs):
                    if args[3] == failure:
                        raise ValueError(failure)
                with patch.object(runtimes, "discover", return_value={"standard": (None, ["torch"])}), \
                     patch.object(runtimes, "record", return_value=dest), \
                     patch.object(runtimes, "verify", side_effect=ValueError if failure=="imports" else None), \
                     patch.object(s, "venv_python_path", return_value="new"), \
                     patch.object(s, "run", side_effect=run), patch.object(s, "job", dict(stage="", percent=None)), \
                     patch.object(s, "missing", return_value=failure=="missing"):
                    if failure:
                        with self.assertRaises(ValueError):
                            s.install_components(Path(folder), task)
                    else:
                        s.install_components(Path(folder), task)
                    self.assertEqual(s.read(dest)["python"], "old" if failure else "new")


if __name__ == "__main__":
    unittest.main()
