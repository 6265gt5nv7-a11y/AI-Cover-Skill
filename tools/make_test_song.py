#!/usr/bin/env python3
"""生成合成测试歌曲（30 秒，CC0，可自由分发与使用）。

一条"主旋律"（带颤音、力度包络）+ 和弦铺底 + 低音 + 鼓点，输出 44.1 kHz 立体声 WAV。
用途：无版权素材时验证整条流水线（分离/换声/混音/验收）能否跑通。
注意：合成素材只能验证"管道是否工作"，不能评价音色或听感。

Usage: python make_test_song.py --out test_song.wav [--seconds 30]
"""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "scripts"))
from _paths import selftest_exit  # noqa: E402

import argparse


SR = 44100


def hz(midi: int) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def main() -> int:

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="test_song.wav")
    ap.add_argument("--seconds", type=float, default=30.0)
    args = ap.parse_args()
    if selftest_exit(args, "make_test_song.py"):
        return 0
    import numpy as np
    import soundfile as sf

    n = int(SR * args.seconds)
    t = np.arange(n) / SR
    rng = np.random.default_rng(7)

    # 和弦铺底（C-Am-F-G 循环）
    chords = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]
    pad = np.zeros(n)
    bar = 4.0
    for i in range(int(args.seconds // bar) + 1):
        s = int(i * bar * SR)
        if s >= n:
            break
        e = min(int((i + 1) * bar * SR), n)
        seg_t = t[s:e] - t[s]
        env = np.minimum(1.0, seg_t * 6) * np.minimum(1.0, (bar - seg_t) * 4)
        for m in chords[i % len(chords)]:
            pad[s:e] += 0.05 * env * np.sin(2 * np.pi * hz(m) * seg_t)

    # 低音 + 鼓点
    bass = np.zeros(n)
    kick = np.zeros(n)
    for k in range(int(args.seconds * 2)):
        s = int(k * 0.5 * SR)
        if s >= n:
            break
        e = min(n, s + int(0.45 * SR))
        seg_t = t[s:e] - t[s]
        bass[s:e] += 0.16 * np.exp(-seg_t * 3) * np.sin(2 * np.pi * hz(36 + (k % 4 == 2) * 5) * seg_t)
        e2 = min(n, s + int(0.12 * SR))
        seg_t2 = t[s:e2] - t[s]
        kick[s:e2] += 0.3 * np.exp(-seg_t2 * 30) * np.sin(2 * np.pi * (60 + 40 * np.exp(-seg_t2 * 20)) * seg_t2)

    # "主唱"：音符序列 + 颤音 + 音节包络（模拟一句一句的演唱）
    notes = [72, 74, 76, 79, 76, 74, 72, 67, 69, 72, 74, 76, 72, 69, 67, 64]
    lead = np.zeros(n)
    per = 1.6
    for i, m in enumerate(notes):
        s = int(i * per * SR)
        e = min(n, int((i + 0.9) * per * SR))
        if s >= n:
            break
        seg_t = t[s:e] - t[s]
        f0 = hz(m) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * seg_t))
        phase = 2 * np.pi * np.cumsum(f0) / SR
        env = np.minimum(1.0, seg_t * 12) * np.minimum(1.0, (per - seg_t) * 10)
        lead[s:e] = 0.22 * env * np.sin(phase)

    inst = pad + bass + kick + 0.01 * rng.normal(0, 1, n)
    mix = np.stack([inst + lead, (inst + lead) * 0.98], axis=1)
    mix = np.clip(mix, -0.99, 0.99).astype(np.float32)
    sf.write(args.out, mix, SR, subtype="PCM_24")
    print("合成测试歌曲已写入 %s（%.1f 秒，CC0，可随技能包分发）" % (args.out, len(mix) / SR))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


