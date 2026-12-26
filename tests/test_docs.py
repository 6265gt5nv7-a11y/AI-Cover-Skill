#!/usr/bin/env python3
"""Documentation command audit: every python command in the docs must be valid.

Extracts ```bash code fences from SKILL.md / README.md / START_HERE.md /
docs/QUICKSTART_CN.md, replaces placeholders, and runs each command with --help
to verify the CLI signature (subcommand-aware for install.py/voices.py).
"""
from __future__ import annotations

import re
import shlex
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
DOCS = [PKG / "SKILL.md", PKG / "README.md", PKG / "START_HERE.md",
        PKG / "docs" / "QUICKSTART_CN.md"]

HELP_MAP = {  # 子命令型脚本：--help 前先补子命令
    "install.py": {"doctor": "doctor", "deps": "deps", "models": "models",
                   "wheels": "wheels", "offline-install": "offline-install",
                   "check-network": "check-network", "guide": "guide"},
    "voices.py": {"list": "list", "import": "import", "info": "info", "remove": "remove"},
    "separate.py": {"vocals": "vocals", "karaoke": "karaoke"},
}


def normalize(tokens: list) -> list | None:
    """Keep up to the script (plus subcommand for subcommand-style CLIs), append --help."""
    idx = next((i for i, t in enumerate(tokens) if t.endswith(".py")), None)
    if idx is None:
        return None
    head = tokens[:idx + 1]
    script = head[-1].split("/")[-1].split("\\")[-1]
    if script in HELP_MAP:
        sub = tokens[idx + 1] if idx + 1 < len(tokens) else None
        if sub in HELP_MAP[script]:
            head.append(sub)
    head.append("--help")
    return head


def main() -> int:
    rc = 0
    checked = 0
    fence = re.compile(r"```(?:bash|sh)?\s*\n(.*?)```", re.S)
    for doc in DOCS:
        if not doc.is_file():
            continue
        text = doc.read_text(encoding="utf-8-sig")
        for block in fence.findall(text):
            for line in block.splitlines():
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("$ "):
                    if line.startswith("$ "):
                        line = line[2:]
                    else:
                        continue
                if not (line.startswith("python ") or ".venv" in line or line.startswith("python3 ")):
                    continue
                # strip leading interpreter like .venv\Scripts\python.exe
                m = re.match(r"^(?:python3?|.*[\\/]python(?:\.exe)?)\s+(.*)$", line)
                if not m:
                    continue
                try:
                    tokens = shlex.split(m.group(1), posix=False)
                except ValueError:
                    continue
                tokens = [t.replace("\\", "/") for t in tokens]
                cmd = normalize(tokens)
                if not cmd:
                    continue
                py = sys.executable
                head = cmd[0]
                if head.startswith(("scripts/", "tools/")):
                    script_path = str(PKG / head)
                else:
                    script_path = str(PKG / "scripts" / head)
                full = [py, script_path] + cmd[1:]
                r = subprocess.run(full, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=60)
                checked += 1
                if r.returncode != 0:
                    rc = 1
                    print("[FAIL] %s\n  $ %s\n  %s" % (doc.name, " ".join(cmd), r.stderr[-300:]))
                else:
                    print("[ok]   %s: python %s" % (doc.name, " ".join(cmd)))
    print("doc commands checked: %d" % checked)
    print("RESULT:", "PASS" if rc == 0 else "FAIL")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
