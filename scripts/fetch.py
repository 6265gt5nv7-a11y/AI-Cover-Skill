#!/usr/bin/env python3
"""Robust multi-source chunked downloader with resume, stall detection and optional
SHA-256 verification. Pure standard library; no pip dependencies.

Usage:
    python fetch.py --url URL [--url MIRROR...] --out PATH [--sha256 HEX]
                    [--chunk-mb 16] [--workers 3]

URLs are tried in order; each chunk retries up to 8 times before rotating to the
next mirror. Interrupted runs resume automatically (`.chunks` directory).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import os
import sys
import threading
import time
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"


def head_length(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return int(r.headers["Content-Length"])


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
    ap.add_argument("--sha256", default=None, help="optional expected hex digest")
    ap.add_argument("--retries", type=int, default=8)
    args = ap.parse_args()

    out = os.path.abspath(args.out)
    if args.sha256 and os.path.exists(out) and sha256_file(out) == args.sha256.lower():
        print("already verified: %s" % out)
        return 0

    urls = args.url
    total = head_length(urls[0])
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
            url = urls[min(attempt // 3, len(urls) - 1)]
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
    if args.sha256:
        actual = sha256_file(out)
        if actual != args.sha256.lower():
            print("SHA-256 mismatch\n expected %s\n actual   %s" % (args.sha256.lower(), actual), file=sys.stderr)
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
