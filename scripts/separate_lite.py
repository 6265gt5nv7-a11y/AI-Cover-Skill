#!/usr/bin/env python3
"""Lite-mode separation via demucs (CPU friendly, short clips).

Weight resolution order (no implicit foreign downloads):
  1. torch hub cache: <TORCH_HOME>/hub/checkpoints/955717e8-8726e21a.th
  2. models/assets/demucs/955717e8-8726e21a.th  -> copied into the cache
  3. otherwise: exit with actionable manual-import instructions

Get the weight explicitly:
    python install.py models --mode lite            (downloads, SHA-256 gated)
or manually place it at models/assets/demucs/955717e8-8726e21a.th (84,141,911 bytes,
sha256 8726e21a...), see models/README.md.

Usage:
    python separate_lite.py --input song.wav --out-dir out [--model htdemucs]
Outputs: out/<model>/<name>/vocals.wav and no_vocals.wav
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import models_dir, selftest_exit  # noqa: E402

WEIGHT = "955717e8-8726e21a.th"
WEIGHT_SIZE = 84_141_911
WEIGHT_SHA = "8726e21a993978c7ba086d3872e7608d7d5bfca646ca4aca459ffda844faa8b4"


def torch_hub_checkpoints(python: str) -> Path:
    r = subprocess.run([python, "-c", "import torch; print(torch.hub.get_dir())"],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit("无法确定 torch hub 缓存目录（torch 未安装？）\n" + r.stderr[-500:])
    return Path(r.stdout.strip()) / "checkpoints"


def ensure_weight(python: str) -> Path:
    cache = torch_hub_checkpoints(python) / WEIGHT
    if cache.is_file() and cache.stat().st_size == WEIGHT_SIZE:
        return cache
    local = models_dir() / "demucs" / WEIGHT
    if local.is_file() and local.stat().st_size == WEIGHT_SIZE:
        cache.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local, cache)
        print("已从 models/assets/demucs 复制权重到 %s" % cache)
        return cache
    raise SystemExit(
        "缺少 demucs 权重 %s（%d 字节）。两种方式获取：\n"
        "  1) 联网：python scripts/install.py models --mode lite\n"
        "  2) 手动：下载\n"
        "       https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th\n"
        "     放到 models/assets/demucs/955717e8-8726e21a.th（SHA-256 %s…）\n"
        % (WEIGHT, WEIGHT_SIZE, WEIGHT_SHA[:16]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", default="htdemucs")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--device", default="cpu", choices=["auto", "cpu", "cuda"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if selftest_exit(args, "separate_lite.py"):
        return 0
    ensure_weight(args.python)
    cmd = [args.python, "-m", "demucs", "--two-stems=vocals",
           "-n", args.model, "-o", str(args.out_dir)]
    if args.device != "auto":
        cmd += ["-d", args.device]
    cmd += [str(args.input)]
    print("  $ " + " ".join(cmd))
    if args.dry_run:
        return 0
    # Demucs 4.1 probes Hugging Face before using the installed torch checkpoint.
    # Restrict only this inference subprocess, leaving explicit installs online.
    child_env = os.environ.copy()
    if args.model == "htdemucs":
        child_env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    r = subprocess.run(cmd, env=child_env)
    if r.returncode != 0:
        raise SystemExit("demucs failed (exit %d)" % r.returncode)
    out = Path(args.out_dir) / args.model / (Path(args.input).stem)
    if not (out / "vocals.wav").exists():
        raise SystemExit("demucs 未产出预期文件：%s" % out)
    print("分离完成: %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
