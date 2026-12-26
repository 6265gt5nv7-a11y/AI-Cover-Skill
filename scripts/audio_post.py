#!/usr/bin/env python3
"""Post-process RVC output (40 kHz mono) into 44.1 kHz stereo stems, length-matched.

Writes lead.wav, inst.wav, harm.wav into --out-dir. The harmony stem may be the
literal string "silence", in which case a matching silent track is generated.
"""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from _paths import selftest_exit  # noqa: E402

import argparse
import os

SR = 44100


def load_stereo(path: str) -> np.ndarray:
    import numpy as np
    import soundfile as sf
    import soxr

    y, sr = sf.read(path, always_2d=True, dtype="float32")
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    if sr != SR:
        y = soxr.resample(y, sr, SR, quality="VHQ")
    return y


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rvc", required=True, help="rvc_native.wav (40 kHz mono)")
    ap.add_argument("--inst", required=True)
    ap.add_argument("--harm", required=True, help="path or the word 'silence'")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    if selftest_exit(args, "audio_post.py"):
        return 0
    import numpy as np
    import soundfile as sf
    import soxr

    os.makedirs(args.out_dir, exist_ok=True)

    y, sr = sf.read(args.rvc, always_2d=False, dtype="float32")
    if y.ndim == 2:
        y = y.mean(axis=1)
    if sr != SR:
        y = soxr.resample(y, sr, SR, quality="VHQ")

    inst = load_stereo(args.inst)
    if args.harm.lower() == "silence":
        harm = np.zeros_like(inst)
    else:
        harm = load_stereo(args.harm)

    n = min(len(inst), len(harm))
    inst, harm = inst[:n], harm[:n]
    if len(y) < n:
        y = np.concatenate([y, np.zeros(n - len(y), dtype=y.dtype)])
    y = y[:n]
    lead = np.stack([y, y], axis=1).astype(np.float32)

    sf.write(os.path.join(args.out_dir, "lead.wav"), lead, SR, subtype="FLOAT")
    sf.write(os.path.join(args.out_dir, "inst.wav"), inst, SR, subtype="FLOAT")
    sf.write(os.path.join(args.out_dir, "harm.wav"), harm, SR, subtype="FLOAT")
    print("stems ready in %s (%d s)" % (args.out_dir, n / SR))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


