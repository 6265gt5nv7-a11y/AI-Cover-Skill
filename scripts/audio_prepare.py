#!/usr/bin/env python3
"""Normalize any readable audio (wav/flac/ogg/mp3 via libsndfile) to 44.1 kHz stereo float WAV."""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from _paths import selftest_exit  # noqa: E402

import argparse

SR = 44100


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", dest="dst", required=True)
    args = ap.parse_args()
    if selftest_exit(args, "audio_prepare.py"):
        return 0
    import numpy as np
    import soundfile as sf
    import soxr

    y, sr = sf.read(args.src, always_2d=True, dtype="float32")
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    if sr != SR:
        y = soxr.resample(y, sr, SR, quality="HQ")
    y = np.clip(y, -1.0, 1.0).astype(np.float32)
    sf.write(args.dst, y, SR, subtype="FLOAT")
    print("%s -> %s  %d Hz  %.2f s" % (args.src, args.dst, SR, len(y) / SR))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


