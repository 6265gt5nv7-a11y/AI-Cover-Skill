#!/usr/bin/env python3
"""Voice library management: list / import / info / remove.

Voices live in models/assets/voices/<id>/:
  <id>/<model>.pth        RVC v1/v2 weights
  <id>/<index>.index      optional FAISS retrieval index
  <id>/voice.json         metadata: name, tags, lang, gender, style, mood,
                          f0 range, license, source, imported_at

Import safety (v2.2):
  * Safe verification is ALWAYS performed before anything is added to the voice
    library: torch.load(..., weights_only=True) from the ORIGINAL file.
  * Verification must succeed AND show an RVC-like checkpoint structure
    (known keys); otherwise the import fails with a non-zero exit code and
    nothing is written to the voice library. No fallback to weights_only=False.
  * Files are COPIED (never hard-linked), then re-hashed to prove the copy is
    identical, so later edits to the source file cannot silently change an
    already-verified model.
  * Files are staged in a temporary directory and renamed into place atomically.

Usage:
    python voices.py list [--json PATH]
    python voices.py import --pth X.pth --index X.index --name 我的音色 \
        --gender female --lang zh --style warm --tags 温柔,御姐 --license 自用
    python voices.py info <id>
    python voices.py remove <id> [--yes]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import models_dir, selftest_exit  # noqa: E402

VOICES_DIR = models_dir() / "voices"

RVC_KEYS = ("weight", "model", "params", "state_dict", "config", "sr", "f0", "version")


def slugify(name: str) -> str:
    slug = "".join(c if (c.isalnum() or c in "_-" or "\u4e00" <= c <= "\u9fff") else "_" for c in name.strip())
    slug = slug.strip("_") or "voice"
    base, i = slug, 2
    while (VOICES_DIR / slug).exists():
        slug = "%s_%d" % (base, i)
        i += 1
    return slug


def load_meta(vdir: Path) -> dict:
    mf = vdir / "voice.json"
    if mf.is_file():
        try:
            return json.loads(mf.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            return {}
    return {}


def scan() -> list:
    out = []
    if not VOICES_DIR.is_dir():
        return out
    for d in sorted(VOICES_DIR.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        pths = sorted(d.glob("*.pth"))
        if not pths:
            continue
        meta = load_meta(d)
        meta["id"] = d.name
        meta["files"] = [f.name for f in sorted(d.iterdir()) if f.is_file()]
        out.append(meta)
    return out


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_verify(path: Path) -> dict:
    """Safe-load with weights_only=True. Raises RuntimeError on any failure."""
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError("需要 PyTorch 才能进行安全校验（请先安装依赖：install.py deps）") from exc
    ckpt = torch.load(str(path), map_location="cpu", weights_only=True)
    if not isinstance(ckpt, dict) or not any(k in ckpt for k in RVC_KEYS):
        raise RuntimeError("安全加载成功但未识别 RVC 字段（%s），拒绝导入" % ", ".join(RVC_KEYS))
    return {"fields": [k for k in RVC_KEYS if k in ckpt]}


def cmd_list(args) -> int:
    voices = scan()
    if args.json:
        Path(args.json).write_text(json.dumps({"voices": voices}, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
        print(json.dumps({"voices": voices}, ensure_ascii=False, indent=2))
        return 0
    print("== 本地音色库 (%d) ==" % len(voices))
    for v in voices:
        print("%-14s %s | %s/%s | %s | %s" % (
            v["id"], v.get("name", "?"), v.get("gender", "?"), "/".join(v.get("lang") or ["?"]),
            ", ".join(v.get("style") or []), v.get("license", "无许可信息")))
    return 0


def cmd_import(args) -> int:
    pth = Path(args.pth).expanduser().resolve()
    if not pth.is_file():
        raise SystemExit("pth 不存在: %s" % pth)
    if pth.suffix.lower() not in (".pth", ".pt", ".ckpt"):
        raise SystemExit("不是模型权重文件（期望 .pth/.pt/.ckpt）: %s" % pth)
    if pth.stat().st_size < 1_000_000:
        raise SystemExit("文件过小（%d 字节），不像 RVC 权重" % pth.stat().st_size)

    index = Path(args.index).expanduser().resolve() if args.index else None
    if index and not index.is_file():
        raise SystemExit("index 不存在: %s" % index)

    # ---- 1) 先安全校验（在原文件上，weights_only=True；失败即拒绝，不写任何东西）----
    try:
        info = safe_verify(pth)
    except Exception as exc:  # noqa: BLE001
        print("安全校验失败，拒绝导入（不会自动执行不可信模型，也不会降级加载）: %s" % exc,
              file=sys.stderr)
        return 2
    print("模型结构检查: OK（识别到 RVC 字段 %s）" % ", ".join(info["fields"]))

    source_sha = sha256_file(pth)
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    slug = slugify(args.name)
    final_dir = VOICES_DIR / slug
    stage_dir = Path(tempfile.mkdtemp(prefix=".import_", dir=str(VOICES_DIR)))
    try:
        # ---- 2) 复制（绝不硬链接），复制后复核哈希一致 ----
        dst_pth = stage_dir / pth.name
        shutil.copy2(pth, dst_pth)
        if sha256_file(dst_pth) != source_sha:
            raise RuntimeError("复制后校验不一致（源文件在导入期间被修改？）")
        if index:
            shutil.copy2(index, stage_dir / index.name)

        meta = {
            "name": args.name,
            "gender": args.gender,
            "lang": [x.strip() for x in (args.lang or "").split(",") if x.strip()],
            "style": [x.strip() for x in (args.style or "").split(",") if x.strip()],
            "mood": [x.strip() for x in (args.mood or "").split(",") if x.strip()],
            "tags": [x.strip() for x in (args.tags or "").split(",") if x.strip()],
            "typical_f0_hz": [float(x) for x in args.f0.split(",")] if args.f0 else None,
            "license": args.license or "",
            "source": "manual-import",
            "imported_from": str(pth),
            "model_sha256": source_sha,
            "verified": "weights_only=True",
        }
        (stage_dir / "voice.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
        # ---- 3) 原子落位 ----
        os.replace(stage_dir, final_dir)
    except Exception as exc:  # noqa: BLE001
        shutil.rmtree(stage_dir, ignore_errors=True)
        print("导入失败（未在音色库留下任何文件）: %s" % exc, file=sys.stderr)
        return 2

    print("已导入音色: id=%s（%s）" % (final_dir.name, final_dir))
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


def cmd_info(args) -> int:
    vdir = VOICES_DIR / args.id
    if not vdir.is_dir():
        raise SystemExit("音色不存在: %s" % args.id)
    meta = load_meta(vdir)
    meta["id"] = vdir.name
    meta["files"] = [f.name for f in sorted(vdir.iterdir()) if f.is_file()]
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


def cmd_remove(args) -> int:
    vdir = VOICES_DIR / args.id
    if not vdir.is_dir():
        raise SystemExit("音色不存在: %s" % args.id)
    if not args.yes:
        confirm = input("确认删除音色 %s（%s）？输入 y 继续: " % (args.id, vdir))
        if confirm.strip().lower() != "y":
            print("已取消")
            return 1
    shutil.rmtree(vdir)
    print("已删除 %s" % vdir)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list")
    p.add_argument("--json", default=None, help="把报告写入该路径（JSON）")
    p.set_defaults(fn=cmd_list)

    p = sub.add_parser("import")
    p.add_argument("--pth", required=True)
    p.add_argument("--index", default=None)
    p.add_argument("--name", required=True)
    p.add_argument("--gender", choices=["female", "male", "other"])
    p.add_argument("--lang", default="zh")
    p.add_argument("--style", default="")
    p.add_argument("--mood", default="")
    p.add_argument("--tags", default="")
    p.add_argument("--f0", default=None, help="舒适音域 Hz，如 180,360")
    p.add_argument("--license", default="", help="授权说明，例如：自用/作者授权")
    p.add_argument("--verify", action="store_true", help=argparse.SUPPRESS)  # 兼容旧命令；校验已默认开启
    p.set_defaults(fn=cmd_import)

    p = sub.add_parser("info")
    p.add_argument("id")
    p.set_defaults(fn=cmd_info)

    p = sub.add_parser("remove")
    p.add_argument("id")
    p.add_argument("--yes", action="store_true")
    p.set_defaults(fn=cmd_remove)

    args = ap.parse_args()
    if selftest_exit(args, "voices.py"):
        return 0
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
