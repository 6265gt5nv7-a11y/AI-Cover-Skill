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
    ap.add_argument("--voices", required=True, help="逗号分隔的音色 id")
    ap.add_argument("--pitch", default="7", help="逗号分隔，如 7 或 7,12")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="auto", choices=["auto", "lite", "standard"])
    ap.add_argument("--protect", type=float, default=0.5)
    ap.add_argument("--index-rate", type=float, default=0.5)
    ap.add_argument("--stems-dir", default=None)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--json", default=None, help="把报告写入该路径（JSON）")
    args = ap.parse_args()

    if selftest_exit(args, "trial.py"):
        return 0
    args.mode = resolve_mode(args.mode)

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
    rc = run([py, "-B", str(SCRIPTS_DIR / "audio_prepare.py"), "--in", args.input, "--out", str(song)], args.retries)
    if rc:
        raise SystemExit("audio_prepare failed")

    # 2) separation (once), unless stems are provided
    if args.stems_dir:
        stems = Path(args.stems_dir)
        voc = stems / "vocals.wav"
        inst = stems / "instrumental.wav"
    elif args.mode == "lite":
        sep_out = work / "sep"
        rc = run([py, "-B", str(SCRIPTS_DIR / "separate_lite.py"), "--input", str(song),
                  "--out-dir", str(sep_out), "--python", py, "--device", "cpu"], args.retries)
        if rc:
            raise SystemExit("lite separation failed")
        base = sep_out / "htdemucs" / "clip"
        voc, inst = base / "vocals.wav", base / "no_vocals.wav"
    else:
        sep_out = work / "sep"
        rc = run([py, "-B", str(SCRIPTS_DIR / "separate.py"), "vocals", "--input", str(song),
                  "--out-dir", str(sep_out), "--python", py], args.retries)
        if rc:
            raise SystemExit("separation failed")
        voc = sep_out / "clip" / "vocals.wav"
        inst = sep_out / "clip" / "instrumental.wav"

    # 3) per candidate
    pitches = [int(x) for x in args.pitch.split(",")]
    voices = [x.strip() for x in args.voices.split(",")]
    report = {"mode": args.mode, "start": args.start, "duration": args.duration,
              "candidates": []}
    for v in voices:
        for p in pitches:
            tag = "%s_p%+d" % (v, p)
            d = out / tag
            d.mkdir()
            rvc_dir = d / "rvc"
            rc = run([py, "-B", str(SCRIPTS_DIR / "rvc_convert.py"), "--input", str(voc),
                      "--voice", v, "--output-dir", str(rvc_dir),
                      "--pitch", str(p), "--protect", str(args.protect),
                      "--index-rate", str(args.index_rate)], args.retries)
            if rc:
                report["candidates"].append({"voice": v, "pitch": p, "status": "convert_failed"})
                continue
            post_dir = d / "mix"
            rc = run([py, "-B", str(SCRIPTS_DIR / "audio_post.py"),
                      "--rvc", str(rvc_dir / "rvc_native.wav"),
                      "--inst", str(inst), "--harm", "silence", "--out-dir", str(post_dir)],
                     args.retries)
            if rc:
                report["candidates"].append({"voice": v, "pitch": p, "status": "post_failed"})
                continue
            preview = d / "preview.wav"
            rc = run([py, "-B", str(SCRIPTS_DIR / "mix_master.py"), "--profile", "standard",
                      "--out", str(preview),
                      "--set", "inst=" + str(post_dir / "inst.wav"),
                      "--set", "lead=" + str(post_dir / "lead.wav"),
                      "--set", "harm=" + str(post_dir / "harm.wav")], args.retries)
            status = "ok" if rc == 0 else "mix_failed"
            entry = {"voice": v, "pitch": p, "status": status,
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
