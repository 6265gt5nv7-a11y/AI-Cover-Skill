#!/usr/bin/env python3
"""Source separation wrappers around the bundled MSST inference code (MIT).

Two stages, matching the audited route of the reference pipeline:
  vocals   MelBand Roformer (kim)  -> vocals.wav + instrumental.wav
  karaoke  BS-Roformer karaoke     -> Vocals.wav (lead) + instrumental.wav (backing)

Usage:
    python separate.py vocals  --input song.wav  --out-dir sep_out
    python separate.py karaoke --input sep_out/song/vocals.wav --out-dir kara_out
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import MSST_DIR, models_dir, SCRIPTS_DIR, selftest_exit  # noqa: E402

STAGES = {
    "vocals": {
        "model_type": "mel_band_roformer",
        "config": "configs/KimberleyJensen/config_vocals_mel_band_roformer_kj.yaml",
        "ckpt": "msst/vocals/MelBandRoformer.ckpt",
    },
    "karaoke": {
        "model_type": "bs_roformer",
        "config": "configs/config_karaoke_frazer_becruily.yaml",
        "ckpt": "msst/karaoke/bs_roformer_karaoke_frazer_becruily.ckpt",
    },
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=list(STAGES))
    ap.add_argument("--input", required=True, help="wav file or folder of wavs")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--python", default=sys.executable,
                    help="python interpreter with torch installed (default: current)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if selftest_exit(args, "separate.py"):
        return 0
    spec = STAGES[args.stage]
    ckpt = models_dir() / spec["ckpt"]
    if not ckpt.is_file():
        raise SystemExit("checkpoint missing: %s\nRun: python scripts/install.py --models msst-%s"
                         % (ckpt, "vocals" if args.stage == "vocals" else "karaoke"))
    src = Path(args.input)
    if src.is_file():
        tmp_dir = Path(args.out_dir).parent / (".in_" + Path(args.out_dir).name)
        tmp_dir.mkdir(parents=True, exist_ok=True)
        import shutil
        shutil.copy2(src, tmp_dir / src.name)
        input_folder = str(tmp_dir)
    else:
        input_folder = str(src)

    cmd = [args.python, "-B", str(MSST_DIR / "inference.py"),
           "--model_type", spec["model_type"],
           "--config_path", str(MSST_DIR / spec["config"]),
           "--start_check_point", str(ckpt),
           "--input_folder", input_folder,
           "--store_dir", str(Path(args.out_dir)),
           "--extract_instrumental", "--disable_detailed_pbar"]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(MSST_DIR) + os.pathsep + env.get("PYTHONPATH", "")
    print(" ".join(cmd))
    if args.dry_run:
        return 0
    r = subprocess.run(cmd, cwd=str(MSST_DIR), env=env)
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
