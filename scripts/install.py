#!/usr/bin/env python3
"""Guided installer for AI-Cover-Skill v2.

Subcommands:
  doctor                  run environment checks (delegates to doctor.py)
  deps       install dependency groups into an isolated venv (default: .venv/)
  models     download only the models the selected mode needs (SHA-256 gated)
  wheels     snapshot wheels for offline transfer (incl. torch for a platform)
  offline-install   install from a wheel snapshot without network
  check-network       probe domestic mirrors and model hosts
  guide      print the manual model import guide

Modes (see docs/MODES.md for sizes and measured times):
  lite       CPU; short clips; demucs separation; no big MSST downloads
  standard   GPU recommended; kim + karaoke separation; full songs
  pro        standard + optional denoise and trial workflow extras

Examples:
  python install.py deps --mode lite
  python install.py deps --mode standard
  python install.py models --mode standard --voice feiyu --prefer-mirror
  python install.py check-network
  python install.py wheels --group all --torch cu128 --platform win_amd64 --python-version 311 --out wheels
  python install.py offline-install --wheels wheels
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import PKG_ROOT, models_dir, manifest  # noqa: E402

FETCH = Path(__file__).resolve().parent / "fetch.py"
VENV_DIR = PKG_ROOT / ".venv"

TORCH = {
    "cu128": {
        "version": "2.11.0+cu128",
        "index": "https://download.pytorch.org/whl/cu128",
        "mirror": "https://mirrors.aliyun.com/pytorch-wheels/cu128",  # 国内实测可用
    }
}

PIP_MIRRORS = {
    "aliyun": "https://mirrors.aliyun.com/pypi/simple/",
    "tsinghua": "https://pypi.tuna.tsinghua.edu.cn/simple/",
    "official": "https://pypi.org/simple/",
}

MODES = {
    "lite": {
        "label": "Lite：CPU / 短片段(≤90s) / 不下载分离大模型",
        "torch": "cpu",
        "groups": ["core", "rvc", "lite"],
        "models": ["applio-contentvec", "applio-rmvpe"],
        "download": "contentvec 361MB + rmvpe 173MB + 所选音色 ~100MB ≈ 0.65GB（分离权重 demucs ~80MB 由程序自动获取）",
    },
    "standard": {
        "label": "Standard：推荐 GPU / 整曲 / kim+karaoke 两级分离",
        "torch": "cu128",
        "groups": ["core", "separation", "rvc"],
        "models": ["msst-vocals", "msst-karaoke", "applio-contentvec", "applio-rmvpe"],
        "download": "kim 871MB + karaoke 195MB + contentvec 361MB + rmvpe 173MB + 所选音色 ≈ 1.7GB",
    },
    "pro": {
        "label": "Pro：Standard + 降噪/共振峰微调 + 多音色试听工作流",
        "torch": "cu128",
        "groups": ["core", "separation", "rvc", "optional"],
        "models": ["msst-vocals", "msst-karaoke", "applio-contentvec", "applio-rmvpe"],
        "download": "同 Standard ≈ 1.7GB",
    },
}


def log(cmd: list) -> None:
    print("$ " + " ".join(str(c) for c in cmd))


def run(cmd: list) -> None:
    log(cmd)
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit("command failed (exit %d): %s" % (r.returncode, cmd[0]))


def venv_python(create: bool = True) -> str:
    if os.name == "nt":
        py = str(VENV_DIR / "Scripts" / "python.exe")
    else:
        py = str(VENV_DIR / "bin" / "python")
    if not os.path.exists(py):
        if not create:
            raise SystemExit("venv not found: %s (run: python install.py deps --mode ...)" % VENV_DIR)
        uv = shutil.which("uv")
        if uv:
            subprocess.run([uv, "venv", "--seed", "--python", "3.11", str(VENV_DIR)], check=True)
        else:
            subprocess.run([sys.executable, "-m", "venv", str(VENV_DIR)], check=True)
        print("venv created at %s" % VENV_DIR)
    return py


def pip_of(args) -> list:
    """pip base command using the venv interpreter; TLS verification kept ON."""
    py = venv_python()
    pip = [py, "-m", "pip", "install"]
    idx = args.pip_mirror or PIP_MIRRORS["aliyun"]
    pip += ["--index-url", idx]
    if getattr(args, "insecure", False):
        pip += ["--trusted-host", idx.split("//")[1].split("/")[0]]
    return pip


def cmd_doctor(args) -> int:
    run([sys.executable, "-B", str(Path(__file__).parent / "doctor.py"),
         "--json", str(PKG_ROOT / "doctor_report.json")])
    return 0


def _groups_of(mode: str) -> list:
    return MODES[mode]["groups"]


def _torch_of(mode: str) -> str:
    return MODES[mode]["torch"]


def install_torch(pip: list, kind: str, args) -> None:
    if kind == "cpu":
        run(pip + ["torch", "torchaudio"])
        return
    spec = TORCH["cu128"]
    idx = args.torch_mirror or spec["mirror"]  # 国内默认走阿里镜像
    run(pip + ["--index-url", idx,
               "torch==" + spec["version"],
               "torchaudio==" + spec["version"]])


def cmd_deps(args) -> int:
    mode = args.mode
    groups = _groups_of(mode)
    torch_kind = args.torch or _torch_of(mode)
    pip = pip_of(args)
    print("模式: %s（%s）torch=%s" % (mode, MODES[mode]["label"], torch_kind))
    if args.use_locks:
        print("使用锁文件 locks/ 安装（可复现版本）")
    install_torch(pip, torch_kind, args)
    for g in groups:
        if args.use_locks and (PKG_ROOT / "locks" / ("requirements-lock-%s.txt" % g)).is_file():
            req = PKG_ROOT / "locks" / ("requirements-lock-%s.txt" % g)
        else:
            req = PKG_ROOT / ("requirements-%s.txt" % g)
        run(pip + ["-r", str(req)])
    py = venv_python(create=False)
    print("依赖安装完成。复查：%s -B scripts/doctor.py" % py)
    return 0


def sha256_file(path: Path) -> str:
    import hashlib
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def model_ok(dst: Path, f: dict) -> bool:
    """Only treat a file as good when BOTH size and SHA-256 match."""
    if not dst.is_file() or dst.stat().st_size != f["size_bytes"]:
        return False
    if f.get("sha256"):
        return sha256_file(dst) == f["sha256"].lower()
    return True


def ordered_urls(f: dict, args) -> list:
    urls = [s["url"] for s in f.get("sources", [])]
    if args.prefer_mirror:
        # 调整顺序：镜像在前、原始地址在后，而不是替换原始地址
        mirror = args.mirror or "https://hf-mirror.com"
        mirrored = [u.replace("https://huggingface.co/", mirror.rstrip("/") + "/") for u in urls]
        urls = mirrored + urls
    seen, ordered = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            ordered.append(u)
    return ordered


def select_models(args) -> list:
    if args.ids and args.ids != "auto":
        ids = [x.strip() for x in args.ids.split(",")]
    else:
        mode = args.mode or "standard"
        ids = list(MODES[mode]["models"])
        if args.voice:
            v = ("voice-" + args.voice) if not args.voice.startswith("voice-") else args.voice
            if v not in ids:
                ids.append(v)
    return [e for e in manifest().get("models", []) if e["id"] in ids]


def cmd_models(args) -> int:
    mdir = models_dir()
    ok = True
    entries = select_models(args)
    if not entries:
        print("没有选中任何模型（--ids=%s）。可用: %s" % (args.ids, ", ".join(
            e["id"] for e in manifest().get("models", []))))
        return 2
    for entry in entries:
        for f in entry["files"]:
            dst = Path(mdir) / f["path"]
            if model_ok(dst, f) and not args.force:
                print("ok   %s (present, SHA-256 verified)" % f["path"])
                continue
            if dst.is_file() and not model_ok(dst, f):
                print("corrupt %s — removing and re-downloading" % f["path"])
                dst.unlink(missing_ok=True)
                chunks = Path(str(dst) + ".chunks")
                if chunks.is_dir():
                    shutil.rmtree(chunks)
            urls = ordered_urls(f, args)
            if not urls:
                print("skip %s (no download source, import manually)" % f["path"])
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            cmd = [sys.executable, "-B", str(FETCH), "--out", str(dst)]
            for u in urls:
                cmd += ["--url", u]
            if f.get("sha256"):
                cmd += ["--sha256", f["sha256"]]
            if args.dry_run:
                log(cmd)
                continue
            try:
                run(cmd)
            except SystemExit:
                ok = False
                print("FAILED %s — manual import guide:\n%s" % (f["path"], manual_guide(f)))
    if args.dry_run:
        print("(dry-run：以上为将要执行的下载命令)")
    return 0 if ok else 2


def cmd_wheels(args) -> int:
    groups = _groups_of(args.mode) if args.mode else (["core", "separation", "rvc"] if args.group == "all" else [args.group])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.torch == "cu128":
        spec = TORCH["cu128"]
        cmd = [sys.executable, "-m", "pip", "download", "-d", str(out),
               "--index-url", args.torch_mirror or spec["mirror"],
               "torch==" + spec["version"], "torchaudio==" + spec["version"]]
        if args.platform:
            cmd += ["--platform", args.platform, "--python-version", args.python_version,
                    "--implementation", "cp", "--only-binary", ":all:"]
        run(cmd)
    elif args.torch == "cpu":
        cmd = [sys.executable, "-m", "pip", "download", "-d", str(out)]
        if args.platform:
            cmd += ["--platform", args.platform, "--python-version", args.python_version,
                    "--implementation", "cp", "--only-binary", ":all:"]
        cmd += ["torch", "torchaudio"]
        run(cmd)
    for g in groups:
        cmd = [sys.executable, "-m", "pip", "download", "-d", str(out)]
        if args.platform:
            cmd += ["--platform", args.platform, "--python-version", args.python_version,
                    "--implementation", "cp", "--only-binary", ":all:"]
        cmd += ["-r", str(PKG_ROOT / ("requirements-%s.txt" % g))]
        run(cmd)
    print("wheel 快照: %s\n离线安装: python install.py offline-install --wheels %s" % (out, out))
    return 0


def cmd_offline_install(args) -> int:
    wdir = Path(args.wheels)
    if not wdir.is_dir():
        raise SystemExit("wheels dir not found: %s" % wdir)
    py = venv_python()
    groups = _groups_of(args.mode)
    run([py, "-m", "pip", "install", "--no-index", "--find-links", str(wdir),
         "torch", "torchaudio"])
    for g in groups:
        run([py, "-m", "pip", "install", "--no-index", "--find-links", str(wdir),
             "-r", str(PKG_ROOT / ("requirements-%s.txt" % g))])
    print("离线安装完成（venv: %s）" % py)
    return 0


def probe(url: str, timeout: float = 8.0) -> tuple[int, float]:
    import time
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ai-cover-skill/2"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, round(time.time() - t0, 2)
    except urllib.error.HTTPError as e:
        return e.code, round(time.time() - t0, 2)
    except Exception as e:  # noqa: BLE001
        return 0, round(time.time() - t0, 2)


def cmd_check_network(args) -> int:
    targets = {
        "pip-aliyun": PIP_MIRRORS["aliyun"],
        "pip-tsinghua": PIP_MIRRORS["tsinghua"],
        "torch-aliyun": TORCH["cu128"]["mirror"],
        "torch-official": TORCH["cu128"]["index"],
        "hf-mirror": "https://hf-mirror.com/",
        "huggingface": "https://huggingface.co/",
        "modelscope": "https://modelscope.cn/",
    }
    rows = {}
    print("== 网络连通性检测（不把镜像可用性视为理所当然）==")
    for name, url in targets.items():
        code, secs = probe(url)
        rows[name] = {"url": url, "http_code": code, "seconds": secs,
                      "reachable": code in (200, 301, 302, 403, 404)}
        print("  %-15s %s -> HTTP %s (%.2fs) %s" % (
            name, url, code or "ERR", secs, "OK" if rows[name]["reachable"] else "UNREACHABLE"))
    if args.json:
        Path(args.json).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    reachable_any_pip = any(rows[n]["reachable"] for n in ("pip-aliyun", "pip-tsinghua"))
    print("结论: pip 可用=%s | 模型镜像可用=%s" % (
        reachable_any_pip, rows["hf-mirror"]["reachable"] or rows["modelscope"]["reachable"]))
    return 0


def manual_guide(f: dict) -> str:
    lines = ["  1. 在任意能联网的设备打开下面任一链接下载该文件："]
    for s in f.get("sources", []):
        lines.append("     - %s" % s["url"])
    lines.append("  2. 把文件放到: models/assets/%s" % f["path"])
    lines.append("  3. 期望大小 %s 字节；SHA-256 %s（doctor.py --hash 可全量校验）"
                 % (f["size_bytes"], f.get("sha256")))
    return "\n".join(lines)


def cmd_guide(args) -> int:
    print("== 模型手动导入指南 ==")
    for entry in manifest().get("models", []):
        for f in entry["files"]:
            print("### %s" % f["path"])
            print(manual_guide(f))
            print()
    print("huggingface.co 打不开时：把 URL 里的 huggingface.co 换成 hf-mirror.com（路径不变）。")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("doctor")
    p.set_defaults(fn=cmd_doctor)

    p = sub.add_parser("deps")
    p.add_argument("--mode", default="standard", choices=list(MODES))
    p.add_argument("--torch", default=None, choices=["cu128", "cpu"], help="覆盖模式默认的 torch 后端")
    p.add_argument("--pip-mirror", default=PIP_MIRRORS["aliyun"])
    p.add_argument("--torch-mirror", default=TORCH["cu128"]["mirror"],
                   help="cu128 wheel 镜像，默认阿里云")
    p.add_argument("--use-locks", action="store_true", help="优先使用 locks/ 下的锁定版本")
    p.add_argument("--insecure", action="store_true",
                   help="跳过镜像 TLS 校验（仅内网自建源且确有必要时使用）")
    p.set_defaults(fn=cmd_deps)

    p = sub.add_parser("models")
    p.add_argument("--mode", default="standard", choices=list(MODES))
    p.add_argument("--ids", default=None, help="逗号分隔；缺省按 --mode 只下必要模型")
    p.add_argument("--voice", default=None, help="追加下载某个音色，如 feiyu / mutsumi")
    p.add_argument("--prefer-mirror", action="store_true", help="hf-mirror 镜像优先，官方源兜底")
    p.add_argument("--mirror", default="https://hf-mirror.com")
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_models)

    p = sub.add_parser("wheels")
    p.add_argument("--mode", default=None, choices=list(MODES))
    p.add_argument("--group", default="all", choices=["core", "separation", "rvc", "lite", "optional", "all"])
    p.add_argument("--torch", default="none", choices=["cu128", "cpu", "none"])
    p.add_argument("--torch-mirror", default=TORCH["cu128"]["mirror"])
    p.add_argument("--platform", default=None, help="如 win_amd64 / manylinux2014_x86_64")
    p.add_argument("--python-version", default="311")
    p.add_argument("--out", default=str(PKG_ROOT / "wheels"))
    p.set_defaults(fn=cmd_wheels)

    p = sub.add_parser("offline-install")
    p.add_argument("--wheels", required=True)
    p.add_argument("--mode", default="standard", choices=list(MODES))
    p.set_defaults(fn=cmd_offline_install)

    p = sub.add_parser("check-network")
    p.add_argument("--json", default=None)
    p.set_defaults(fn=cmd_check_network)

    p = sub.add_parser("guide")
    p.set_defaults(fn=cmd_guide)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
