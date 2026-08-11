# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Snapshot history logic, kept separate from Tkinter."""

from datetime import datetime
from pathlib import Path

from .config import load_history, save_json
from .constants import HISTORY_FILE
from .models import FileStatistics


def save_snapshot(paths, summary: FileStatistics):
    history = load_history(HISTORY_FILE, [])
    identity = "|".join(sorted(str(Path(p).resolve()) for p in paths))
    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "identity": identity,
        "files": [Path(p).name for p in paths],
        "remaining_words": summary.remaining_words,
        "confirmed_words": summary.confirmed_words,
        "partial_words": summary.partial_words,
        "unlocked_words": summary.unlocked_words,
        "remaining_segments": summary.remaining_segments,
    }

    previous = next((x for x in reversed(history) if x.get("identity") == identity), None)
    history.append(entry)
    save_json(HISTORY_FILE, history[-500:])
    return entry, previous


def recent_history(limit: int = 50):
    history = load_history(HISTORY_FILE, [])
    return list(reversed(history[-limit:]))


def format_history(limit: int = 50) -> str:
    lines = ["RECENT SNAPSHOTS\n"]
    for entry in recent_history(limit):
        files = ", ".join(entry.get("files", []))
        lines.append(
            f"{entry.get('timestamp','')}  |  remaining {entry.get('remaining_words',0):,} words"
            f"  |  {entry.get('remaining_segments',0):,} segs  |  {files}"
        )
    return "\n".join(lines)
