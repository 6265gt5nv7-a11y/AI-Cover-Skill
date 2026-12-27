#!/usr/bin/env python3
"""Voice conversion (RVC v1/v2) against the bundled Applio runtime.

Converts a clean vocal stem to a target timbre. The model (.pth) and retrieval
index (.index) are user-provided files placed under models/assets/voices/<name>/.
Every run records input/model/index SHA-256 into cover_result.json.

Usage:
    python rvc_convert.py --input vocal.wav --voice feiyu \\
        --output-dir out --pitch 7 --protect 0.5 --index-rate 0.5
    # or point at files directly:
    python rvc_convert.py --input vocal.wav --model x.pth --index x.index \\
        --output-dir out --pitch 7
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import runpy
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import APPLIO_DIR, models_dir, manifest, selftest_exit  # noqa: E402

DEFAULT_SETTINGS = {
    "model_author": None,
    "precision": "fp16",
    "discord_presence": False,
    "rmvpe_high_register": {"enabled": False, "mode": "true_pitch", "f0_ceil": 1250},
}


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve_voice_files(voice: str | None, model: str | None, index: str | None) -> tuple[Path, Path | None]:
    if model:
        return Path(model).expanduser().resolve(), (Path(index).expanduser().resolve() if index else None)
    if not voice:
        raise SystemExit("need --voice or --model")
    vdir = models_dir() / "voices" / voice
    if not vdir.is_dir():
        raise SystemExit("voice '%s' not found under %s — download it first "
                         "(scripts/install.py models --ids voice-%s or import manually)" % (voice, vdir, voice))
    pths = sorted(vdir.glob("*.pth"))
    idxs = sorted(vdir.glob("*.index"))
    if not pths:
        raise SystemExit("no .pth found in %s" % vdir)
    return pths[0], (idxs[0] if idxs else None)


def ensure_runtime_assets() -> None:
    """Applio expects contentvec/rmvpe inside its own tree. Link or copy them from
    models_dir (models/assets/applio/...) into third_party/applio/rvc/models/..."""
    import shutil

    assets = {
        "embedders/contentvec/pytorch_model.bin": "models/embedders/contentvec/pytorch_model.bin",
        "embedders/contentvec/config.json": "models/embedders/contentvec/config.json",
        "predictors/rmvpe.pt": "models/predictors/rmvpe.pt",
    }
    for rel, dest_rel in assets.items():
        src = models_dir() / "applio" / rel
        dst = APPLIO_DIR / "rvc" / dest_rel
        if not src.is_file():
            raise SystemExit(
                "required runtime asset missing: %s\nRun: python scripts/install.py models --ids applio-contentvec,applio-rmvpe "
                "(or import manually per models/manifest.json)" % src)
        if dst.is_file() and dst.stat().st_size == src.stat().st_size:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
        print("runtime asset ready: %s" % dest_rel)


def main() -> int:
    ap = argparse.ArgumentParser(description="RVC v1/v2 voice conversion (bundled Applio runtime)")
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--voice", default=None, help="voice id under models/assets/voices/")
    ap.add_argument("--model", default=None, help="explicit .pth path (overrides --voice)")
    ap.add_argument("--index", default=None, help="explicit .index path")
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--pitch", type=int, default=0, help="semitones; male->female voice often +7/+12")
    ap.add_argument("--protect", type=float, default=0.5, help="0.0-0.5; higher keeps consonants")
    ap.add_argument("--index-rate", type=float, default=0.5, help="0.0-1.0 timbre retrieval strength")
    ap.add_argument("--f0-method", default="rmvpe", help="rmvpe / crepe / fcpe / hybrid[...]")
    ap.add_argument("--formant-qfrency", type=float, default=0.0, help=">0 enables formant shifting")
    ap.add_argument("--precision", default="fp16", choices=["fp16", "float32"])
    args = ap.parse_args()

    if selftest_exit(args, "rvc_convert.py"):
        return 0
    model, index = resolve_voice_files(args.voice, args.model, args.index)
    ensure_runtime_assets()
    src = args.input.resolve(strict=True)
    out = args.output_dir.resolve()
    if out.exists():
        raise SystemExit("choose a new --output-dir; existing results are never overwritten")
    out.mkdir(parents=True)

    settings = dict(DEFAULT_SETTINGS)
    settings["precision"] = args.precision
    settings_path = out / "applio_settings.json"
    settings_path.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    os.environ.update(
        APPLIO_CONFIG_FILE=str(settings_path),
        APPLIO_LOGS_DIR=str(out / "runtime_logs"),
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        OMP_NUM_THREADS="4",
        PYTHONDONTWRITEBYTECODE="1",
    )
    os.chdir(APPLIO_DIR)
    sys.path.insert(0, str(APPLIO_DIR))

    import numpy as np  # noqa: F401
    import torch  # noqa: F401

    torch.set_num_threads(4)
    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(42)

    native = out / "rvc_native.wav"
    sys.argv = [
        str(APPLIO_DIR / "core.py"),
        "infer",
        "--input-path", str(src),
        "--output-path", str(native),
        "--pth-path", str(model),
        "--index-path", str(index) if index else "",
        "--pitch", str(args.pitch),
        "--index-rate", str(args.index_rate),
        "--protect", str(args.protect),
        "--volume-envelope", "1",
        "--f0-method", args.f0_method,
        "--embedder-model", "contentvec",
        "--export-format", "WAV",
    ]
    if args.formant_qfrency > 0:
        sys.argv += ["--formant-shifting", "--formant-qfrency", str(args.formant_qfrency)]

    try:
        runpy.run_path(str(APPLIO_DIR / "core.py"), run_name="__main__")
    except SystemExit as exc:
        if exc.code not in (0, None):
            raise

    if not native.is_file():
        raise SystemExit("no output produced")
    import soundfile as sf
    y, sr = sf.read(native)
    receipt = {
        "status": "success",
        "model": str(model),
        "model_sha256": sha(model),
        "index": str(index) if index else None,
        "index_sha256": sha(index) if index else None,
        "input": str(src),
        "input_sha256": sha(src),
        "pitch": args.pitch,
        "protect": args.protect,
        "index_rate": args.index_rate,
        "f0_method": args.f0_method,
        "formant_qfrency": args.formant_qfrency,
        "sample_rate": int(sr),
        "seconds": round(len(y) / sr, 3),
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    (out / "cover_result.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8")
    print(native)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
