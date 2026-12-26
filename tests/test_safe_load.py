#!/usr/bin/env python3
"""Voice import safety regression test v2.2 (requires torch).

Checks behaviour, not just warning text:
  1. Hostile checkpoint -> import exits NON-ZERO, NO voice directory is created,
     NO staging directory left behind, and the name is NOT in the recommendation
     list.
  2. Genuine RVC checkpoint -> import exits 0, directory exists, appears in the
     recommendation list, files are copies (not hard links) and metadata records
     the safe verification.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
VOICES_PY = PKG / "scripts" / "voices.py"
sys.path.insert(0, str(PKG / "scripts"))


def recommend_ids() -> set:
    import recommend  # noqa: WPS433
    return {v["id"] for v in recommend.all_voices()}


def voices_dir() -> Path:
    import _paths
    return _paths.models_dir() / "voices"


def main() -> int:
    try:
        import torch  # noqa: F401
    except ImportError:
        print("SKIP: torch not installed in this interpreter")
        return 0

    work = PKG / "tests" / ".safe_load"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    vdir = voices_dir()
    rc = 0

    try:
        # 1) hostile checkpoint, padded to pass the size gate
        class Evil:
            def __reduce__(self):
                return (eval, ("'danger'",))

        evil = work / "evil.pth"
        torch.save({"weight": torch.zeros(1_000_000), "evil": Evil(), "config": {"a": 1}}, str(evil))
        before = set(vdir.iterdir()) if vdir.is_dir() else set()
        r = subprocess.run([sys.executable, "-B", str(VOICES_PY), "import",
                            "--pth", str(evil), "--name", "evil_test", "--license", "test"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = r.stdout + r.stderr
        after = set(vdir.iterdir()) if vdir.is_dir() else set()
        no_dir = not (vdir / "evil_test").exists()
        no_stage = all(not p.name.startswith(".import_") for p in after) and before == after
        not_listed = "evil_test" not in recommend_ids()
        refused = r.returncode != 0 and "安全校验失败" in out and no_dir and no_stage and not_listed
        print("[1] hostile import refused:", "PASS" if refused else "FAIL",
              "(rc=%s, dir_exists=%s, no_stage=%s, listed=%s)" % (
                  r.returncode, not no_dir, no_stage, not not_listed))
        if not refused:
            print(out[-500:])
            rc = 1

        # 2) genuine RVC checkpoint
        benign = Path(_models_dir()) / "voices" / "mutsumi" / "mutsumi.pth"
        if benign.is_file():
            r2 = subprocess.run([sys.executable, "-B", str(VOICES_PY), "import",
                                 "--pth", str(benign), "--name", "benign_test", "--license", "test"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
            d = vdir / "benign_test"
            ok_rc = r2.returncode == 0
            ok_dir = d.is_dir()
            ok_list = "benign_test" in recommend_ids()
            meta = {}
            if ok_dir and (d / "voice.json").is_file():
                meta = json.loads((d / "voice.json").read_text(encoding="utf-8-sig"))
            ok_verified = meta.get("verified") == "weights_only=True"
            dst = d / benign.name
            same = dst.exists() and os.path.samefile(benign, dst)
            ok_copy = dst.exists() and not same
            ok_sha = bool(meta.get("model_sha256"))
            ok2 = ok_rc and ok_dir and ok_list and ok_verified and ok_copy and ok_sha
            print("[2] benign import:", "PASS" if ok2 else "FAIL",
                  "(rc=%s, dir=%s, listed=%s, verified=%s, copied=%s, sha=%s)" % (
                      r2.returncode, ok_dir, ok_list, ok_verified, ok_copy, ok_sha))
            rc |= 0 if ok2 else 1
            if d.is_dir():
                subprocess.run([sys.executable, "-B", str(VOICES_PY), "remove", "benign_test", "--yes"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
        else:
            print("[2] benign import: SKIP (模型未安装)")
    finally:
        # cleanup any leftovers
        for vid in ("evil_test", "benign_test"):
            d = voices_dir() / vid
            if d.is_dir():
                shutil.rmtree(d, ignore_errors=True)
        for p in (voices_dir().glob(".import_*") if voices_dir().is_dir() else []):
            shutil.rmtree(p, ignore_errors=True)
        shutil.rmtree(work, ignore_errors=True)

    print("RESULT:", "PASS" if rc == 0 else "FAIL")
    return rc


def _models_dir() -> str:
    import _paths
    return str(_paths.models_dir())


if __name__ == "__main__":
    raise SystemExit(main())
