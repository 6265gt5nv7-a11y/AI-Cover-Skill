#!/usr/bin/env python3
"""P0/P1 network-behaviour tests for fetch.py (real network + local fake server).

1. HEAD 回退：首个 URL 无法解析 → 自动用第二个真实来源，SHA-256 校验。
2. 无 Range 服务器：本地起一个不支持 Range 的 http.server → 应走整文件回退。
3. 损坏文件清理：sha 不匹配 → 目标文件与 .chunks 被删除。
"""
from __future__ import annotations

import hashlib
import http.server
import json
import os
import socketserver
import subprocess
import sys
import threading
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
FETCH = PKG / "scripts" / "fetch.py"
WORK = PKG / "tests" / ".fetch_test"
CFG_URL = ("https://hf-mirror.com/IAHispano/Applio/resolve/"
           "b81f9708367b124b29a47788e4c89b721166234f/Resources/embedders/contentvec/config.json")
CFG_SHA = "2ddde063b795d38d9051a7215a092fecf4cfe148b54251e38de51d88d356898b"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def run(cmd: list) -> int:
    print("$ " + " ".join(str(c) for c in cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout + r.stderr)[-600:])
    return r.returncode


class NoRangeHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Accept-Ranges", "none")
        super().end_headers()


def serve_file(path: Path) -> tuple[str, object]:
    handler = lambda *a, **kw: NoRangeHandler(*a, directory=str(path.parent), **kw)
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return "http://127.0.0.1:%d/%s" % (srv.server_address[1], path.name), srv


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    rc = 0

    print("\n== 1) HEAD 回退 + 真实下载 + SHA 校验 ==")
    dst = WORK / "cfg_real.json"
    dst.unlink(missing_ok=True)
    r = run([sys.executable, "-B", str(FETCH), "--out", str(dst),
             "--url", "https://nonexistent.invalid/x", "--url", CFG_URL, "--sha256", CFG_SHA])
    ok = r == 0 and dst.is_file() and sha256(dst) == CFG_SHA
    print("HEAD fallback:", "PASS" if ok else "FAIL")
    rc |= 0 if ok else 1

    print("\n== 2) 无 Range 服务器 → 整文件回退 ==")
    src = WORK / "big.bin"
    if not src.is_file():
        src.write_bytes(os.urandom(3_000_000))
    url, srv = serve_file(src)
    dst2 = WORK / "big_out.bin"
    dst2.unlink(missing_ok=True)
    r = run([sys.executable, "-B", str(FETCH), "--out", str(dst2), "--url", url])
    ok = r == 0 and dst2.is_file() and dst2.stat().st_size == src.stat().st_size
    print("plain fallback:", "PASS" if ok else "FAIL")
    rc |= 0 if ok else 1
    srv.shutdown()

    print("\n== 3) SHA 不匹配 → 清理损坏产物 ==")
    dst3 = WORK / "corrupt.bin"
    dst3.unlink(missing_ok=True)
    r = run([sys.executable, "-B", str(FETCH), "--out", str(dst3),
             "--url", CFG_URL, "--sha256", "0" * 64])
    cleaned = r != 0 and not dst3.exists() and not Path(str(dst3) + ".chunks").exists()
    print("corrupt cleanup:", "PASS" if cleaned else "FAIL")
    rc |= 0 if cleaned else 1

    print("\n== 4) 全部源不可达 → 失败并提示 ==")
    dst4 = WORK / "all_dead.bin"
    dst4.unlink(missing_ok=True)
    r = run([sys.executable, "-B", str(FETCH), "--out", str(dst4),
             "--url", "https://nonexistent1.invalid/x", "--url", "https://nonexistent2.invalid/y"])
    ok = r != 0 and not dst4.exists()
    print("all-dead failure:", "PASS" if ok else "FAIL")
    rc |= 0 if ok else 1

    print("\n== 5) manifest: demucs 国内镜像已登记且字段完整 ==")
    manifest = json.loads((PKG / "models" / "manifest.json").read_text(encoding="utf-8-sig"))
    entry = [e for e in manifest["models"] if e["id"] == "demucs-htdemucs"][0]
    f = entry["files"][0]
    urls = [s["url"] for s in f["sources"]]
    has_mirror = any("hf-mirror.com" in u for u in urls)
    has_hf = any("huggingface.co" in u for u in urls)
    has_meta = any("dl.fbaipublicfiles.com" in u for u in urls)
    ok = (f["size_bytes"] == 84141911
          and f["sha256"] == "8726e21a993978c7ba086d3872e7608d7d5bfca646ca4aca459ffda844faa8b4"
          and has_mirror and has_hf and has_meta)
    print("manifest demucs:", "PASS" if ok else "FAIL",
          "(mirror=%s, hf=%s, official=%s)" % (has_mirror, has_hf, has_meta))
    rc |= 0 if ok else 1

    print("\nfetch tests:", "ALL PASS" if rc == 0 else "FAILED")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
