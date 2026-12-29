#!/usr/bin/env python3
"""Multi-voice trial previews: render 15-30 s clips per candidate for A/B listening.

The host agent loops: trial -> user listens -> adjust pitch/params -> trial again,
then runs pipeline.py for the full song once satisfied.

Usage:
    python trial.py --input song.wav --start 60 --duration 20 \
        --voices feiyu,mutsumi --pitch 7 --out-dir trials/run1
    python trial.py --input song.wav --start 60 --duration 20 \
        --voices feiyu,mutsumi --pitch 7,12 --out-dir trials/run2 --mode lite

Pre-separated stems can be reused with --stems-dir (skips separation entirely).
Output: <out>/<voice>_p<pitch>/preview.wav + trial_report.json
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finish
from denoise import PRO_STRENGTH, lead_command
from voice_presets import resolve
from _paths import SCRIPTS_DIR, resolve_mode, selftest_exit  # noqa: E402

SR = 44100


def run(cmd: list, retries: int) -> int:
    for attempt in range(retries + 1):
        print("  $ " + " ".join(str(c) for c in cmd))
        r = subprocess.run(cmd)
        if r.returncode == 0:
            return 0
        print("  (attempt %d failed, exit %d)" % (attempt + 1, r.returncode))
        if attempt < retries:
            time.sleep(4 * (attempt + 1))
    return r.returncode


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--start", type=float, default=0.0, help="片段起点（秒）")
    ap.add_argument("--duration", type=float, default=20.0, help="15-30 秒")
    ap.add_argument("--voices", default=None, help="逗号分隔的音色 id")
    ap.add_argument("--pitch", default=None, help="逗号分隔，如 7 或 7,12")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="auto", choices=["auto", "lite", "standard", "pro"])
    ap.add_argument("--protect", type=float, default=None)
    ap.add_argument("--index-rate", type=float, default=None)
    ap.add_argument("--stems-dir", default=None)
    ap.add_argument("--clarity", type=float, default=0)
    ap.add_argument("--lead-gain", type=float, help="覆盖混音预设的主唱增益（dB）")
    ap.add_argument("--mix-profile", choices=["standard","close","bright","lowband-safe"], default=None)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--json", default=None, help="把报告写入该路径（JSON）")
    ap.add_argument("--style", help="自然、可爱、少年、磁性或清亮，自动选音色和参数")
    ap.add_argument("--safe-lead", help="同歌、同调、同音色且已对齐的可信干声，用于异常回退")
    finish.add_options(ap)
    args = ap.parse_args()

    if selftest_exit(args, "trial.py"):
        return 0
    finish.configure(args, ap)
    resolve(args, trial=True)
    args.eq_flags = finish.mix_flags(args)
    args.mode = resolve_mode(args.mode)

    if args.safe_lead and ("," in args.voices or "," in args.pitch):
        ap.error("每条参考干声仅对应一个音色和音高")
    if not 15 <= args.duration <= 30:
        raise SystemExit("--duration 需在 15-30 秒之间")
    py = args.python
    out = Path(args.out_dir).resolve()
    if out.exists() and any(out.iterdir()):
        raise SystemExit("--out-dir 必须为空或不存在: %s" % out)
    out.mkdir(parents=True)
    work = out / "work"
    work.mkdir()

    # 1) normalize + slice
    song = work / "clip.wav"
    def prepare(source, target):
        if run([py, "-B", str(SCRIPTS_DIR / "audio_prepare.py"), "--in", str(source),
                "--out", str(target), "--start", str(args.start), "--duration", str(args.duration)], args.retries):
            raise SystemExit("audio_prepare failed")

    # Pro always isolates the lead, even if accompaniment softening is off.
    separate_lead = args.mode == "pro" or (args.mode == "standard" and args.finish)
    harm = "silence"
    # 2) separation (once), unless stems are provided
    if args.stems_dir:
        stems = Path(args.stems_dir)
        voc, inst = work / "vocals.wav", work / "instrumental.wav"
        source = stems / voc.name
        if separate_lead:
            if (stems / "Vocals.wav").exists():
                source = stems / "Vocals.wav"
            if (stems / "vocals_inst.wav").exists():
                harm = work / "harm.wav"
                prepare(stems / "vocals_inst.wav", harm)
        prepare(source, voc)
        prepare(stems / inst.name, inst)
    elif args.mode == "lite":
        prepare(args.input, song)
        sep_out = work / "sep"
        rc = run([py, "-B", str(SCRIPTS_DIR / "separate_lite.py"), "--input", str(song),
                  "--out-dir", str(sep_out), "--python", py, "--device", "cpu"], args.retries)
        if rc:
            raise SystemExit("lite separation failed")
        base = sep_out / "htdemucs" / "clip"
        voc, inst = base / "vocals.wav", base / "no_vocals.wav"
    else:
        prepare(args.input, song)
        sep_out = work / "sep"
        rc = run([py, "-B", str(SCRIPTS_DIR / "separate.py"), "vocals", "--input", str(song),
                  "--out-dir", str(sep_out), "--python", py], args.retries)
        if rc:
            raise SystemExit("separation failed")
        voc = sep_out / "clip" / "vocals.wav"
        inst = sep_out / "clip" / "instrumental.wav"

        if separate_lead:
            kara = sep_out / "kara"
            if run([py, "-B", str(SCRIPTS_DIR / "separate.py"), "karaoke", "--input",
                    str(voc), "--out-dir", str(kara), "--python", py], args.retries):
                raise SystemExit("karaoke separation failed")
            voc = kara / "vocals" / "Vocals.wav"
            harm = kara / "vocals" / "instrumental.wav"

    # Denoise once per clip. Retain the original lead for timing and finishing.
    rvc_input = voc
    strength = PRO_STRENGTH if args.mode == "pro" else None
    if strength is not None:
        rvc_input = work / "lead_prep.wav"
        if run(lead_command(py, voc, rvc_input, strength), args.retries):
            raise SystemExit("专业模式主唱降噪失败，请检查 noisereduce 和运行记录")

    # 3) per candidate
    pitches = [int(x) for x in args.pitch.split(",")]
    voices = [x.strip() for x in args.voices.split(",")]
    report = {"skill_version": "3.4.0", "mode": args.mode, "style": args.style, "voice": args.voices, "finish_plan": args.finish_plan, "eq_flags": args.eq_flags, "start": args.start, "duration": args.duration,
              "mix_profile": args.mix_profile, "clarity": args.clarity, "denoise": strength,
              "lead_gain": args.lead_gain, "candidates": []}
    for v in voices:
        for p in pitches:
            tag = "%s_p%+d" % (v, p)
            d = out / tag
            d.mkdir()
            rvc_dir = d / "rvc"
            rc = run([py, "-B", str(SCRIPTS_DIR / "rvc_convert.py"), "--input", str(rvc_input),
                      "--voice", v, "--output-dir", str(rvc_dir),
                      "--pitch", str(p), "--protect", str(args.protect),
                      "--index-rate", str(args.index_rate)], args.retries)
            if rc:
                report["candidates"].append({"voice": v, "pitch": p, "status": "convert_failed"})
                continue
            post_dir = d / "mix"
            rc = run([py, "-B", str(SCRIPTS_DIR / "audio_post.py"),
                      "--rvc", str(rvc_dir / "rvc_native.wav"),
                      "--source-vocal", str(voc), "--clarity", str(args.clarity),
                      "--inst", str(inst), "--harm", str(harm), "--out-dir", str(post_dir)],
                     args.retries)
            if rc:
                report["candidates"].append({"voice": v, "pitch": p, "status": "post_failed"})
                continue
            lead = post_dir / "lead.wav"
            guard = d / "vocal_guard"
            rc = run([py, "-B", str(SCRIPTS_DIR / "vocal_guard.py"),
                      "--lead", str(lead), "--out-dir", str(guard),
                      *(["--safe-lead", args.safe_lead] if args.safe_lead else [])], 0)
            if rc:
                report["candidates"].append({"voice": v, "pitch": p, "status": "guard_failed"})
                continue
            if args.safe_lead:
                lead = guard / "lead.wav"
            preview = d / "preview.wav"
            backing = post_dir
            if p % 12:
                backing = d / "shift"
                if run([py, "-B", str(SCRIPTS_DIR / "shift.py"), str(p),
                        "--inst-src", str(post_dir / "inst.wav"), "--harm-src", str(post_dir / "harm.wav"),
                        "--outdir", str(backing)], args.retries):
                    report["candidates"].append({"voice": v, "pitch": p, "status": "shift_failed"})
                    continue
            inst_final = backing / "inst.wav"
            if args.finish:
                folder = d / "finish"
                if run(finish.prepare_command(args, folder, voc, lead, inst_final, p), 0):
                    report["candidates"].append(dict(voice=v, pitch=p, status="finish_failed"))
                    continue
                lead, inst_final = folder / "lead.wav", folder / "inst.wav"
            rc = run([py, "-B", str(SCRIPTS_DIR / "mix_master.py"), "--profile", args.mix_profile, *args.eq_flags,
                      *(["--p", f"lead.gain_db={args.lead_gain}"] if args.lead_gain is not None else []),
                      "--out", str(preview),
                      "--set", "inst=" + str(inst_final),
                      "--set", "lead=" + str(lead),
                      "--set", "harm=" + str(backing / "harm.wav")], args.retries)
            status = "ok" if rc == 0 else "mix_failed"
            entry = {"voice": v, "pitch": p, "status": status,
                     "vocal_guard": json.loads((guard / "guard.json").read_text(encoding="utf8")),
                     "preview": str(preview) if preview.exists() else None}
            if (rvc_dir / "cover_result.json").exists():
                with open(rvc_dir / "cover_result.json", encoding="utf-8") as f:
                    rec = json.load(f)
                entry["model_sha256"] = rec.get("model_sha256")
            report["candidates"].append(entry)

    (out / "trial_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for c in report["candidates"]:
            print("%-18s %s -> %s" % ("%s_p%+d" % (c["voice"], c["pitch"]), c["status"], c.get("preview") or ""))
        print("报告: %s" % (out / "trial_report.json"))
    return 0 if all(c["status"] == "ok" for c in report["candidates"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
