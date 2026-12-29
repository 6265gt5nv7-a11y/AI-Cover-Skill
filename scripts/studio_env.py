"""Local studio runtime selection. Pending installs never enter discovery."""
import json
import subprocess
import sys
from pathlib import Path

from _paths import PKG_ROOT, venv_python_path
from install import MODES, studio_dir

CORE = set(("torch torchaudio faiss transformers librosa torchcrepe torchfcpe pedalboard "
            "pyloudnorm soundfile soxr numpy scipy click einops onnxruntime").split())
MSST = {"omegaconf", "ml_collections", "rotary_embedding_torch", "beartype"}
REQUIRED = {"lite": CORE | {"demucs"}, "standard": CORE | MSST,
            "pro": CORE | MSST | {"noisereduce"}}
MODULES = sorted(set.union(*REQUIRED.values()))


def record(mode):
    return PKG_ROOT / (".studio-python-" + mode + ".json")


def registered(mode):
    try:
        path = json.loads(record(mode).read_text(encoding="utf-8-sig"))["python"]
        if isinstance(path, str) and path:
            return str(PKG_ROOT / path)
    except (OSError, ValueError, TypeError, KeyError):
        pass


def pending_slot(mode):
    # Retry the inactive directory, keeping partially installed packages for pip.
    active = {Path(p).parent.parent for m in MODES if (p := registered(m))}
    for slot in ("a", "b"):
        if studio_dir(mode, slot) not in active:
            return slot
    raise ValueError("没有空闲的安装目录，请检查本地环境配置")


def packages(python):
    code = ("from importlib.util import find_spec; "
            f"print(' '.join(m for m in {MODULES!r} if find_spec(m)))")
    try:
        return set(subprocess.check_output([python, "-B", "-c", code], cwd=PKG_ROOT,
                   timeout=10, stderr=subprocess.DEVNULL).decode().split())
    except (OSError, ValueError, subprocess.SubprocessError):
        return set()


def discover():
    saved = {mode: registered(mode) for mode in MODES}
    try:
        manual = (PKG_ROOT / ".studio-python").read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeError):
        manual = None
    candidates = [venv_python_path(), manual, *saved.values(), sys.executable]
    cache = {}
    result = {}
    for mode, required in REQUIRED.items():
        best = (None, sorted(required))
        for path in dict.fromkeys([saved[mode], *candidates]):
            if not path or not Path(path).is_file():
                continue
            if path not in cache:
                cache[path] = packages(path)
            missing = sorted(required - cache[path])
            if len(missing) < len(best[1]):
                best = (path, missing)
            if not missing:
                break
        result[mode] = best
    return result


def verify(python, mode, log, gpu):
    code = "import torch; import " + ", ".join(sorted(REQUIRED[mode] - {"torch"}))
    if mode != "lite" and gpu:
        code += "\nif not torch.cuda.is_available(): raise RuntimeError('CUDA unavailable')"
    try:
        subprocess.run([python, "-B", "-c", code], cwd=PKG_ROOT, stdout=log,
                       stderr=subprocess.STDOUT, timeout=150, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("依赖加载检查失败，未切换环境。请查看运行记录") from exc
