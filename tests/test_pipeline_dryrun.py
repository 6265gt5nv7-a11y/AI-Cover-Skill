#!/usr/bin/env python3
"""Pipeline orchestration dry-run: no models, no audio, no GPU needed.

Verifies that pipeline.py builds the full command chain and writes report.json.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent


def main() -> int:
    out = PKG / "tests" / ".dryrun_out"
    if out.exists():
        import shutil
        shutil.rmtree(out)
    r = subprocess.run([sys.executable, "-B", str(PKG / "scripts" / "pipeline.py"),
                        "--input", "example_song.wav", "--out-dir", str(out),
                        "--voice", "feiyu", "--pitch", "7", "--dry-run"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r.stdout)
    if r.returncode != 0:
        print("dry-run failed:\n" + r.stderr[-2000:])
        return 1
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    stages = [Path(s).name for s in report.get("stages", [])]
    print("stages:", stages)
    expected = {"audio_prepare.py", "separate.py", "rvc_convert.py", "audio_post.py",
                "shift.py", "mix_master.py", "verify_mix.py"}
    if not expected.issubset(set(stages)):
        print("missing stages:", expected - set(stages))
        return 2
    print("pipeline dry-run OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
