"""Manage finished versions independently of source uploads and rendering metadata."""
import json
import re
import shutil
import threading
import time
from pathlib import PureWindowsPath
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field

FIELDS = ("id", "name", "voice", "created", "seconds", "action", "kind", "parent", "events",
          "start", "mode", "song", "pitch", "soft", "lufs", "peak", "changes", "runtime_s", "denoise")
KEY = re.compile("[a-f0-9]{32}")
library_lock = threading.Lock()


class Change(BaseModel):
    action: Literal["rename", "favorite", "unfavorite", "trash", "restore", "purge"]
    ids: list[str] = Field(min_length=1, max_length=500)
    title: str = Field("", max_length=80)
    permanent: bool = False


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _load(data):
    path = data / "collection.json"
    metadata = _read(path) if path.exists() else {}
    results = {}
    for file in data.glob("*/result.json"):
        key = file.parent.name
        if not KEY.fullmatch(key):
            continue
        row = _read(file)
        if row.get("id") != key:
            raise HTTPException(409, "作品目录与记录不一致，请先检查本地文件")
        results[key] = row
    return results, metadata


def _rows(results, metadata, include_trash):
    rows = []
    for key, info in results.items():
        meta = metadata.get(key, {})
        deleted = meta.get("deleted", 0)
        if deleted and not include_trash:
            continue
        row = {k: info.get(k) for k in FIELDS}
        row.update(title=meta.get("title", ""), favorite=bool(meta.get("favorite")), deleted=deleted)
        parent = row.get("parent")
        if parent not in results or metadata.get(parent, {}).get("deleted"):
            row["parent"] = None
        rows.append(row)
    return sorted(rows, key=lambda r: -r["created"])


def history(data, include_trash=False):
    with library_lock:
        return _rows(*_load(data), include_trash)


def _references(row):
    # Older workspaces can contain either slash convention. Keep A/B parents too.
    refs = {row.get("parent"), row.get("song")}
    for field in ("audio", "lead", "harm", "inst", "source"):
        if row.get(field):
            refs.update(PureWindowsPath(row[field]).parts)
    return refs


def _purge(data, ids, results, metadata):
    # Preflight the whole batch before touching disk. Never remove an upload.
    paths = {}
    for key in ids:
        folder = data / key
        if (not metadata.get(key, {}).get("deleted") or folder.resolve() != data.resolve() / key
                or (folder / "song.json").exists() or (folder / "result.json").is_symlink()):
            raise HTTPException(409, "只能彻底删除回收站中的独立作品目录")
        paths[key] = folder
    deps = {k: (_references(row) & ids) - {k} for k, row in results.items()}
    if any(refs for key, refs in deps.items() if key not in ids):
        raise HTTPException(409, "还有其他版本依赖这些文件。请保留它们，或将相关精修版本一并移入回收站并选中。")
    # Remove children before their dependencies, even if the filesystem stops midway.
    order, remaining = [], set(ids)
    while remaining:
        leaves = remaining.difference(*(deps[k] for k in remaining))
        if not leaves:
            raise HTTPException(409, "版本存在循环依赖，已停止清理")
        order.extend(leaves)
        remaining -= leaves
    for key in order:
        try:
            shutil.rmtree(paths[key])
        except OSError as exc:
            raise HTTPException(409, "部分文件无法清理，请关闭正在播放的文件并刷新列表") from exc
        metadata.pop(key, None)
        del results[key]


def change(data, cmd):
    with library_lock:
        ids = set(cmd.ids)
        if not ids or not all(KEY.fullmatch(key) for key in ids):
            raise HTTPException(400, "作品编号无效")
        results, metadata = _load(data)
        if not ids.issubset(results):
            raise HTTPException(404, "作品已变更，请刷新列表")
        action = cmd.action
        in_trash = action in ("restore", "purge")
        if any(bool(metadata.get(k, {}).get("deleted")) != in_trash for k in ids):
            raise HTTPException(409, "作品状态已变化，请刷新列表")
        if action == "purge":
            if not cmd.permanent:
                raise HTTPException(400, "请确认彻底删除")
            _purge(data, ids, results, metadata)
        else:
            if action == "rename" and len(ids) != 1:
                raise HTTPException(400, "请一次重命名一个作品")
            now = int(time.time())
            for key in ids:
                entry = metadata.setdefault(key, {})
                if action == "rename":
                    entry["title"] = " ".join(cmd.title.split())
                elif action in ("favorite", "unfavorite"):
                    entry["favorite"] = action == "favorite"
                elif action == "trash":
                    entry["deleted"] = now
                elif action == "restore":
                    entry.pop("deleted", None)
        path = data / "collection.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf8")
        tmp.replace(path)
        return _rows(results, metadata, True)
