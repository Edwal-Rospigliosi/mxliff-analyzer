# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Persistent JSON configuration helpers."""

import json
from pathlib import Path

from .constants import CONFIG_DIR, LEGACY_CONFIG_FILE, LEGACY_HISTORY_FILE


def load_json(path: str | Path, default, legacy_path: str | Path | None = None):
    """Load JSON, optionally falling back to a legacy file after an app rename."""
    path = Path(path)
    candidates = [path]
    if legacy_path:
        candidates.append(Path(legacy_path))

    for candidate in candidates:
        try:
            return json.loads(candidate.read_text(encoding="utf-8"))
        except Exception:
            pass
    return default


def save_json(path: str | Path, obj) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_app_config(path, default):
    return load_json(path, default, LEGACY_CONFIG_FILE)


def load_history(path, default):
    return load_json(path, default, LEGACY_HISTORY_FILE)
