#!/usr/bin/env python3
"""End-to-end AI cover pipeline v2: separate -> convert -> shift -> mix -> verify.

Modes:
  lite       CPU friendly, short clips, demucs separation, no karaoke split
  standard   kim 2-stem + karaoke split (recommended for full songs, GPU)
  pro        standard + default light denoise on the lead stem

Usage:
    python pipeline.py --input song.wav --out-dir OUT --voice feiyu --pitch 7
    python pipeline.py --input song.wav --out-dir OUT --voice feiyu --pitch 7 --mode lite
    python pipeline.py --input song.wav --out-dir OUT --model x.pth --index x.index --pitch 0 --json OUT/report.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finish
from voice_presets import resolve
from _paths import SCRIPTS_DIR, resolve_mode, selftest_exit  # noqa: E402


def run(cmd: list[str], dry: bool, retries: int) -> float:
    print("  $ " + " ".join(str(c) for c in cmd))
    if dry:
        return 0.0
    t0 = time.time()
    for attempt in range(retries + 1):
        r = subprocess.run(cmd)
        if r.returncode == 0:
            return time.time() - t0
        print("  (attempt %d failed, exit %d)" % (attempt + 1, r.returncode))
        if attempt < retries:
            time.sleep(4 * (attempt + 1))
    raise SystemExit("command failed after %d retries: %s" % (retries + 1, cmd[0]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, help="song with vocals; wav/flac/ogg/mp3")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--voice", default=None, help="voice id under models/assets/voices/")
    ap.add_argument("--model", default=None, help="explicit .pth (alternative to --voice)")
    ap.add_argument("--index", default=None, help="explicit .index")
    ap.add_argument("--mode", default="auto", choices=["auto", "lite", "standard", "pro"],
                    help="auto = 无 GPU 用 lite，有 GPU 用 standard")
    ap.add_argument("--pitch", type=int, default=None,
                    help="semitones; non-octave values shift the accompaniment by the same amount")
    ap.add_argument("--protect", type=float, default=None)
    ap.add_argument("--clarity", type=float, default=0)
    ap.add_argument("--lead-gain", type=float, help="覆盖混音预设的主唱增益（dB）")
    ap.add_argument("--index-rate", type=float, default=None)
    ap.add_argument("--f0-method", default="rmvpe")
    ap.add_argument("--denoise", type=float, default=None,
                    help="0..1 noisereduce strength; pro 模式默认 0.4")
    ap.add_argument("--no-karaoke", action="store_true")
    ap.add_argument("--stems-dir", default=None,
                    help="reuse pre-separated stems: vocals.wav / instrumental.wav / Vocals.wav")
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--mix-profile", choices=["standard","close","bright","lowband-safe"], default=None)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--retries", type=int, default=2, help="每个阶段的失败重试次数（有限，防死循环）")
    ap.add_argument("--json", default=None, help="机器可读报告输出路径")
    ap.add_argument("--style", help="自然、可爱、少年、磁性或清亮，自动选音色和参数")
    ap.add_argument("--safe-lead", help="同歌、同调、同音色且已对齐的可信干声，用于异常回退")
    finish.add_options(ap)
    args = ap.parse_args()

    if selftest_exit(args, "pipeline.py"):
        return 0

    finish.configure(args, ap)
    resolve(args, trial=False)
    args.eq_flags = finish.mix_flags(args)
    args.mode = resolve_mode(args.mode)
    if args.mode == "lite" and not args.stems_dir and args.pitch % 12 != 0:
        print("提示: lite 模式片段较短，非八度 pitch 会移伴奏，属预期行为")

    denoise = args.denoise
    if denoise is None and args.mode == "pro":
        denoise = 0.4

    py = args.python
    out = Path(args.out_dir).resolve()
    work = out / "work"
    if not args.dry_run and out.exists() and any(out.iterdir()):
        raise SystemExit("--out-dir must be new or empty: %s" % out)
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)

    steps = []
    timing = {}

    # 0) normalize input to 44.1k stereo float wav
    song = work / "song.wav"
    steps.append([py, "-B", str(SCRIPTS_DIR / "audio_prepare.py"), "--in", args.input, "--out", str(song)])

    # 1) separation
    sep_dir = out / "sep"
    if args.stems_dir:
        stems_src = Path(args.stems_dir)
        inst_src = stems_src / "instrumental.wav"
        voc_src = stems_src / "vocals.wav"
    elif args.mode == "lite":
        steps.append([py, "-B", str(SCRIPTS_DIR / "separate_lite.py"), "--input", str(song),
                      "--out-dir", str(sep_dir), "--python", py, "--device", "cpu"])
        inst_src = sep_dir / "htdemucs" / "song" / "no_vocals.wav"
        voc_src = sep_dir / "htdemucs" / "song" / "vocals.wav"
    else:
        steps.append([py, "-B", str(SCRIPTS_DIR / "separate.py"), "vocals",
                      "--input", str(song), "--out-dir", str(sep_dir), "--python", py])
        inst_src = sep_dir / "song" / "instrumental.wav"
        voc_src = sep_dir / "song" / "vocals.wav"

    if args.mode == "lite" or args.no_karaoke:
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
    if denoise and denoise > 0:
        steps.append([py, "-B", str(SCRIPTS_DIR / "denoise.py"), "--in", str(lead_src),
                      "--out", str(lead_prep), "--strength", str(denoise)])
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
                  "--source-vocal", str(lead_src), "--clarity", str(args.clarity),
                  "--inst", str(inst_src),
                  "--harm", str(harm_src) if harm_src else "silence",
                  "--out-dir", str(work / "mix")])

    lead = work / "mix" / "lead.wav"
    guard = out / "vocal_guard"
    steps.append([py, "-B", str(SCRIPTS_DIR / "vocal_guard.py"),
                  "--lead", str(lead), "--out-dir", str(guard),
                  *(["--safe-lead", args.safe_lead] if args.safe_lead else [])])
    if args.safe_lead:
        lead = guard / "lead.wav"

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

    if args.finish:
        folder = out / "finish"
        steps.append(finish.prepare_command(args, folder, lead_src, lead, inst_final, args.pitch))
        lead, inst_final = folder / "lead.wav", folder / "inst.wav"

    # 6) mix + master
    master = out / "master.wav"
    steps.append([py, "-B", str(SCRIPTS_DIR / "mix_master.py"), "--profile", args.mix_profile, *args.eq_flags,
                  *(["--p", f"lead.gain_db={args.lead_gain}"] if args.lead_gain is not None else []),
                  "--out", str(master), "--target", str(args.target_lufs),
                  "--set", "inst=" + str(inst_final),
                  "--set", "lead=" + str(lead),
                  "--set", "harm=" + str(harm_final)])

    # 7) verification
    vjson = out / "master.verify.json"
    steps.append([py, "-B", str(SCRIPTS_DIR / "verify_mix.py"), str(master),
                  "--target-lufs", str(args.target_lufs), "--json", str(vjson)])

    for cmd in steps:
        timing[str(cmd[2] if len(cmd) > 2 else cmd[1])] = run(cmd, args.dry_run, args.retries)

    report = {"skill_version": "3.3.0", "dry_run": args.dry_run, "out_dir": str(out),
              "mode": args.mode, "style": args.style, "voice": args.voice, "finish_plan": args.finish_plan, "eq_flags": args.eq_flags,
              "params": {k: getattr(args, k) for k in
                         ("pitch", "protect", "index_rate", "f0_method", "denoise", "target_lufs", "mix_profile", "clarity", "lead_gain")},
              "stages": list(timing.keys()),
              "stage_seconds": {k: round(v, 2) for k, v in timing.items()}}
    if not args.dry_run:
        report["vocal_guard"] = json.loads((guard / "guard.json").read_text(encoding="utf8"))
    if vjson.exists():
        verify = json.loads(vjson.read_text(encoding="utf-8"))
        report["master"] = str(master)
        report["verification"] = {
            "seconds": verify["target"]["seconds"],
            "lufs": verify["target"]["lufs"],
            "true_peak_db": verify["target"]["true_peak_db"],
            "crest_db": verify["target"]["crest_db"],
            "stereo_corr": verify["target"]["stereo_corr"],
            "checks": {c["item"]: c["pass"] for c in verify["checks"]},
        }
    if (rvc_dir / "cover_result.json").exists():
        rec = json.loads((rvc_dir / "cover_result.json").read_text(encoding="utf-8"))
        report["conversion"] = {"model_sha256": rec.get("model_sha256"),
                                "index_sha256": rec.get("index_sha256"),
                                "input_sha256": rec.get("input_sha256")}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nDone. Master: %s" % master)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
