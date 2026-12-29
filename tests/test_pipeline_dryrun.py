#!/usr/bin/env python3
"""Pipeline orchestration dry-run for standard, pro and lite modes.

No models, no audio, no GPU needed: verifies that pipeline.py builds the full
command chain and writes report.json with the expected stages.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent


def run_case(name: str, args: list, expect: set) -> int:
    out = PKG / "tests" / (".dryrun_" + name)
    if out.exists():
        shutil.rmtree(out)
    cmd = [sys.executable, "-B", str(PKG / "scripts" / "pipeline.py"),
           "--input", "example_song.wav", "--out-dir", str(out),
           "--voice", "feiyu", "--pitch", "7", "--dry-run"] + args
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("[%s] FAILED:\n%s" % (name, r.stderr[-2000:]))
        return 1
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    stages = {Path(s).name for s in report.get("stages", [])}
    print("[%s] stages: %s" % (name, sorted(stages)))
    if name == "pro" and report["params"]["denoise"] != 0.4:
        print("[pro] missing effective denoise strength")
        return 1
    if not expect.issubset(stages):
        print("[%s] missing stages: %s" % (name, expect - stages))
        return 1
    print("[%s] OK" % name)
    return 0


def main() -> int:
    base = {"audio_prepare.py", "separate.py", "rvc_convert.py", "audio_post.py",
            "shift.py", "vocal_guard.py", "mix_master.py", "verify_mix.py"}
    rc = run_case("standard", ["--mode", "standard"], base)
    rc |= run_case("pro", ["--mode", "pro"], base | {"denoise.py"})
    rc |= run_case("lite", ["--mode", "lite"],
                   base - {"separate.py"} | {"separate_lite.py"})
    rc |= run_case("finish", ["--mode", "standard", "--finish", "l",
                              "--legato", "2:4"], base | {"finish.py"})
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
