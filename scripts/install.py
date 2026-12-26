#!/usr/bin/env python3
"""Guided installer for AI-Cover-Skill.

Subcommands:
  doctor                       run environment checks (see doctor.py)
  deps    [--group core|sep|rvc|all] [--torch cu128|cpu|none] [--pip-mirror URL]
  models  [--ids a,b|all] [--prefer-mirror] [--force]
  wheels  [--group core|sep|rvc|all] [--out DIR]   (offline wheel snapshot)
  guide                       print the manual import guide

Examples:
  python install.py deps --group all --torch cu128 --pip-mirror https://mirrors.aliyun.com/pypi/simple/
  python install.py models --ids voice-feiyu,applio-rmvpe,applio-contentvec --prefer-mirror
  python install.py models --prefer-mirror --ids msst-vocals,msst-karaoke
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import PKG_ROOT, models_dir, manifest  # noqa: E402

FETCH = Path(__file__).resolve().parent / "fetch.py"

TORCH_CU128 = {
    "index": "https://download.pytorch.org/whl/cu128",
    "mirror": "https://mirrors.aliyun.com/pytorch-wheels/cu128",
    "version": "2.11.0+cu128",
}


def run(cmd: list[str]) -> None:
    print("$ " + " ".join(str(c) for c in cmd))
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit("command failed: %s" % cmd[0])


def cmd_doctor(args) -> int:
    run([sys.executable, "-B", str(Path(__file__).parent / "doctor.py"),
         "--json", str(PKG_ROOT / "doctor_report.json")])
    return 0


def cmd_deps(args) -> int:
    groups = ["core", "separation", "rvc"] if args.group == "all" else [args.group]
    pip = [sys.executable, "-m", "pip", "install"]
    if args.pip_mirror:
        pip += ["--index-url", args.pip_mirror, "--trusted-host",
                args.pip_mirror.split("//")[1].split("/")[0]]
    # torch first so the other pins can resolve against it
    if args.torch == "cu128":
        idx = args.torch_mirror or TORCH_CU128["index"]
        torch_pkg = "torch==" + TORCH_CU128["version"] + " torchaudio==" + TORCH_CU128["version"]
        run(pip + ["--index-url", idx, torch_pkg])
    elif args.torch == "cpu":
        run(pip + ["torch", "torchaudio"])
    for g in groups:
        req = PKG_ROOT / ("requirements-%s.txt" % g)
        run(pip + ["-r", str(req)])
    print("依赖安装完成。用 `python scripts/doctor.py` 复查。")
    return 0


def cmd_models(args) -> int:
    ids = None if args.ids == "all" else [x.strip() for x in args.ids.split(",")]
    mdir = models_dir()
    ok = True
    for entry in manifest().get("models", []):
        if ids and entry["id"] not in ids:
            continue
        for f in entry["files"]:
            dst = Path(mdir) / f["path"]
            if dst.is_file() and dst.stat().st_size == f["size_bytes"] and not args.force:
                print("ok   %s (already present)" % f["path"])
                continue
            urls = [s["url"] for s in f.get("sources", [])]
            if args.prefer_mirror:
                mirror = args.mirror or "https://hf-mirror.com"
                reordered = []
                for u in urls:
                    mirrored = u.replace("https://huggingface.co/", mirror.rstrip("/") + "/")
                    if mirrored not in reordered:
                        reordered.append(mirrored)
                urls = reordered
            if not urls:
                print("skip %s (no download source, import manually)" % f["path"])
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            cmd = [sys.executable, "-B", str(FETCH), "--out", str(dst)]
            for u in urls:
                cmd += ["--url", u]
            if f.get("sha256"):
                cmd += ["--sha256", f["sha256"]]
            try:
                run(cmd)
            except SystemExit:
                ok = False
                print("FAILED %s — manual import guide:\n%s" % (f["path"], manual_guide(f)))
    return 0 if ok else 2


def cmd_wheels(args) -> int:
    groups = ["core", "separation", "rvc"] if args.group == "all" else [args.group]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for g in groups:
        run([sys.executable, "-m", "pip", "download", "-d", str(out),
             "-r", str(PKG_ROOT / ("requirements-%s.txt" % g))])
    print("wheel 快照已放到 %s（拿到离线机器后：pip install --no-index --find-links %s -r requirements-core.txt）" % (out, out))
    return 0


def manual_guide(f: dict) -> str:
    lines = ["  1. 在任意能联网的机器打开下面任一链接下载该文件："]
    for s in f.get("sources", []):
        lines.append("     - %s" % s["url"])
    lines.append("  2. 把文件放到: models/assets/%s" % f["path"])
    lines.append("  3. 期望大小 %s 字节；SHA-256 %s（可用 doctor.py 复核）" % (f["size_bytes"], f.get("sha256")))
    return "\n".join(lines)


def cmd_guide(args) -> int:
    print("== 模型手动导入指南 ==")
    print("所有模型文件都放到 models/assets/ 下，路径见 models/manifest.json。\n")
    for entry in manifest().get("models", []):
        for f in entry["files"]:
            print("### %s" % f["path"])
            print(manual_guide(f))
            print()
    print("无法访问 huggingface.co 时：\n"
          " - 把 URL 里的 huggingface.co 换成 hf-mirror.com（国内镜像）\n"
          " - 或使用条目中提供的 ModelScope 链接\n"
          " - 或让任何一台能联网的机器运行 `python scripts/install.py models --ids ...` 后拷贝整个 models/assets 目录")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("doctor")
    p.set_defaults(fn=cmd_doctor)

    p = sub.add_parser("deps")
    p.add_argument("--group", default="all", choices=["core", "separation", "rvc", "all"])
    p.add_argument("--torch", default="cu128", choices=["cu128", "cpu", "none"])
    p.add_argument("--pip-mirror", default=None)
    p.add_argument("--torch-mirror", default=None,
                   help="torch wheel index mirror, e.g. https://mirrors.aliyun.com/pytorch-wheels/cu128")
    p.set_defaults(fn=cmd_deps)

    p = sub.add_parser("models")
    p.add_argument("--ids", default="all", help="comma list or 'all'")
    p.add_argument("--prefer-mirror", action="store_true",
                   help="try the hf-mirror.com mirror before huggingface.co")
    p.add_argument("--mirror", default=None, help="mirror host, default https://hf-mirror.com")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_models)

    p = sub.add_parser("wheels")
    p.add_argument("--group", default="core", choices=["core", "separation", "rvc", "all"])
    p.add_argument("--out", default=str(PKG_ROOT / "wheels"))
    p.set_defaults(fn=cmd_wheels)

    p = sub.add_parser("guide")
    p.set_defaults(fn=cmd_guide)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
