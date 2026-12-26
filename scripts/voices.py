#!/usr/bin/env python3
"""Voice library management: list / import / info / remove.

Voices live in models/assets/voices/<id>/:
  <id>/<model>.pth        RVC v1/v2 weights
  <id>/<index>.index      optional FAISS retrieval index
  <id>/voice.json         metadata: name, tags, lang, gender, style, mood,
                          f0 range, license, source, imported_at

Security rule (also in SKILL.md): only local files are imported. This tool never
downloads or executes third-party models on its own.

Usage:
    python voices.py list [--json]
    python voices.py import --pth X.pth --index X.index --name 我的音色 \
        --gender female --lang zh --style warm --tags 温柔,御姐 --license 自用
    python voices.py import --pth X.pth --name 无名 --license 自用   # index 可省略
    python voices.py info <id>
    python voices.py remove <id> [--yes]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import models_dir  # noqa: E402

VOICES_DIR = models_dir() / "voices"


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
        if not d.is_dir():
            continue
        pths = sorted(d.glob("*.pth"))
        if not pths:
            continue
        meta = load_meta(d)
        meta["id"] = d.name
        meta["files"] = [f.name for f in sorted(d.iterdir()) if f.is_file()]
        out.append(meta)
    return out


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

    vdir = VOICES_DIR / slugify(args.name)
    vdir.mkdir(parents=True, exist_ok=False)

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
    }
    try:
        os_link = __import__("os").link
        os_link(pth, vdir / pth.name)
    except OSError:
        shutil.copy2(pth, vdir / pth.name)
    if index:
        try:
            __import__("os").link(index, vdir / index.name)
        except OSError:
            shutil.copy2(index, vdir / index.name)
    (vdir / "voice.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")

    if args.verify:
        # 安全加载：weights_only=True；失败绝不回退到可执行任意代码的旧加载方式。
        try:
            import torch
            ckpt = torch.load(str(vdir / pth.name), map_location="cpu", weights_only=True)
            known = ("weight", "model", "params", "state_dict", "config", "sr", "f0", "version")
            if isinstance(ckpt, dict) and any(k in ckpt for k in known):
                print("模型结构检查: OK（识别到 RVC 字段 %s）" %
                      ", ".join(k for k in known if k in ckpt))
            else:
                print("模型结构检查: 未识别常见 RVC 字段（导入仍保留，运行时如失败请更换模型）")
        except Exception as exc:  # noqa: BLE001
            print("安全校验失败（不会自动执行不可信模型）: %s" % exc)
            print("请在确认该模型来源可信后，再手动运行推理。")

    print("已导入音色: id=%s（%s）" % (vdir.name, vdir))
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
    p.add_argument("--license", default="", help="授权说明，必填，例如：自用/作者授权")
    p.add_argument("--verify", action="store_true", help="torch 加载校验（需要已装 torch）")
    p.set_defaults(fn=cmd_import)

    p = sub.add_parser("info")
    p.add_argument("id")
    p.set_defaults(fn=cmd_info)

    p = sub.add_parser("remove")
    p.add_argument("id")
    p.add_argument("--yes", action="store_true")
    p.set_defaults(fn=cmd_remove)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
