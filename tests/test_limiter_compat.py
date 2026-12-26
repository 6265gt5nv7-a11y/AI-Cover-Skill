#!/usr/bin/env python3
"""BrickwallLimiter compatibility shim test.

Simulates a pedalboard >= 1.0 that only has Limiter(threshold_db, release_ms)
(no lookahead_ms, no true_peak) and verifies:
  * importing mix_master succeeds via the fallback shim,
  * the shim tolerates the extra kwargs without TypeError,
  * the constructed limiter receives only supported arguments,
  * the fallback is NOT misrepresented as a true-peak limiter.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent


class FakeLimiter:
    """Limiter that only accepts threshold_db and release_ms (like some real versions)."""
    def __init__(self, threshold_db=0.0, release_ms=100.0, **kwargs):
        if kwargs:
            raise TypeError("FakeLimiter got unexpected kwargs: %r" % list(kwargs))
        self.threshold_db = threshold_db
        self.release_ms = release_ms


class _FakeEffect:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


def main() -> int:
    fake = types.ModuleType("pedalboard")
    fake.Limiter = FakeLimiter
    for name in ("Compressor", "Gain", "HighShelfFilter", "HighpassFilter",
                 "LowShelfFilter", "LowpassFilter", "PeakFilter", "Pedalboard", "Reverb"):
        setattr(fake, name, _FakeEffect)
    # 其余 pedalboard 类不存在 -> import mix_master 时必须走 shim 路径
    sys.modules["pedalboard"] = fake
    sys.path.insert(0, str(PKG / "scripts"))
    import mix_master  # noqa: F401

    limiter = mix_master.BrickwallLimiter(ceiling_db=-1.0, release_ms=50.0,
                                          lookahead_ms=3.0, true_peak=True)
    assert isinstance(limiter, FakeLimiter), type(limiter)
    assert limiter.threshold_db == -1.0 and limiter.release_ms == 50.0
    assert not getattr(mix_master, "_HAS_TRUE_PEAK_LIMITER", True), \
        "fallback must not claim true-peak limiting"
    print("limiter compat shim: PASS (fallback drops unsupported kwargs, honest flag)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
