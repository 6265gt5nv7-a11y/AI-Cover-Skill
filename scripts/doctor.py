#!/usr/bin/env python3
"""Environment and dependency doctor for AI-Cover-Skill v2.

Checks: OS / architecture, Python version, GPU, dependency groups, bundled code,
ffmpeg, and every model file listed in models/manifest.json (size + optional
full SHA-256 with --hash).

Scopes map directly to tasks:
  core        mixing/mastering/verification/shift (no GPU, no models)
  separation  source separation (needs msst models)
  rvc         voice conversion (needs contentvec + rmvpe)
  lite        Lite mode: CPU short-clip cover (core + rvc + demucs)
  all         the full Standard pipeline

Exit codes: 0 = scope satisfied, 1 = optional items missing (warnings),
            2 = a required dependency or model is missing.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import (models_dir, manifest, MSST_DIR, APPLIO_DIR, venv_python_path,
                    selftest_exit, physical_nvidia_gpu, torch_cuda_available)  # noqa: E402

GROUPS = {
    "core": {
        "needed_by": "混音、母带、验收、移调",
        "modules": ["numpy", "scipy", "soundfile", "pyloudnorm", "pedalboard"],
    },
    "separation": {
        "needed_by": "人声/伴奏与主唱/和声分离（MSST，kim/karaoke）",
        "modules": ["torch", "torchaudio", "librosa", "omegaconf", "ml_collections",
                    "beartype", "rotary_embedding_torch", "einops"],
    },
    "rvc": {
        "needed_by": "音色换声（Applio RVC v2）",
        "modules": ["torch", "faiss", "torchcrepe", "torchfcpe", "transformers", "soxr", "click"],
    },
    "lite": {
        "needed_by": "Lite 模式轻量分离（demucs，CPU 短片段）",
        "modules": ["demucs"],
    },
    "optional": {
        "needed_by": "降噪/共振峰微调等 Pro 附加能力",
        "modules": ["noisereduce"],
    },
}

# 每个任务范围需要的依赖组（组内缺任一模块即视为该组缺失）
SCOPE_GROUPS = {
    "core": ["core"],
    "separation": ["separation"],
    "rvc": ["rvc"],
    "lite": ["core", "rvc", "lite"],
    "all": ["core", "separation", "rvc"],
}

# 每个任务范围必须就位的模型
SCOPE_MODELS = {
    "core": [],
    "separation": ["msst-vocals"],
    "rvc": ["applio-contentvec", "applio-rmvpe"],
    "lite": ["applio-contentvec", "applio-rmvpe", "demucs-htdemucs"],
    "all": ["msst-vocals", "applio-contentvec", "applio-rmvpe"],
}


def has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def gpu_info() -> dict:
    """Physical GPU (hardware) and CUDA availability (this interpreter) are separate."""
    physical = physical_nvidia_gpu()
    cuda = torch_cuda_available()
    details = "no NVIDIA GPU detected"
    kind = "none"
    if physical:
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
                                  "--format=csv,noheader"],
                                 capture_output=True, text=True, timeout=15)
            if out.returncode == 0 and out.stdout.strip():
                details = out.stdout.strip().splitlines()[0]
        except Exception:  # noqa: BLE001
            pass
        kind = "nvidia"
    if cuda:
        if has_module("torch"):
            try:
                import torch
                details = "cuda available: %s" % torch.cuda.get_device_name(0)
            except Exception:  # noqa: BLE001
                pass
        kind = "torch"
    return {"kind": kind, "details": details, "physical_nvidia": physical, "torch_cuda": cuda}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def check_models(verify_hash: bool) -> dict:
    mdir = models_dir()
    results = {}
    for entry in manifest().get("models", []):
        ok = True
        detail = []
        for f in entry["files"]:
            p = Path(mdir) / f["path"]
            if p.is_file():
                size_ok = p.stat().st_size == f["size_bytes"]
                hash_ok = None
                if verify_hash and f.get("sha256"):
                    hash_ok = sha256_file(p) == f["sha256"].lower()
                    ok = ok and hash_ok
                ok = ok and size_ok
                detail.append({"file": f["path"], "present": True,
                               "size_ok": size_ok, "hash_ok": hash_ok})
            else:
                detail.append({"file": f["path"], "present": False})
                ok = False
        results[entry["id"]] = {"ok": ok, "required_by": entry.get("required_by", ""),
                                "optional": bool(entry.get("optional")),
                                "files": detail, "license": entry.get("license", "")}
    return results


def recommend_mode(gpu: dict, models: dict) -> str:
    """Inference-phase suggestion: depends on THIS interpreter's CUDA availability."""
    if not gpu.get("torch_cuda"):
        return "lite"
    if not models.get("msst-karaoke", {}).get("ok"):
        return "lite"
    return "standard"


def install_backend(gpu: dict) -> str:
    """Install-phase suggestion: depends on the physical GPU (hardware)."""
    return "standard / cu128" if gpu.get("physical_nvidia") else "lite / cpu"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None, help="write report to this file")
    ap.add_argument("--scope", default="all", choices=list(SCOPE_GROUPS))
    ap.add_argument("--hash", action="store_true", help="对存在的模型做全量 SHA-256 校验（慢）")
    args = ap.parse_args()

    if selftest_exit(args, "doctor.py"):
        return 0
    report = {
        "skill_version": "3.1.2",
        "os": platform.system(),
        "arch": platform.machine(),
        "python": platform.python_version(),
        "python_ok": sys.version_info >= (3, 9),
        "gpu": gpu_info(),
        "ffmpeg": shutil.which("ffmpeg") or shutil.which("ffprobe") or "",
        "bundled": {
            "msst_inference": (MSST_DIR / "inference.py").is_file(),
            "applio_core": (APPLIO_DIR / "core.py").is_file(),
        },
        "models_dir": str(models_dir()),
        "scope": args.scope,
        "dependency_groups": {},
        "models": check_models(args.hash),
    }

    required_missing, warnings = [], []

    def group_missing(g: str) -> list:
        return [m for m in GROUPS[g]["modules"] if not has_module(m)]

    for g in GROUPS:
        missing = group_missing(g)
        report["dependency_groups"][g] = {"needed_by": GROUPS[g]["needed_by"], "missing": missing}

    for g in SCOPE_GROUPS[args.scope]:
        missing = report["dependency_groups"][g]["missing"]
        if missing:
            required_missing.append("依赖组 %s（%s）: %s" % (g, GROUPS[g]["needed_by"], ", ".join(missing)))
    for g in set(GROUPS) - set(SCOPE_GROUPS[args.scope]):
        missing = report["dependency_groups"][g]["missing"]
        if missing:
            warnings.append("未在本任务范围的依赖组 %s 缺失: %s" % (g, ", ".join(missing)))

    for mid, m in report["models"].items():
        if m["ok"]:
            continue
        in_scope = mid in SCOPE_MODELS[args.scope]
        if in_scope:
            required_missing.append("模型 %s（%s）" % (mid, m["required_by"]))
        elif m.get("optional"):
            warnings.append("可选模型 %s 未安装（%s）" % (mid, m["required_by"]))
        elif args.scope == "all":
            required_missing.append("模型 %s（%s）" % (mid, m["required_by"]))
        else:
            warnings.append("非本任务范围的模型 %s 未安装（%s）" % (mid, m["required_by"]))

    print("== AI-Cover-Skill v2 doctor ==")
    print("OS: %s %s | Python %s%s" % (report["os"], report["arch"], report["python"],
                                       " (>=3.9 OK)" if report["python_ok"] else " (need >=3.9)"))
    print("GPU: %s" % report["gpu"]["details"])
    print("物理 NVIDIA GPU: %s | 当前解释器 CUDA 可用: %s" % (
        report["gpu"]["physical_nvidia"], report["gpu"]["torch_cuda"]))
    print("ffmpeg: %s" % (report["ffmpeg"] or "not found (optional)"))
    print("bundled: MSST=%s Applio=%s" % (report["bundled"]["msst_inference"],
                                          report["bundled"]["applio_core"]))
    print("models dir: %s" % report["models_dir"])
    print("scope: %s" % args.scope)
    for g, info in report["dependency_groups"].items():
        print("[%s] %s -> %s" % (g, info["needed_by"],
                                 "OK" if not info["missing"] else "missing: " + ", ".join(info["missing"])))
    print("-- models --")
    for mid, m in report["models"].items():
        present = sum(1 for f in m["files"] if f["present"])
        print("[%s] %d/%d files | %s" % (mid, present, len(m["files"]),
                                         "OK" if m["ok"] else "MISSING"))
    print("建议模式（推理，基于当前解释器 CUDA）: %s" % recommend_mode(report["gpu"], report["models"]))
    print("安装后端建议（基于物理 GPU）: %s" % install_backend(report["gpu"]))
    vp = venv_python_path()
    if vp and os.path.abspath(sys.executable) != os.path.abspath(vp):
        print("提示: 包内 .venv 已存在，建议用它执行脚本:\n  %s" % vp)
    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("report written to %s" % args.json)

    if required_missing:
        print("\nREQUIRED MISSING:")
        for line in required_missing:
            print(" - " + line)
        return 2
    if warnings:
        print("\nWARNINGS:")
        for line in warnings:
            print(" - " + line)
        return 1
    print("\nAll checks passed (scope=%s)." % args.scope)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

