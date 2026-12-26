"""Shared path resolution for the AI-Cover-Skill package.

Everything resolves relative to this package so the skill works from any location,
under any agent. A JSON config file (package_root/config.json) or the environment
variable AI_COVER_MODELS_DIR may override where model weights are searched.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent.parent
THIRD_PARTY = PKG_ROOT / "third_party"
MSST_DIR = THIRD_PARTY / "msst"
APPLIO_DIR = THIRD_PARTY / "applio"
SCRIPTS_DIR = PKG_ROOT / "scripts"
MODELS_MANIFEST = PKG_ROOT / "models" / "manifest.json"
CONFIG_FILE = PKG_ROOT / "config.json"


def _load_config() -> dict:
    cfg: dict = {}
    if CONFIG_FILE.is_file():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            cfg = {}
    return cfg if isinstance(cfg, dict) else {}


def models_dir() -> Path:
    """Where model weights live. Order: config.json > env var > package default."""
    cfg = _load_config()
    for source in (cfg.get("models_dir"), os.environ.get("AI_COVER_MODELS_DIR")):
        if source:
            p = Path(source).expanduser()
            if p.is_dir():
                return p
    return PKG_ROOT / "models" / "assets"


def manifest() -> dict:
    # utf-8-sig tolerates a BOM, which Windows editors may add to the JSON files
    return json.loads(MODELS_MANIFEST.read_text(encoding="utf-8-sig"))
