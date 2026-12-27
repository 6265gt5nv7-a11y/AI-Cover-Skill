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


def restore_consonants(lead, source, strength):
    """Reinforce unvoiced attacks only. Source and converted stem must be aligned."""
    import numpy as np
    from scipy.ndimage import uniform_filter1d
    from scipy.signal import butter, sosfiltfilt
    if abs(len(lead) - len(source)) > SR // 5:
        raise ValueError("原人声与转换人声时长不一致")
    n = min(len(lead), len(source))
    if not strength or n < SR // 20:
        return lead
    def band(x, lo, hi):
        return sosfiltfilt(butter(3, [lo, hi], fs=SR, btype="bandpass", output="sos"), x)
    def rms(x):
        return np.sqrt(np.maximum(uniform_filter1d(x*x, int(.016*SR)), 0) + 1e-12)
    # Do not mix pitched vowels back into a transposed performance.
    high = band(source[:n], 3800, 10800)
    hiss = rms(high)
    body = rms(band(source[:n], 160, 2400))
    gate = np.clip((hiss/(body+1e-5) - .23)/.72, 0, 1)
    gate *= np.clip((hiss - .001)/.004, 0, 1)
    # Cap added sibilance; avoid doubling fricatives that survived conversion.
    current = rms(band(lead[:n], 3800, 10800))
    gain = np.clip((np.minimum(hiss, .045)-current)/(hiss+1e-6), 0, 1)
    result = lead.copy()
    result[:n] += strength * high * uniform_filter1d(gain*gate, int(.009*SR))
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rvc", required=True, help="rvc_native.wav (40 kHz mono)")
    ap.add_argument("--inst", required=True)
    ap.add_argument("--harm", required=True, help="path or the word 'silence'")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--source-vocal")
    ap.add_argument("--clarity", type=float, default=0)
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
    if not 0 <= args.clarity <= 1:
        ap.error("--clarity 范围为 0 到 1")
    if args.clarity:
        if not args.source_vocal:
            ap.error("--clarity 需要 --source-vocal")
        y = restore_consonants(y, load_stereo(args.source_vocal).mean(axis=1), args.clarity)
    lead = np.stack([y, y], axis=1).astype(np.float32)

    sf.write(os.path.join(args.out_dir, "lead.wav"), lead, SR, subtype="FLOAT")
    sf.write(os.path.join(args.out_dir, "inst.wav"), inst, SR, subtype="FLOAT")
    sf.write(os.path.join(args.out_dir, "harm.wav"), harm, SR, subtype="FLOAT")
    print("stems ready in %s (%d s)" % (args.out_dir, n / SR))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


