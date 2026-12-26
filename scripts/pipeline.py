#!/usr/bin/env python3
"""End-to-end AI cover pipeline: separate -> convert -> shift -> mix -> verify.

All stages are separate scripts under scripts/; this file only orchestrates them
and writes a machine-readable report.json.

Usage:
    python pipeline.py --input song.wav --out-dir OUT --voice feiyu --pitch 7
    python pipeline.py --input song.wav --out-dir OUT --model x.pth --index x.index --pitch 0
    python pipeline.py --input song.wav --out-dir OUT --voice feiyu --pitch 7 --dry-run
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import SCRIPTS_DIR  # noqa: E402


def run(cmd: list[str], dry: bool) -> None:
    print("  $ " + " ".join(str(c) for c in cmd))
    if dry:
        return
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit("command failed (exit %d): %s" % (r.returncode, cmd[0]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="song with vocals; wav/flac/ogg/mp3")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--voice", default=None, help="voice id under models/assets/voices/")
    ap.add_argument("--model", default=None, help="explicit .pth (alternative to --voice)")
    ap.add_argument("--index", default=None, help="explicit .index")
    ap.add_argument("--pitch", type=int, default=0,
                    help="semitones; non-octave values shift the accompaniment by the same amount")
    ap.add_argument("--protect", type=float, default=0.5)
    ap.add_argument("--index-rate", type=float, default=0.5)
    ap.add_argument("--f0-method", default="rmvpe")
    ap.add_argument("--denoise", type=float, default=0.0,
                    help="0..1 noisereduce strength on the lead stem (0=off)")
    ap.add_argument("--no-karaoke", action="store_true", help="skip lead/backing split")
    ap.add_argument("--stems-dir", default=None,
                    help="reuse pre-separated stems: vocals.wav / instrumental.wav / Vocals.wav")
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.voice and not args.model:
        raise SystemExit("need --voice or --model")

    py = args.python
    out = Path(args.out_dir).resolve()
    work = out / "work"
    if not args.dry_run and out.exists() and any(out.iterdir()):
        raise SystemExit("--out-dir must be new or empty: %s" % out)
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)

    steps = []

    # 0) normalize input to 44.1k stereo float wav
    song = work / "song.wav"
    steps.append([py, "-B", str(SCRIPTS_DIR / "audio_prepare.py"), "--in", args.input, "--out", str(song)])

    # 1) separation
    sep_dir = out / "sep"
    if args.stems_dir:
        stems_src = Path(args.stems_dir)
        inst_src = stems_src / "instrumental.wav"
        voc_src = stems_src / "vocals.wav"
    else:
        steps.append([py, "-B", str(SCRIPTS_DIR / "separate.py"), "vocals",
                      "--input", str(song), "--out-dir", str(sep_dir), "--python", py])
        inst_src = sep_dir / "song" / "instrumental.wav"
        voc_src = sep_dir / "song" / "vocals.wav"

    if args.no_karaoke:
        lead_src = voc_src
        harm_src = None
    else:
        if args.stems_dir:
            lead_src = stems_src / "Vocals.wav"
            harm_src = stems_src / "vocals_inst.wav"
            if not harm_src.exists():
                harm_src = None
        else:
            steps.append([py, "-B", str(SCRIPTS_DIR / "separate.py"), "karaoke",
                          "--input", str(voc_src), "--out-dir", str(sep_dir / "kara"), "--python", py])
            lead_src = sep_dir / "kara" / "vocals" / "Vocals.wav"
            harm_src = sep_dir / "kara" / "vocals" / "instrumental.wav"

    # 2) optional denoise of the lead stem
    lead_prep = work / "lead_prep.wav"
    if args.denoise and args.denoise > 0:
        steps.append([py, "-B", str(SCRIPTS_DIR / "denoise.py"), "--in", str(lead_src),
                      "--out", str(lead_prep), "--strength", str(args.denoise)])
        rvc_input = lead_prep
    else:
        rvc_input = lead_src

    # 3) voice conversion
    rvc_dir = out / "rvc"
    rvc_cmd = [py, "-B", str(SCRIPTS_DIR / "rvc_convert.py"), "--input", str(rvc_input),
               "--output-dir", str(rvc_dir), "--pitch", str(args.pitch),
               "--protect", str(args.protect), "--index-rate", str(args.index_rate),
               "--f0-method", args.f0_method]
    if args.voice:
        rvc_cmd += ["--voice", args.voice]
    else:
        rvc_cmd += ["--model", args.model]
        if args.index:
            rvc_cmd += ["--index", args.index]
    steps.append(rvc_cmd)

    # 4) post-process RVC output (40k mono -> 44.1k stereo, length-matched)
    steps.append([py, "-B", str(SCRIPTS_DIR / "audio_post.py"),
                  "--rvc", str(rvc_dir / "rvc_native.wav"),
                  "--inst", str(inst_src),
                  "--harm", str(harm_src) if harm_src else "silence",
                  "--out-dir", str(work / "mix")])

    # 5) non-octave pitch: shift accompaniment together with the vocal
    if args.pitch % 12 != 0:
        steps.append([py, "-B", str(SCRIPTS_DIR / "shift.py"), str(args.pitch),
                      "--inst-src", str(work / "mix" / "inst.wav"),
                      "--harm-src", str(work / "mix" / "harm.wav"),
                      "--outdir", str(work / "mix_shift"), "--subtype", "FLOAT"])
        inst_final = work / "mix_shift" / "inst.wav"
        harm_final = work / "mix_shift" / "harm.wav"
    else:
        inst_final = work / "mix" / "inst.wav"
        harm_final = work / "mix" / "harm.wav"

    # 6) mix + master
    master = out / "master.wav"
    steps.append([py, "-B", str(SCRIPTS_DIR / "mix_master.py"), "--profile", "standard",
                  "--out", str(master), "--target", str(args.target_lufs),
                  "--set", "inst=" + str(inst_final),
                  "--set", "lead=" + str(work / "mix" / "lead.wav"),
                  "--set", "harm=" + str(harm_final)])

    # 7) verification
    vjson = out / "master.verify.json"
    steps.append([py, "-B", str(SCRIPTS_DIR / "verify_mix.py"), str(master),
                  "--target-lufs", str(args.target_lufs), "--json", str(vjson)])

    for cmd in steps:
        run(cmd, args.dry_run)

    report = {"dry_run": args.dry_run, "out_dir": str(out),
              "params": {k: getattr(args, k) for k in
                         ("pitch", "protect", "index_rate", "f0_method", "denoise", "target_lufs")},
              "stages": [str(c[2] if len(c) > 2 else c[1]) for c in steps]}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nDone. Master: %s" % master)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
