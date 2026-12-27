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
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--duration", type=float)
    args = ap.parse_args()
    if selftest_exit(args, "audio_prepare.py"):
        return 0
    import numpy as np
    import soundfile as sf
    import soxr

    if args.start < 0 or (args.duration is not None and args.duration <= 0):
        ap.error("切片起点须非负，时长须为正数")
    with sf.SoundFile(args.src) as src:
        sr = src.samplerate
        offset = round(args.start * sr)
        if offset >= len(src):
            ap.error("试听起点超出音频长度")
        if offset:
            src.seek(offset)
        frames = round(args.duration * sr) if args.duration is not None else -1
        y = src.read(frames, always_2d=True, dtype="float32")
        if frames >= 0 and len(y) < frames:
            ap.error("选段超过音频结尾，请提前起点或缩短时长")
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


