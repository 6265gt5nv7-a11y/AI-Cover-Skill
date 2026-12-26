#!/usr/bin/env python3
"""Custom voice safe-loading test (requires torch).

1. A legacy checkpoint carrying an executable class must FAIL weights_only=True
   verification, and the importer must refuse (never fall back to unsafe loading).
2. A genuine RVC v2 checkpoint must verify cleanly with weights_only=True.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
VOICES = PKG / "scripts" / "voices.py"


def main() -> int:
    try:
        import torch  # noqa: F401
    except ImportError:
        print("SKIP: torch not installed in this interpreter")
        return 0

    work = PKG / "tests" / ".safe_load"
    work.mkdir(parents=True, exist_ok=True)

    # 1) craft a hostile checkpoint: a class instance with __reduce__ (classic pickle code exec)
    #    padded with a large tensor so it passes the size gate and reaches weights_only parsing
    class Evil:
        def __reduce__(self):
            return (eval, ("'danger'",))

    evil = work / "evil.pth"
    torch.save({"weight": torch.zeros(1_000_000), "evil": Evil(), "config": {"a": 1}}, str(evil))

    r = subprocess.run([sys.executable, "-B", str(VOICES), "import",
                        "--pth", str(evil), "--name", "evil_test", "--license", "test", "--verify"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    refused = ("安全校验失败" in out) and ("不会自动执行" in out) and ("OK" not in out)
    print("[1] unsafe verify refused:", "PASS" if refused else "FAIL")
    print(out[-400:])
    rc = 0 if refused else 1

    # 2) benign RVC checkpoint passes with weights_only=True
    benign = PKG / "models" / "assets" / "voices" / "mutsumi" / "mutsumi.pth"
    if benign.is_file():
        r2 = subprocess.run([sys.executable, "-B", str(VOICES), "import",
                             "--pth", str(benign), "--name", "benign_test", "--license", "test", "--verify"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok2 = "OK（识别到 RVC 字段" in (r2.stdout + r2.stderr)
        print("[2] benign RVC verify:", "PASS" if ok2 else "FAIL")
        rc |= 0 if ok2 else 1
    else:
        print("[2] benign RVC verify: SKIP (模型未安装)")

    # cleanup
    for vid in ("evil_test", "benign_test"):
        d = PKG / "models" / "assets" / "voices" / vid
        if d.is_dir():
            shutil.rmtree(d)
    print("RESULT:", "PASS" if rc == 0 else "FAIL")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
