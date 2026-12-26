"""Generate requirements lock files from an installed environment.

Usage: python _gen_locks.py <env_python> <requirements-file> <out-lock>
Resolves each requirement name to its installed version in <env_python>'s site-packages.
"""
import re
import subprocess
import sys
from pathlib import Path

REQ = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*(.*)$")


def installed_versions(env_python: str, names: list) -> dict:
    import json as _json
    import os
    import tempfile

    probe = (
        "import importlib.metadata as md, json\n"
        "names = json.loads('%s')\n"
        "out = {}\n"
        "for n in names:\n"
        "    try:\n"
        "        out[n] = md.version(n)\n"
        "    except Exception as e:\n"
        "        out[n] = 'UNKNOWN:' + str(e)\n"
        "print(json.dumps(out))\n"
    ) % _json.dumps(names)
    fd, path = tempfile.mkstemp(suffix=".py", prefix="lockprobe_")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(probe)
    try:
        r = subprocess.run([env_python, "-B", path], capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("probe failed: " + r.stderr[-500:])
        return _json.loads(r.stdout)
    finally:
        os.unlink(path)


def main() -> int:
    env_py, req_file, out_file = sys.argv[1], sys.argv[2], sys.argv[3]
    names, comments = [], []
    for line in Path(req_file).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            if line.startswith("#"):
                comments.append(line)
            continue
        m = REQ.match(line)
        if m:
            names.append(m.group(1))
    versions = installed_versions(env_py, names)
    lines = ["# 由 _gen_locks.py 从实际运行环境提取（AI-Cover-Skill v2）", "# 生成环境 python: %s" % env_py]
    lines += comments
    for n in names:
        v = versions.get(n, "UNKNOWN")
        if v.startswith("UNKNOWN"):
            lines.append("# %s 未能解析（%s）" % (n, v))
        else:
            lines.append("%s==%s" % (n, v))
    Path(out_file).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote %s (%d pins)" % (out_file, len(names)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
