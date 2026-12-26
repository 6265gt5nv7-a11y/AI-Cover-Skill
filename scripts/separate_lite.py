#!/usr/bin/env python3
"""Lite-mode separation via demucs (CPU friendly, short clips).

The htdemucs weights (~80 MB, single file) are downloaded automatically on first
run from dl.fbaipublicfiles.com into the torch hub cache
(~/.cache/torch/hub/checkpoints/955717e8-8726e21a.th).

Offline / manual import:
  * run once on any networked machine (or fetch the file from
    https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th)
  * place it at <TORCH_HOME>/hub/checkpoints/955717e8-8726e21a.th
    (default TORCH_HOME = ~/.cache/torch)

Usage:
    python separate_lite.py --input song.wav --out-dir out [--model htdemucs]
Outputs: out/<model>/<name>/vocals.wav and no_vocals.wav
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", default="htdemucs", help="demucs model name")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"],
                    help="cpu = Lite 默认；cuda 仅在 GPU 可用时选择")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cmd = [args.python, "-m", "demucs", "--two-stems=vocals",
           "-n", args.model, "-o", str(args.out_dir)]
    if args.device != "auto":
        cmd += ["-d", args.device]
    cmd += [str(args.input)]
    print("  $ " + " ".join(cmd))
    if args.dry_run:
        return 0
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit("demucs failed (exit %d)。首次运行需要联网下载 htdemucs 权重（约 80MB），"
                         "离线机器请按脚本头部的说明手动放置权重。" % r.returncode)
    out = Path(args.out_dir) / args.model / (Path(args.input).stem)
    if not (out / "vocals.wav").exists():
        raise SystemExit("demucs 未产出预期文件：%s" % out)
    print("分离完成: %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
