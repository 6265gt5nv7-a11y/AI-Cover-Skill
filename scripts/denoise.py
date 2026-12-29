#!/usr/bin/env python3
"""Optional spectral noise reduction for a vocal stem before conversion.

Requires the optional package `noisereduce`. Processed in 30 s blocks with 1 s
overlap. strength maps directly to noisereduce prop_decrease (0..1).

Why it exists: separated stems carry residual noise that RVC amplifies into
rasp. Mild values (0.3-0.5) help clarity; strong values (>=0.8) eat consonants.
"""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from _paths import selftest_exit  # noqa: E402

import argparse


SR = 44100
PRO_STRENGTH = 0.4


def lead_command(python, source, output, strength):
    """Shared pre-conversion step for full songs and previews."""
    return [python, "-B", _os.path.abspath(__file__), "--in", str(source),
            "--out", str(output), "--strength", str(strength)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", dest="dst", required=True)
    ap.add_argument("--strength", type=float, default=0.5)
    args = ap.parse_args()
    if selftest_exit(args, "denoise.py"):
        return 0
    import numpy as np
    import soundfile as sf

    try:
        import noisereduce as nr
    except ImportError:
        raise SystemExit("noisereduce is not installed (optional dependency). "
                         "pip install noisereduce, or rerun without --denoise.")

    y, sr = sf.read(args.src, always_2d=True, dtype="float32")
    mono = y.mean(axis=1)
    block, over = int(30 * sr), int(1 * sr)
    reduced = np.zeros_like(mono)
    pos = 0
    while pos < len(mono):
        end = min(pos + block, len(mono))
        seg = mono[max(0, pos - over):end]
        out = nr.reduce_noise(y=seg, sr=sr, stationary=False,
                              prop_decrease=float(args.strength),
                              time_mask_smooth_ms=80, freq_mask_smooth_hz=300,
                              n_fft=1024, n_jobs=1)
        off = pos - max(0, pos - over)
        reduced[pos:end] = out[off:off + (end - pos)]
        pos = end
    st = np.stack([reduced, reduced], axis=1).astype(np.float32)
    sf.write(args.dst, st, sr, subtype="FLOAT")
    print("denoised -> %s (strength %.2f)" % (args.dst, args.strength))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


