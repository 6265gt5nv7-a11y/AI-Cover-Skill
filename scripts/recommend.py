#!/usr/bin/env python3
"""Voice recommendation for AI-Cover-Skill v2.

Inputs:
  * structured requirements (the host agent turns natural language into this JSON):
      --requirements '{"gender":"female","style":"dark","mood":"温柔","lang":"zh","f0_min":200,"f0_max":500}'
  * or simple filters: --gender / --style / --lang
  * optional source vocal file: pitch DISTRIBUTION (p10/p50/p90) is used, not only
    the median, so the suggested shift keeps the whole melody inside the voice range.

Output: ranked candidates with download sources / local availability, a suggested
pitch shift with range coverage, and license notes. --json for machine readers.

Voices are merged from:
  * scripts/voices_catalog.json         (built-in, informational sources only)
  * models/assets/voices/<id>/voice.json (locally imported voices, always first)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import models_dir, selftest_exit  # noqa: E402

CATALOG = Path(__file__).resolve().parent / "voices_catalog.json"
LOCAL_VOICES = models_dir() / "voices"


def load_catalog() -> dict:
    try:
        return json.loads(CATALOG.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return {"voices": []}


def load_local() -> list:
    out = []
    if not LOCAL_VOICES.is_dir():
        return out
    for d in sorted(LOCAL_VOICES.iterdir()):
        mf = d / "voice.json"
        pths = sorted(d.glob("*.pth"))
        if not pths:
            continue
        if mf.is_file():
            try:
                meta = json.loads(mf.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                meta = {}
        else:
            meta = {}
        meta["id"] = d.name
        meta["local"] = True
        meta.setdefault("name", d.name)
        meta.setdefault("license", "见 voice.json")
        out.append(meta)
    return out


def all_voices() -> list:
    """内置目录与本地导入音色按 id 合并：本地文件状态优先，标签以本地为准、内置补齐。"""
    builtin = {v["id"]: v for v in load_catalog().get("voices", [])}
    merged: dict = {}
    for v in load_local():
        base = dict(builtin.get(v["id"], {}))
        builtin_name = base.get("name")
        builtin_license = base.get("license")
        base.update(v)
        base["local"] = True
        # 本地未写元数据时，回退到内置目录里的名称与许可信息
        if v.get("name") in (None, v["id"]) and builtin_name:
            base["name"] = builtin_name
        if v.get("license") in (None, "见 voice.json") and builtin_license:
            base["license"] = builtin_license
        merged[v["id"]] = base
    for vid, v in builtin.items():
        if vid not in merged:
            merged[vid] = dict(v, local=False)
    for v in merged.values():
        v.setdefault("lang", [])
        v.setdefault("style", [])
        v.setdefault("mood", [])
        v.setdefault("gender", "other")
    return list(merged.values())


def match(voices, req: dict) -> list:
    def _as_list(x):
        if x is None:
            return []
        return [x] if isinstance(x, str) else list(x)

    out = []
    for v in voices:
        if req.get("gender") and v.get("gender") != req["gender"]:
            continue
        langs = v.get("lang") or []
        if _as_list(req.get("lang")) and not any(l in langs for l in _as_list(req.get("lang"))):
            continue
        styles = " ".join(v.get("style") or [])
        if any(s not in styles for s in _as_list(req.get("style"))):
            continue
        moods = " ".join(v.get("mood") or [])
        if any(m not in moods for m in _as_list(req.get("mood"))):
            continue
        if req.get("f0_min") or req.get("f0_max"):
            rng = v.get("typical_f0_hz")
            if not rng:
                continue
            lo, hi = rng
            if req.get("f0_min") and hi < req["f0_min"]:
                continue
            if req.get("f0_max") and lo > req["f0_max"]:
                continue
        out.append(v)
    return out


def source_stats(path: str) -> dict | None:
    try:
        import librosa
        import numpy as np
        import soundfile as sf
        y, sr = sf.read(path, always_2d=True, dtype="float32")
        mono = y.mean(axis=1)[: 120 * sr]
        f0, voiced, _ = librosa.pyin(mono, fmin=70, fmax=900, sr=sr,
                                     frame_length=2048, hop_length=512)
        vals = f0[voiced & np.isfinite(f0)]
        if vals.size < 50:
            return None
        return {
            "p10": float(np.percentile(vals, 10)),
            "p50": float(np.median(vals)),
            "p90": float(np.percentile(vals, 90)),
            "voiced_frames": int(vals.size),
        }
    except Exception as exc:  # noqa: BLE001
        print("f0 分析跳过: %s" % exc, file=sys.stderr)
        return None


def suggest_pitch(stats: dict, rng: list | None) -> dict | None:
    """Pick the smallest |shift| that keeps most of the melody in the voice range."""
    if not rng:
        return None
    lo, hi = rng
    p10, p90 = stats["p10"], stats["p90"]

    def coverage(p: int) -> float:
        f = 2 ** (p / 12)
        a, b = p10 * f, p90 * f
        overlap = max(0.0, min(b, hi) - max(a, lo))
        return overlap / max(b - a, 1e-6)

    best, best_p = -1.0, 0
    for p in range(-12, 13):
        cov = coverage(p)
        if cov > best + 1e-9 or (abs(cov - best) < 1e-9 and abs(p) < abs(best_p)):
            best, best_p = cov, p
    return {"pitch": best_p, "coverage": round(best, 3),
            "output_p10_hz": round(p10 * 2 ** (best_p / 12), 1),
            "output_p90_hz": round(p90 * 2 ** (best_p / 12), 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--requirements", default=None,
                    help="JSON 字符串或 @file 路径，见文件头说明")
    ap.add_argument("--gender", choices=["female", "male", "other"])
    ap.add_argument("--style", default=None)
    ap.add_argument("--lang", default=None)
    ap.add_argument("--source", help="歌曲人声文件（分析音域分布）")
    ap.add_argument("--json", default=None, help="把报告写入该路径（JSON）")
    args = ap.parse_args()

    if selftest_exit(args, "recommend.py"):
        return 0
    req: dict = {}
    if args.requirements:
        text = args.requirements
        if text.startswith("@"):
            text = Path(text[1:]).read_text(encoding="utf-8-sig")
        try:
            req = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            # shell 引用不友好的兜底：gender:female,style:dark|soft,lang:zh
            for pair in text.split(","):
                if ":" in pair:
                    k, v = pair.split(":", 1)
                    k, v = k.strip(), v.strip()
                    if k in ("style", "mood", "tags", "lang"):
                        req[k] = [x for x in v.split("|") if x]
                    elif k in ("f0_min", "f0_max"):
                        req[k] = float(v)
                    else:
                        req[k] = v
    if args.gender:
        req.setdefault("gender", args.gender)
    if args.style:
        req.setdefault("style", args.style)
    if args.lang:
        req.setdefault("lang", args.lang)

    voices = all_voices()
    hits = match(voices, req)
    stats = source_stats(args.source) if args.source else None

    result = {
        "query": req,
        "source_stats": stats,
        "candidates": [],
    }
    for v in hits:
        cand = {
            "id": v["id"], "name": v.get("name"), "local": bool(v.get("local")),
            "gender": v.get("gender"), "lang": v.get("lang"),
            "style": v.get("style"), "mood": v.get("mood"),
            "license": v.get("license", ""),
            "sources": v.get("sources", []),
            "pitch_hint": v.get("pitch_hint", ""),
        }
        if stats:
            cand["suggestion"] = suggest_pitch(stats, v.get("typical_f0_hz"))
        result["candidates"].append(cand)

    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print("== AI 音色推荐 ==")
    if stats:
        print("源人声音域: p10=%.0f Hz / 中位 %.0f Hz / p90=%.0f Hz（%d 有声帧）" % (
            stats["p10"], stats["p50"], stats["p90"], stats["voiced_frames"]))
    if not hits:
        print("无匹配音色。已知音色：%s" % ", ".join(v["id"] for v in voices))
        return 1
    for i, v in enumerate(hits, 1):
        local_tag = "[本地]" if v.get("local") else ""
        print("%d. %s%s [%s] %s | %s" % (
            i, v.get("name"), local_tag, v["id"],
            "/".join(v.get("style") or []), "/".join(v.get("lang") or [])))
        if stats and v.get("typical_f0_hz"):
            sug = suggest_pitch(stats, v["typical_f0_hz"])
            if sug:
                print("   建议 pitch %+d 半音（音域覆盖 %d%%，输出 %s-%s Hz）" % (
                    sug["pitch"], round(sug["coverage"] * 100), sug["output_p10_hz"], sug["output_p90_hz"]))
        else:
            print("   提示: %s" % v.get("pitch_hint", ""))
        print("   许可: %s" % v.get("license", ""))
        if not v.get("local"):
            for s in v.get("sources", []):
                print("   来源: %s %s" % (s.get("name", ""), s.get("url", "")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
