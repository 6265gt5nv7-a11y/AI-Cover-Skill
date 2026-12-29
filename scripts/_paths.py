"""Shared path resolution for the AI-Cover-Skill package.

Everything resolves relative to this package so the skill works from any location,
under any agent. A JSON config file (package_root/config.json) or the environment
variable AI_COVER_MODELS_DIR may override where model weights are searched.

GPU detection:
  * physical_nvidia_gpu()  - is an NVIDIA GPU present on the machine? (nvidia-smi)
    Used at INSTALL time to choose the GPU dependency set.
  * torch_cuda_available() - can the CURRENT interpreter actually use CUDA?
    Used at INFERENCE time to choose lite (CPU) vs standard (GPU) mode.

Documentation self-test hook:
  Set AI_COVER_SELFTEST=1 and run any CLI: after argparse succeeds the script
  prints the parsed arguments as JSON and exits 0 without side effects. This lets
  tests validate documented commands (real argument parsing) without installing,
  downloading or running inference.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent.parent
THIRD_PARTY = PKG_ROOT / "third_party"
MSST_DIR = THIRD_PARTY / "msst"
APPLIO_DIR = THIRD_PARTY / "applio"
SCRIPTS_DIR = PKG_ROOT / "scripts"
MODELS_MANIFEST = PKG_ROOT / "models" / "manifest.json"
CONFIG_FILE = PKG_ROOT / "config.json"


def _load_config() -> dict:
    cfg: dict = {}
    if CONFIG_FILE.is_file():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            cfg = {}
    return cfg if isinstance(cfg, dict) else {}


def models_dir() -> Path:
    """Where model weights live. Order: config.json > env var > package default."""
    cfg = _load_config()
    for source in (cfg.get("models_dir"), os.environ.get("AI_COVER_MODELS_DIR")):
        if source:
            p = Path(source).expanduser()
            if p.is_dir():
                return p
    return PKG_ROOT / "models" / "assets"


def venv_python_path(directory=PKG_ROOT / ".venv") -> str | None:
    """Package-local venv interpreter if install.py created one."""
    if os.name == "nt":
        p = directory / "Scripts" / "python.exe"
    else:
        p = directory / "bin" / "python"
    return str(p) if p.is_file() else None


def physical_nvidia_gpu() -> bool:
    """Physical NVIDIA GPU present (hardware check, independent of PyTorch)."""
    import subprocess
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=15)
        return out.returncode == 0 and bool(out.stdout.strip())
    except Exception:  # noqa: BLE001
        return False


def torch_cuda_available() -> bool:
    """Whether the CURRENT Python interpreter's PyTorch can actually use CUDA."""
    import importlib.util
    if importlib.util.find_spec("torch") is None:
        return False
    try:
        import torch
        return bool(torch.cuda.is_available())
    except Exception:  # noqa: BLE001
        return False


def resolve_mode(mode: str, phase: str = "infer") -> str:
    """auto -> lite/standard.

    phase="infer"   : based on whether THIS interpreter's PyTorch can use CUDA.
    phase="install" : based on whether a physical NVIDIA GPU exists (the installer
                      can then pull the CUDA wheel set).
    """
    if mode != "auto":
        return mode
    if phase == "install":
        return "standard" if physical_nvidia_gpu() else "lite"
    return "standard" if torch_cuda_available() else "lite"


def selftest_exit(args, script: str) -> bool:
    """AI_COVER_SELFTEST=1 -> print parsed args, exit 0. No side effects."""
    if os.environ.get("AI_COVER_SELFTEST") != "1":
        return False
    payload = {"selftest": True, "script": script,
               "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()}}
    print(json.dumps(payload, ensure_ascii=False, default=str))
    return True


def manifest() -> dict:
    # utf-8-sig tolerates a BOM, which Windows editors may add to the JSON files
    return json.loads(MODELS_MANIFEST.read_text(encoding="utf-8-sig"))
