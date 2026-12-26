#!/usr/bin/env python3
"""Robust multi-source downloader with resume, stall detection, range probing,
plain-download fallback (for servers without Range support) and SHA-256 gating.

Usage:
    python fetch.py --url URL [--url MIRROR...] --out PATH [--sha256 HEX]
                    [--chunk-mb 16] [--workers 3]

Behavior:
  * The first URL that answers HEAD decides the expected size; every URL is a
    candidate for the actual bytes.
  * If a server supports HTTP Range, download proceeds in resumable chunks.
  * If no server supports Range, the whole file is streamed by a single
    connection (no resume, retried per URL).
  * On SHA-256 mismatch the destination and its partial chunks are removed so a
    rerun starts clean.
"""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from _paths import selftest_exit  # noqa: E402

import argparse
import concurrent.futures as cf
import hashlib
import os
import sys
import threading
import time
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"


def head_length(urls: list) -> tuple[str, int] | None:
    """First URL whose HEAD succeeds provides the authoritative size."""
    last = None
    for url in urls:
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.headers.get("Content-Length"):
                    return url, int(r.headers["Content-Length"])
        except Exception as exc:  # noqa: BLE001
            last = exc
    print("HEAD failed on every source (%s)" % last, file=sys.stderr)
    return None


def supports_range(url: str) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 206
    except Exception:  # noqa: BLE001
        return False


def fetch_range(url: str, start: int, end: int, dest: str, chunk_bytes: int) -> None:
    """Download [start, end] into dest atomically, resuming from `dest + ".tmp"`."""
    tmp = dest + ".tmp"
    have = os.path.getsize(tmp) if os.path.exists(tmp) else 0
    want = end - start + 1
    if have == want:
        os.replace(tmp, dest)
        return
    if have > want:
        os.remove(tmp)
        have = 0
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Range": "bytes=%d-%d" % (start + have, end),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        if r.status != 206:
            raise IOError("expected 206 for range request, got %s" % r.status)
        content_range = r.headers.get("Content-Range", "")
        if not content_range.startswith("bytes %d-" % (start + have)):
            raise IOError("unexpected Content-Range: %r" % content_range)
        mode = "ab" if have else "wb"
        with open(tmp, mode) as f:
            got = have
            while got < want:
                block = r.read(chunk_bytes)
                if not block:
                    break
                f.write(block)
                got += len(block)
    if got != want:
        raise IOError("short read %d/%d" % (got, want))
    os.replace(tmp, dest)


def plain_download(urls: list, out: str, total: int | None, sha: str | None) -> int:
    """Single-connection download for servers without Range support."""
    for attempt in range(len(urls) * 3):
        url = urls[attempt % len(urls)]
        tmp = out + ".tmp"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                got = 0
                while True:
                    block = r.read(1 << 20)
                    if not block:
                        break
                    f.write(block)
                    got += len(block)
                    if total and got > total:
                        raise IOError("oversized response %d > %d" % (got, total))
            if total and got != total:
                raise IOError("short read %d/%d" % (got, total))
            if sha and sha256_file(tmp) != sha.lower():
                raise IOError("SHA-256 mismatch (server returned wrong bytes)")
            os.replace(tmp, out)
            print("plain download done via %s" % url)
            return 0
        except Exception as exc:  # noqa: BLE001
            print("plain attempt failed (%s): %s" % (url, exc), file=sys.stderr)
            time.sleep(2)
    return 2


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", action="append", required=True, help="primary first, then mirrors")
    ap.add_argument("--out", required=True)
    ap.add_argument("--chunk-mb", type=int, default=16)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--sha256", default=None)
    ap.add_argument("--retries", type=int, default=8)
    args = ap.parse_args()

    if selftest_exit(args, "fetch.py"):
        return 0
    out = os.path.abspath(args.out)
    sha = args.sha256.lower() if args.sha256 else None

    if sha and os.path.exists(out) and sha256_file(out) == sha:
        print("already verified: %s" % out)
        return 0

    head = head_length(args.url)
    total = head[1] if head else None
    if total is None:
        # 大小都拿不到时，仍尝试按字节流直下
        return plain_download(args.url, out, None, sha)

    if not any(supports_range(u) for u in args.url):
        print("no source supports Range; falling back to plain download")
        return plain_download(args.url, out, total, sha)

    parts_dir = out + ".chunks"
    os.makedirs(parts_dir, exist_ok=True)
    step = args.chunk_mb << 20
    ranges = [(s, min(s + step - 1, total - 1)) for s in range(0, total, step)]
    print("total %.1f MB in %d chunks, %d workers" % (total / 1048576, len(ranges), args.workers), flush=True)

    lock = threading.Lock()
    done = [0]
    done_bytes = [0]
    done_bytes[0] = sum(
        os.path.getsize(os.path.join(parts_dir, "%04d" % i))
        for i in range(len(ranges))
        if os.path.exists(os.path.join(parts_dir, "%04d" % i))
    )
    t0 = time.time()

    def work(i: int) -> bool:
        s, e = ranges[i]
        dest = os.path.join(parts_dir, "%04d" % i)
        if os.path.exists(dest) and os.path.getsize(dest) == e - s + 1:
            with lock:
                done[0] += 1
            return True
        last = None
        for attempt in range(args.retries):
            url = args.url[min(attempt // 3, len(args.url) - 1)]
            before = os.path.getsize(dest + ".tmp") if os.path.exists(dest + ".tmp") else 0
            try:
                fetch_range(url, s, e, dest, 1 << 20)
                with lock:
                    done[0] += 1
                    done_bytes[0] += (e - s + 1) - before
                return True
            except Exception as exc:  # noqa: BLE001
                last = exc
                time.sleep(min(2 * (attempt + 1), 8))
        print("chunk %d failed: %s" % (i, last), flush=True)
        return False

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(work, i) for i in range(len(ranges))]
        while any(not f.done() for f in futs):
            time.sleep(5)
            el = max(time.time() - t0, 1e-9)
            print("  %d/%d chunks, %.1f MB, %.2f MB/s" % (
                done[0], len(ranges), done_bytes[0] / 1048576, done_bytes[0] / el / 1048576), flush=True)
        if not all(f.result() for f in futs):
            print("some chunks failed; rerun to resume", file=sys.stderr)
            return 2

    with open(out, "wb") as dst:
        for i in range(len(ranges)):
            p = os.path.join(parts_dir, "%04d" % i)
            with open(p, "rb") as src:
                while True:
                    b = src.read(1 << 20)
                    if not b:
                        break
                    dst.write(b)

    size = os.path.getsize(out)
    if size != total:
        print("size mismatch %d/%d" % (size, total), file=sys.stderr)
        return 3
    if sha:
        actual = sha256_file(out)
        if actual != sha.lower():
            print("SHA-256 mismatch\n expected %s\n actual   %s" % (sha.lower(), actual), file=sys.stderr)
            # 清理损坏产物，保证重跑从头开始
            os.remove(out)
            import shutil
            if os.path.isdir(parts_dir):
                shutil.rmtree(parts_dir)
            return 4
        print("SHA-256 verified")
    for i in range(len(ranges)):
        try:
            os.remove(os.path.join(parts_dir, "%04d" % i))
        except OSError:
            pass
    try:
        os.rmdir(parts_dir)
    except OSError:
        pass
    print("done: %s (%.1f MB in %.0fs)" % (out, size / 1048576, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
