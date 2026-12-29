#!/usr/bin/env python3
"""Guided installer for AI-Cover-Skill v2.2.

Subcommands:
  doctor                  run environment checks (delegates to doctor.py)
  deps       install dependency groups into an isolated venv (default: .venv/)
  models     download only the models the selected mode needs (SHA-256 gated)
  wheels     snapshot wheels for offline transfer (incl. pinned torch)
  offline-install   install from a wheel snapshot without network
  check-network       probe domestic mirrors and model hosts
  guide      print the manual model import guide

Modes (see docs/MODES.md for sizes and measured times):
  auto       lite without GPU, standard with GPU (default everywhere)
  lite       CPU; short clips; demucs separation
  standard   GPU recommended; kim + karaoke separation; full songs
  pro        standard + optional denoise

Version policy: dependencies install from locks/ (versions verified on a working
machine). torch combos are pinned separately for Windows CPU and NVIDIA CUDA.
TLS verification is ON; --insecure exists only for private mirrors.

Examples:
  python install.py deps --mode auto            # auto picks lite/standard by GPU
  python install.py models --mode lite --voice feiyu --prefer-mirror
  python install.py check-network
  python install.py wheels --mode lite --platform win_amd64 --python-version 311 --out wheels
  python install.py offline-install --wheels wheels --mode lite
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import (  # noqa: E402
    PKG_ROOT, models_dir, manifest, venv_python_path, resolve_mode, selftest_exit, physical_nvidia_gpu,
)

FETCH = Path(__file__).resolve().parent / "fetch.py"
VENV_DIR = PKG_ROOT / ".venv"

# ---- 经验证的镜像与版本组合（locks/torch-lock-*.txt 为唯一权威）------------
TORCH_LOCK_CU128 = PKG_ROOT / "locks" / "torch-lock-cu128.txt"
TORCH_LOCK_CPU = PKG_ROOT / "locks" / "torch-lock-cpu.txt"

PIP_MIRRORS = {
    "aliyun": "https://mirrors.aliyun.com/pypi/simple/",
    "tsinghua": "https://pypi.tuna.tsinghua.edu.cn/simple/",
    "official": "https://pypi.org/simple/",
}

CU128_INDEX = "https://mirrors.aliyun.com/pytorch-wheels/cu128"   # 首选源，缺少锁定版本时重试官方源
CU128_INDEX_FALLBACK = "https://download.pytorch.org/whl/cu128"
CPU_INDEX = "https://download.pytorch.org/whl/cpu"                # 备选（+cpu 后缀轮子）

MODES = {
    "lite": {
        "label": "Lite：CPU / 短片段(≤90s)",
        "torch": "cpu",
        "groups": ["core", "rvc", "lite"],
        "models": ["applio-contentvec", "applio-rmvpe", "demucs-htdemucs"],
    },
    "standard": {
        "label": "Standard：推荐 GPU / 整曲",
        "torch": "cu128",
        "groups": ["core", "separation", "rvc"],
        "models": ["msst-vocals", "msst-karaoke", "applio-contentvec", "applio-rmvpe"],
    },
    "pro": {
        "label": "Pro：Standard + 降噪微调",
        "torch": "cu128",
        "groups": ["core", "separation", "rvc", "optional"],
        "models": ["msst-vocals", "msst-karaoke", "applio-contentvec", "applio-rmvpe"],
    },
}


def log(cmd: list) -> None:
    print("$ " + " ".join(str(c) for c in cmd))


def run(cmd: list) -> None:
    log(cmd)
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit("command failed (exit %d): %s" % (r.returncode, cmd[0]))


def studio_dir(mode, slot):
    return PKG_ROOT / (".venv-studio-%s-%s" % (mode, slot))


def venv_python(create: bool = True, directory=VENV_DIR) -> str:
    py = venv_python_path(directory)
    if py:
        if create:
            ensure_pip(py)
        return py
    if not create:
        raise SystemExit("venv not found: %s (run: python install.py deps --mode ...)" % directory)
    uv = shutil.which("uv")
    created = False
    if uv:
        # 不用 --seed：uv 的 seed 包会去 pypi.org 下载（国内常不可达）。
        # 先尝试本机已有的 Python 3.11，再退回 uv 默认解释器；均不联网的最佳努力。
        for extra in (["--python", "3.11"], []):
            r = subprocess.run([uv, "venv"] + extra + [str(directory)])
            if r.returncode == 0 and venv_python_path(directory):
                created = True
                break
    if not created:
        subprocess.run([sys.executable, "-m", "venv", str(directory)], check=True)
    py = venv_python_path(directory)
    if not py:
        raise SystemExit("venv 创建失败: %s" % directory)
    ensure_pip(py)
    print("venv created at %s" % directory)
    return py


def ensure_pip(py):
    # 确保 venv 里有 pip（ensurepip 使用随 Python 附带的 wheel，不需要网络）
    r = subprocess.run([py, "-m", "pip", "--version"], capture_output=True)
    if r.returncode != 0:
        subprocess.run([py, "-m", "ensurepip", "--upgrade"], check=True)


def indexed_pip(cmd, packages, args, *, cuda=False, cpu_index=False):
    """Use one index per attempt. An explicit source never falls back elsewhere."""
    if cpu_index:
        sources = [CPU_INDEX]
    elif cuda:
        sources = [args.torch_mirror] if args.torch_mirror else [CU128_INDEX, CU128_INDEX_FALLBACK]
    else:
        sources = [args.pip_mirror] if args.pip_mirror else [PIP_MIRRORS["aliyun"], PIP_MIRRORS["official"]]
    for i, index in enumerate(sources):
        options = ["--index-url", index]
        if getattr(args, "insecure", False) and i == 0 and not cpu_index:
            options += ["--trusted-host", index.split("//")[1].split("/")[0]]
        try:
            run(cmd + options + packages)
            return
        except SystemExit:
            if i + 1 == len(sources):
                raise
            print("[retry-index] " + ("PyTorch" if cuda else "PyPI"), flush=True)


def parse_torch_lock(path: Path) -> list:
    """torch/torchaudio pins from a lock file: returns ['torch==x', 'torchaudio==y']."""
    pins = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("#") or not line:
            continue
        if line.startswith("torch==") or line.startswith("torchaudio=="):
            pins.append(line)
    if len(pins) != 2:
        raise SystemExit("torch lock 格式不正确: %s" % path)
    return pins


def cmd_doctor(args) -> int:
    run([sys.executable, "-B", str(Path(__file__).parent / "doctor.py"),
         "--json", str(PKG_ROOT / "doctor_report.json")])
    return 0


def _groups_of(mode: str) -> list:
    return MODES[mode]["groups"]


def install_torch(pip: list, kind: str, args) -> None:
    cuda = kind == "cu128"
    pins = parse_torch_lock(TORCH_LOCK_CU128 if cuda else TORCH_LOCK_CPU)
    indexed_pip(pip, pins, args, cuda=cuda, cpu_index=not cuda and args.torch_index == "cpu-index")


def cmd_deps(args) -> int:
    mode = resolve_mode(args.mode, phase="install")
    groups = _groups_of(mode)
    torch_kind = args.torch or MODES[mode]["torch"]
    directory = studio_dir(mode, args.studio_slot) if args.studio_slot else VENV_DIR
    py = venv_python(directory=directory)
    pip = [py, "-m", "pip", "install"]
    print("模式: %s（%s）torch=%s" % (mode, MODES[mode]["label"], torch_kind))
    if not args.no_locks:
        print("使用 locks/ 锁定版本（实测组合，见 VERIFICATION.md）")
    install_torch(pip, torch_kind, args)
    for g in groups:
        if args.no_locks:
            req = PKG_ROOT / ("requirements-%s.txt" % g)
        else:
            lock = PKG_ROOT / "locks" / ("requirements-lock-%s.txt" % g)
            req = lock if lock.is_file() else PKG_ROOT / ("requirements-%s.txt" % g)
        indexed_pip(pip, ["-r", str(req)], args)
    print("依赖安装完成。复查：%s -B scripts/doctor.py" % py)
    return 0


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def model_ok(dst: Path, f: dict) -> bool:
    if not dst.is_file() or dst.stat().st_size != f["size_bytes"]:
        return False
    if f.get("sha256"):
        return sha256_file(dst) == f["sha256"].lower()
    return True


def ordered_urls(f: dict, args) -> list:
    urls = [s["url"] for s in f.get("sources", [])]
    if args.prefer_mirror:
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
        mode = resolve_mode(args.mode, phase="install")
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
            if not args.dry_run and dst.is_file() and not model_ok(dst, f):
                print("corrupt %s — removing and re-downloading" % f["path"])
                dst.unlink(missing_ok=True)
                chunks = Path(str(dst) + ".chunks")
                if chunks.is_dir():
                    shutil.rmtree(chunks)
            urls = ordered_urls(f, args)
            if not urls:
                print("skip %s (no download source, import manually)" % f["path"])
                continue
            if not args.dry_run:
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
    mode = resolve_mode(args.mode, phase="install") if args.mode else None
    groups = _groups_of(mode) if mode else (["core", "separation", "rvc"] if args.group == "all" else [args.group])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    torch_kind = args.torch
    if torch_kind == "auto":
        torch_kind = MODES[mode]["torch"] if mode else ("cu128" if physical_nvidia_gpu() else "cpu")
    download = [sys.executable, "-m", "pip", "download", "-d", str(out)]
    platform_args = (["--platform", args.platform, "--python-version", args.python_version,
                      "--implementation", "cp", "--only-binary", ":all:"] if args.platform else [])
    pins_for_constraints = []
    if torch_kind in ("cu128", "cpu"):
        cuda = torch_kind == "cu128"
        pins_for_constraints = parse_torch_lock(TORCH_LOCK_CU128 if cuda else TORCH_LOCK_CPU)
        indexed_pip(download, pins_for_constraints + platform_args, args, cuda=cuda)
    constraints = None
    if pins_for_constraints:
        import tempfile
        fd, constraints = tempfile.mkstemp(suffix=".txt", prefix="torch-constraints-")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("\n".join(pins_for_constraints) + "\n")
    try:
        for g in groups:
            options = ["-c", constraints] if constraints else []
            req = PKG_ROOT / ("requirements-%s.txt" % g)
            indexed_pip(download, options + platform_args + ["-r", str(req)], args)
    finally:
        if constraints:
            try:
                os.unlink(constraints)
            except OSError:
                pass
    print("wheel 快照: %s\n离线安装: python install.py offline-install --wheels %s --mode %s" % (
        out, out, mode or args.group))
    return 0


def cmd_offline_install(args) -> int:
    wdir = Path(args.wheels)
    if not wdir.is_dir():
        raise SystemExit("wheels dir not found: %s" % wdir)
    mode = resolve_mode(args.mode, phase="install")
    py = venv_python()
    pins = (parse_torch_lock(TORCH_LOCK_CU128) if MODES[mode]["torch"] == "cu128"
            else parse_torch_lock(TORCH_LOCK_CPU))
    run([py, "-m", "pip", "install", "--no-index", "--find-links", str(wdir)] + pins)
    for g in _groups_of(mode):
        run([py, "-m", "pip", "install", "--no-index", "--find-links", str(wdir),
             "-r", str(PKG_ROOT / ("requirements-%s.txt" % g))])
    print("离线安装完成（venv: %s）" % py)
    return 0


def probe(url: str, timeout: float = 8.0) -> tuple[int, float]:
    import time
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ai-cover-skill/2.1"})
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
        "torch-cu128-aliyun": CU128_INDEX,
        "torch-cu128-official": CU128_INDEX_FALLBACK,
        "torch-cpu-official": CPU_INDEX,
        "hf-mirror": "https://hf-mirror.com/",
        "huggingface": "https://huggingface.co/",
        "modelscope": "https://modelscope.cn/",
        "demucs-official": "https://dl.fbaipublicfiles.com/",
    }
    rows = {}
    print("== 网络连通性检测（不把镜像可用性视为理所当然）==")
    for name, url in targets.items():
        code, secs = probe(url)
        rows[name] = {"url": url, "http_code": code, "seconds": secs,
                      "reachable": code in (200, 301, 302, 403, 404)}
        print("  %-16s %s -> HTTP %s (%.2fs) %s" % (
            name, url, code or "ERR", secs, "OK" if rows[name]["reachable"] else "UNREACHABLE"))
    if args.json:
        Path(args.json).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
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
    p.add_argument("--mode", default="auto", choices=["auto", "lite", "standard", "pro"])
    p.add_argument("--torch", default=None, choices=["cu128", "cpu"], help="覆盖模式默认后端")
    p.add_argument("--pip-mirror")
    p.add_argument("--torch-mirror")
    p.add_argument("--torch-index", default=None, choices=[None, "cpu-index"],
                   help="cpu-index = 官方 download.pytorch.org/whl/cpu（默认走 PyPI/阿里镜像）")
    p.add_argument("--no-locks", action="store_true", help="不使用锁定版本（不推荐）")
    p.add_argument("--insecure", action="store_true")
    p.add_argument("--studio-slot", choices=["a", "b"], help=argparse.SUPPRESS)
    p.set_defaults(fn=cmd_deps)

    p = sub.add_parser("models")
    p.add_argument("--mode", default="auto", choices=["auto", "lite", "standard", "pro"])
    p.add_argument("--ids", default=None, help="逗号分隔；缺省按 --mode 只下必要模型")
    p.add_argument("--voice", default=None)
    p.add_argument("--prefer-mirror", action="store_true")
    p.add_argument("--mirror", default="https://hf-mirror.com")
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_models)

    p = sub.add_parser("wheels")
    p.add_argument("--mode", default=None, choices=["auto", "lite", "standard", "pro"])
    p.add_argument("--group", default="all", choices=["core", "separation", "rvc", "lite", "optional", "all"])
    p.add_argument("--torch", default="auto", choices=["auto", "cu128", "cpu", "none"],
                   help="auto = 按模式/硬件选择（lite→cpu，standard/pro→cu128）")
    p.add_argument("--torch-mirror")
    p.add_argument("--pip-mirror")
    p.add_argument("--platform", default=None)
    p.add_argument("--python-version", default="311")
    p.add_argument("--out", default=str(PKG_ROOT / "wheels"))
    p.set_defaults(fn=cmd_wheels)

    p = sub.add_parser("offline-install")
    p.add_argument("--wheels", required=True)
    p.add_argument("--mode", default="auto", choices=["auto", "lite", "standard", "pro"])
    p.set_defaults(fn=cmd_offline_install)

    p = sub.add_parser("check-network")
    p.add_argument("--json", default=None)
    p.set_defaults(fn=cmd_check_network)

    p = sub.add_parser("guide")
    p.set_defaults(fn=cmd_guide)

    args = ap.parse_args()

    if selftest_exit(args, "install.py"):

        return 0
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())

