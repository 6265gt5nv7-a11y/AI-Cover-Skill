#!/usr/bin/env python3
"""Environment and dependency doctor for AI-Cover-Skill.

Checks: OS / architecture, Python version, GPU (nvidia-smi or torch), the three
dependency groups (core / separation / rvc), bundled third-party code, ffmpeg,
and every model file listed in models/manifest.json.

Exit codes: 0 = everything needed for the checked scope is present,
            1 = warnings (optional items missing),
            2 = a required model or dependency is missing.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import models_dir, manifest, PKG_ROOT, MSST_DIR, APPLIO_DIR  # noqa: E402

GROUPS = {
    "core": {
        "needed_by": "混音、母带、验收、移调",
        "modules": ["numpy", "scipy", "soundfile", "pyloudnorm", "pedalboard"],
    },
    "separation": {
        "needed_by": "人声/伴奏与主唱/和声分离（MSST）",
        "modules": ["torch", "torchaudio", "librosa", "omegaconf", "ml_collections",
                    "beartype", "rotary_embedding_torch", "einops"],
    },
    "rvc": {
        "needed_by": "音色换声（Applio RVC v2）",
        "modules": ["torch", "faiss", "torchcrepe", "torchfcpe", "transformers", "soxr", "click"],
    },
}


def has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def gpu_info() -> dict:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
                              "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=15)
        if out.returncode == 0 and out.stdout.strip():
            return {"kind": "nvidia", "details": out.stdout.strip().splitlines()[0]}
    except Exception:  # noqa: BLE001
        pass
    if has_module("torch"):
        try:
            import torch
            if torch.cuda.is_available():
                return {"kind": "torch", "details": "cuda available: %s" % torch.cuda.get_device_name(0)}
        except Exception:  # noqa: BLE001
            pass
    return {"kind": "none", "details": "no NVIDIA GPU detected"}


def check_models() -> dict:
    mdir = models_dir()
    results = {}
    for entry in manifest().get("models", []):
        ok = True
        detail = []
        for f in entry["files"]:
            p = Path(mdir) / f["path"]
            if p.is_file():
                size_ok = p.stat().st_size == f["size_bytes"]
                detail.append({"file": f["path"], "present": True, "size_ok": size_ok})
                ok = ok and size_ok
            else:
                detail.append({"file": f["path"], "present": False})
                ok = False
        results[entry["id"]] = {"ok": ok, "required_by": entry.get("required_by", ""),
                                "optional": bool(entry.get("optional")),
                                "files": detail, "license": entry.get("license", "")}
    return results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None, help="write report to this file")
    ap.add_argument("--scope", default="all", choices=["core", "separation", "rvc", "all"],
                    help="which dependency groups count as required")
    args = ap.parse_args()

    report = {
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
        "dependency_groups": {},
        "models": check_models(),
    }

    required_missing = []
    warnings = []
    for group, spec in GROUPS.items():
        missing = [m for m in spec["modules"] if not has_module(m)]
        report["dependency_groups"][group] = {"needed_by": spec["needed_by"], "missing": missing}
        if group in (args.scope, "all") and group != "all":
            pass
        if args.scope in ("all", group) and missing:
            if group == "core" and args.scope == "all":
                warnings.append("core missing: %s" % missing)
            elif args.scope != "all":
                required_missing.append("%s (%s): %s" % (group, spec["needed_by"], missing))
    if args.scope == "all":
        for g in ("core", "separation", "rvc"):
            if report["dependency_groups"][g]["missing"]:
                warnings.append("%s missing: %s" % (g, report["dependency_groups"][g]["missing"]))
    for mid, m in report["models"].items():
        if not m["ok"]:
            if m.get("optional"):
                warnings.append("optional model %s missing (%s)" % (mid, m["required_by"]))
            else:
                required_missing.append("model %s (%s)" % (mid, m["required_by"]))

    print("== AI-Cover-Skill doctor ==")
    print("OS: %s %s | Python %s%s" % (report["os"], report["arch"], report["python"],
                                       " (>=3.9 OK)" if report["python_ok"] else " (need >=3.9)"))
    print("GPU: %s" % report["gpu"]["details"])
    print("ffmpeg: %s" % (report["ffmpeg"] or "not found (optional)"))
    print("bundled: MSST=%s Applio=%s" % (report["bundled"]["msst_inference"],
                                          report["bundled"]["applio_core"]))
    print("models dir: %s" % report["models_dir"])
    for group, g in report["dependency_groups"].items():
        print("[%s] %s -> %s" % (group, g["needed_by"],
                                 "OK" if not g["missing"] else "missing: " + ", ".join(g["missing"])))
    print("-- models --")
    for mid, m in report["models"].items():
        present = sum(1 for f in m["files"] if f["present"])
        print("[%s] %d/%d files | %s" % (mid, present, len(m["files"]),
                                         "OK" if m["ok"] else "MISSING"))
    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
        print("report written to %s" % args.json)

    if required_missing:
        print("\nREQUIRED MISSING:")
        for line in required_missing:
            print(" - " + line)
        return 2
    if warnings:
        print("\nWARNINGS (run scripts/install.py to fix):")
        for line in warnings:
            print(" - " + line)
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
