#!/usr/bin/env python3
"""Normalize any readable audio (wav/flac/ogg/mp3 via libsndfile) to 44.1 kHz stereo float WAV."""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from _paths import selftest_exit  # noqa: E402

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

SR = 44100


def read_frames(path, start, duration):
    import soundfile as sf
    with sf.SoundFile(path) as src:
        sr = src.samplerate
        offset = round(start * sr)
        if offset >= len(src):
            raise SystemExit("试听起点超出音频长度")
        if offset:
            src.seek(offset)
        frames = round(duration * sr) if duration is not None else -1
        y = src.read(frames, always_2d=True, dtype="float32")
        if frames >= 0 and len(y) < frames:
            raise SystemExit("选段超过音频结尾，请提前起点或缩短时长")
        return y, sr


def decode(path, start, duration):
    import soundfile as sf
    try:
        return read_frames(path, start, duration)
    except sf.LibsndfileError as exc:
        if Path(path).suffix.lower() != ".mp3":
            raise
        print("[decode-retry] SoundFile: %s" % exc, flush=True)

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("[decode-error] 无法读取 MP3，未找到 FFmpeg。请安装 FFmpeg 并重启工作室，或改用 WAV。")
    # Decode to seekable PCM, then use the original sample-based slicing and resampler.
    with tempfile.TemporaryDirectory(prefix="cover-mp3-") as folder:
        wav = Path(folder) / "decoded.wav"
        cmd = [ffmpeg, "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
               "-f", "mp3", "-i", str(Path(path).resolve()), "-map", "0:a:0",
               "-c:a", "pcm_f32le", str(wav)]
        try:
            subprocess.run(cmd, check=True, timeout=180)
            result = read_frames(wav, start, duration)
        except (OSError, subprocess.SubprocessError, sf.LibsndfileError) as exc:
            print(exc, file=_sys.stderr)
            raise SystemExit("[decode-error] FFmpeg 也未能读完 MP3，请检查文件和临时磁盘空间，或改用 WAV。")
        print("[decode-ok] FFmpeg", flush=True)
        return result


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
    y, sr = decode(args.src, args.start, args.duration)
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


