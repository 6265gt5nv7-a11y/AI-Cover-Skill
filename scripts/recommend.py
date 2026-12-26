#!/usr/bin/env python3
"""Voice recommendation: match user preference to a voice catalog and suggest pitch.

Two modes:
  --query   filter the catalog by gender/style/language keywords
  --source  analyze a vocal file's pitch range and, for every voice, suggest the
            smallest pitch shift (semitones) that brings the source into the
            voice's comfortable range.

Usage:
    python recommend.py --gender female --style dark
    python recommend.py --source vocal.wav --gender female
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

CATALOG = Path(__file__).resolve().parent / "voices_catalog.json"


def load() -> dict:
    return json.loads(CATALOG.read_text(encoding="utf-8-sig"))


def match(voices, gender=None, style=None, lang=None):
    out = []
    for v in voices:
        if gender and v.get("gender") != gender:
            continue
        if lang and lang not in v.get("lang", []):
            continue
        if style:
            if style not in " ".join(v.get("style", [])):
                continue
        out.append(v)
    return out


def source_f0(path: str) -> float | None:
    try:
        import librosa
        import numpy as np
        import soundfile as sf
        y, sr = sf.read(path, always_2d=True, dtype="float32")
        mono = y.mean(axis=1)[: 60 * sr]  # first 60 s is enough
        f0, voiced, _ = librosa.pyin(mono, fmin=70, fmax=900, sr=sr,
                                     frame_length=2048, hop_length=512)
        vals = f0[voiced & np.isfinite(f0)]
        return float(np.median(vals)) if vals.size else None
    except Exception as exc:  # noqa: BLE001
        print("f0 analysis skipped: %s" % exc, file=sys.stderr)
        return None


def suggest_pitch(median: float, lo: float, hi: float) -> int:
    best, best_p = None, None
    for p in range(-12, 13):
        f = median * 2 ** (p / 12)
        if lo <= f <= hi:
            if best is None or abs(p) < abs(best):
                best, best_p = p, f
    if best is not None:
        return best
    # no shift lands inside: pick the closest boundary
    cands = {p: min(abs(median * 2 ** (p / 12) - lo), abs(median * 2 ** (p / 12) - hi))
             for p in range(-12, 13)}
    return min(cands, key=cands.get)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gender", choices=["female", "male"])
    ap.add_argument("--style", help="keyword, e.g. cute / dark / soft")
    ap.add_argument("--lang", help="zh / ja / en")
    ap.add_argument("--source", help="vocal file for pitch-range analysis")
    args = ap.parse_args()

    data = load()
    hits = match(data["voices"], args.gender, args.style, args.lang)
    median = source_f0(args.source) if args.source else None

    print("== AI 音色推荐 ==")
    if median:
        print("源人声中位音高: %.1f Hz (%s)" % (median, _note(median)))
    if not hits:
        print("没有匹配的音色。当前目录:", ", ".join(v["name"] for v in data["voices"]))
        print("更多音色来源见 voices_catalog.json 的 more_voices。")
        return 1
    for i, v in enumerate(hits, 1):
        lo, hi = v["typical_f0_hz"]
        pitch = suggest_pitch(median, lo, hi) if median else None
        print("%d. %s [%s] %s | %s" % (i, v["name"], v["id"], "/".join(v["style"]), v["lang"]))
        print("   音色舒适区 %d-%d Hz | %s" % (lo, hi, v["pitch_hint"]))
        if pitch is not None:
            print("   建议 pitch: %+d 半音（输出约 %.0f Hz）" % (pitch, median * 2 ** (pitch / 12)))
        print("   许可: %s" % v["license"])
        print("   来源: " + " | ".join("%s %s" % (s["name"], s["url"]) for s in v["sources"]))
    return 0


def _note(hz: float) -> str:
    try:
        import librosa
        return str(librosa.hz_to_note(hz))
    except Exception:  # noqa: BLE001
        return "?"


if __name__ == "__main__":
    raise SystemExit(main())
