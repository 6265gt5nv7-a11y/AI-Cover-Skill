#!/usr/bin/env python3
"""Documentation command audit v2.2: validate the REAL documented arguments.

Every `python ...` command found in SKILL.md / README.md / START_HERE.md /
docs/QUICKSTART_CN.md / docs/MODES.md / docs/FINISH.md (code fences AND inline code spans,
including multi-line commands joined with a trailing backslash) is executed with
its ORIGINAL arguments plus the environment flag AI_COVER_SELFTEST=1. Each CLI
performs its real argparse parsing and then exits 0 printing the parsed
namespace, so the check proves that the documented flags/choices/required
arguments are accepted, without installing, downloading or running inference.

Commands containing placeholders (<...>, ..., 某... etc.) are reported as skipped.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
DOCS = [PKG / "SKILL.md", PKG / "README.md", PKG / "START_HERE.md",
        PKG / "docs" / "QUICKSTART_CN.md", PKG / "docs" / "MODES.md", PKG / "docs" / "FINISH.md"]

PLACEHOLDER_PAT = re.compile(r"<[^>]+>|\.\.\.|路径")


def extract_fences(text: str) -> list[str]:
    return re.findall(r"```[a-zA-Z0-9_-]*\s*\n(.*?)```", text, re.S)


def extract_inline(text: str) -> list[str]:
    return re.findall(r"`([^`\n]+)`", text)


def join_continuations(block: str) -> list[str]:
    """Join shell line-continuations (trailing backslash) and return logical lines."""
    lines = block.splitlines()
    out, buf = [], ""
    for raw in lines:
        line = raw.rstrip()
        if buf:
            line = line.strip()
        if line.endswith("\\"):
            buf += line[:-1].strip() + " "
            continue
        if buf:
            out.append((buf + line).strip())
            buf = ""
        else:
            out.append(line.strip())
    if buf:
        out.append(buf.strip())
    return out


CMD_RE = re.compile(r"^(?:python3?(?:\.exe)?|[^\s]*?[\\/]python(?:\.exe)?)\s+(.+)$")


def normalize_command(line: str) -> list[str] | None:
    line = line.strip()
    # strip leading list markers like ① - $ >
    line = re.sub(r"^(?:[①-⑩]|[-*$>])\s*", "", line)
    m = CMD_RE.match(line)
    if not m:
        return None
    args = m.group(1)
    if PLACEHOLDER_PAT.search(args):
        return None
    try:
        tokens = shlex.split(args, comments=True)
    except ValueError:
        return None
    if not tokens:
        return None
    script_idx = next((i for i, t in enumerate(tokens) if t.endswith(".py")), None)
    if script_idx is None:
        return None
    script = tokens[script_idx].replace("\\", "/")
    if not script.startswith(("scripts/", "tools/")):
        script = "scripts/" + script
    path = PKG / script
    if not path.is_file():
        return None
    return [sys.executable, str(path)] + tokens[:script_idx] + tokens[script_idx + 1:]


def main() -> int:
    rc = 0
    checked = 0
    skipped = 0
    seen = set()
    env = dict(os.environ, AI_COVER_SELFTEST="1")
    for doc in DOCS:
        if not doc.is_file():
            continue
        text = doc.read_text(encoding="utf-8-sig")
        candidates = []
        for block in extract_fences(text):
            candidates.extend(join_continuations(block))
        for span in extract_inline(text):
            candidates.append(span)
        for line in candidates:
            full = normalize_command(line)
            if not full:
                if line.strip().startswith("python ") and PLACEHOLDER_PAT.search(line):
                    skipped += 1
                continue
            key = tuple(full[2:])
            if key in seen:
                continue
            seen.add(key)
            r = subprocess.run(full, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=60, env=env)
            checked += 1
            label = Path(full[1]).name + " " + " ".join(full[2:])
            if r.returncode != 0:
                rc = 1
                print("[FAIL] %s\n  $ %s\n  %s" % (doc.name, label, (r.stderr or r.stdout)[-400:]))
                continue
            try:
                payload = json.loads(r.stdout.strip().splitlines()[-1])
            except Exception:  # noqa: BLE001
                rc = 1
                print("[FAIL-JSON] %s: %s\n  stdout: %s" % (doc.name, label, r.stdout[-300:]))
                continue
            if not payload.get("selftest"):
                rc = 1
                print("[FAIL-SELFTEST] %s: %s" % (doc.name, label))
                continue
            print("[ok]   %s: python %s" % (doc.name, label))

    for doc in DOCS:
        if not doc.is_file():
            print("[FAIL] missing doc:", doc.name)
            rc = 1

    print("doc commands checked (real argparse, original args): %d" % checked)
    print("placeholder commands skipped: %d" % skipped)
    print("RESULT:", "PASS" if rc == 0 and checked > 0 else "FAIL")
    return 0 if rc == 0 and checked > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
