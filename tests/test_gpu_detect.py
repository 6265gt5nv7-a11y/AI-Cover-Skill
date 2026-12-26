#!/usr/bin/env python3
"""GPU detection semantics test v2.2.

Physical NVIDIA GPU presence and THIS interpreter's CUDA availability are
separate signals:
  * install phase  -> physical GPU decides CPU vs cu128 dependency set
  * inference phase -> torch.cuda.is_available() decides lite vs standard

On a machine with an NVIDIA GPU but CPU-only PyTorch (or a torch install without
CUDA), auto mode must resolve to lite for inference, while the install phase still
recommends the GPU backend.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG / "scripts"))


def main() -> int:
    import _paths
    physical = _paths.physical_nvidia_gpu()
    cuda = _paths.torch_cuda_available()
    infer_auto = _paths.resolve_mode("auto", phase="infer")
    install_auto = _paths.resolve_mode("auto", phase="install")
    print("physical_nvidia_gpu=%s torch_cuda_available=%s" % (physical, cuda))
    print("resolve_mode(auto, infer)=%s  resolve_mode(auto, install)=%s" % (infer_auto, install_auto))
    rc = 0

    # expectation matrix
    if not cuda:
        expect_infer = "lite"
    else:
        expect_infer = "standard"
    if physical:
        expect_install = "standard"
    else:
        expect_install = "lite"
    if infer_auto != expect_infer or install_auto != expect_install:
        print("[FAIL] mode resolution mismatch")
        rc = 1
    else:
        print("[ok] mode resolution matches current hardware/torch state")

    if physical and not cuda:
        print("[ok] GPU present but CUDA unavailable (CPU torch or no GPU wheels): "
              "install suggests GPU backend, inference stays lite")

    # pipeline dry-run must follow the inference-phase decision
    out = PKG / "tests" / ".gpu_detect"
    if out.exists():
        shutil.rmtree(out)
    r = subprocess.run([sys.executable, "-B", str(PKG / "scripts" / "pipeline.py"),
                        "--input", "x.wav", "--out-dir", str(out), "--voice", "feiyu",
                        "--pitch", "0", "--mode", "auto", "--dry-run"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("[FAIL] pipeline dry-run failed:", r.stderr[-400:])
        rc = 1
    else:
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
        stages = {Path(s).name for s in report.get("stages", [])}
        used_lite = "separate_lite.py" in stages
        ok = (report.get("mode") == expect_infer and
              (used_lite if expect_infer == "lite" else "separate.py" in stages))
        print("[%s] pipeline auto mode = %s (%s)" % (
            "ok" if ok else "FAIL", report.get("mode"),
            "separate_lite.py" if used_lite else "separate.py"))
        rc |= 0 if ok else 1
    shutil.rmtree(out, ignore_errors=True)

    print("RESULT:", "PASS" if rc == 0 else "FAIL")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
