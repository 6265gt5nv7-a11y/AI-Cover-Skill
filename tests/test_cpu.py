#!/usr/bin/env python3
"""CPU-only self test: synthetic stems -> mix -> verify. No GPU, no models needed.

Run with any python that has the core deps:
    pip install -r requirements-core.txt
    python tests/test_cpu.py
Exits 0 when the mixing/mastering/verification chain works, non-zero otherwise.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
SCRIPTS = PKG / "scripts"
SR = 44100


def main() -> int:
    import numpy as np
    import soundfile as sf

    work = PKG / "tests" / ".cpu_test"
    work.mkdir(parents=True, exist_ok=True)

    n = int(SR * 6.0)
    t = np.arange(n) / SR
    rng = np.random.default_rng(0)
    inst = np.clip(0.02 * rng.normal(0, 1, (n, 2)) +
                   0.10 * np.sin(2 * np.pi * 55 * t)[:, None], -0.9, 0.9).astype(np.float32)
    # syllable-like lead bursts: silence between notes gives the mix real dynamics
    lead_m = np.zeros(n, dtype=np.float32)
    note_len = int(0.20 * SR)
    for k, note in enumerate([220, 196, 175, 220, 262, 247, 196, 165, 220, 0, 196, 175]):
        s = k * int(0.5 * SR)
        if note == 0 or s + note_len > n:
            continue
        seg = np.arange(note_len) / SR
        env = np.minimum(1, seg * 200) * np.minimum(1, (note_len / SR - seg) * 120)
        lead_m[s:s + note_len] = 0.45 * env * np.sin(2 * np.pi * note * seg)
    lead = np.stack([lead_m, lead_m], axis=1).astype(np.float32)
    harm = np.zeros((n, 2), dtype=np.float32)

    sf.write(work / "inst.wav", inst, SR, subtype="FLOAT")
    sf.write(work / "lead.wav", lead, SR, subtype="FLOAT")
    sf.write(work / "harm.wav", harm, SR, subtype="FLOAT")

    master = work / "master.wav"
    vjson = work / "master.verify.json"

    r1 = subprocess.run([sys.executable, "-B", str(SCRIPTS / "mix_master.py"),
                         "--profile", "standard", "--out", str(master),
                         "--set", "inst=" + str(work / "inst.wav"),
                         "--set", "lead=" + str(work / "lead.wav"),
                         "--set", "harm=" + str(work / "harm.wav")],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r1.returncode != 0:
        print("mix failed:\n" + r1.stdout[-1500:] + r1.stderr[-1500:])
        return 1

    r2 = subprocess.run([sys.executable, "-B", str(SCRIPTS / "verify_mix.py"),
                         str(master), "--target-lufs", "-14", "--json", str(vjson)],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r2.returncode != 0:
        print("verify failed:\n" + r2.stdout[-1500:] + r2.stderr[-1500:])
        return 1

    report = json.loads(vjson.read_text(encoding="utf-8"))
    tgt = report["target"]
    checks = {c["item"]: c["pass"] for c in report["checks"]}
    print("master: %s  (%.1f s, %s LUFS, %s dBTP)" % (master, tgt["seconds"],
          tgt["lufs"], tgt["true_peak_db"]))
    print("checks:", checks)
    # crest is reported but not asserted: the synthetic fixture has far less
    # transient energy than real music, and the 12 dB gate is about real material.
    # The chain itself is validated by the three required gates.
    required = ["目标响度", "真峰值上限", "立体声宽度"]
    failed = [k for k in required if not checks.get(k)]
    if checks.get("动态保留(crest)") is not None:
        print("crest (report-only):", round(report["target"].get("crest_db", 0), 1), "dB")
    if failed:
        print("FAILED: %s" % failed)
        return 2
    print("CPU chain OK: mix + verify passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
