# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Typed data models used by the analysis engine."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class BucketStats:
    segments: int = 0
    words: int = 0
    remaining_segments: int = 0
    remaining_words: int = 0

    def add(self, other: "BucketStats") -> None:
        self.segments += other.segments
        self.words += other.words
        self.remaining_segments += other.remaining_segments
        self.remaining_words += other.remaining_words


@dataclass
class FileStatistics:
    file: str
    path: str = ""
    total_segments: int = 0
    locked_segments: int = 0
    locked_words: int = 0
    unlocked_segments: int = 0
    unlocked_words: int = 0
    confirmed_segments: int = 0
    partial_segments: int = 0
    remaining_segments: int = 0
    confirmed_words: int = 0
    partial_words: int = 0
    remaining_words: int = 0
    buckets: dict[str, BucketStats] = field(default_factory=dict)

    @classmethod
    def for_path(cls, path: str | Path) -> "FileStatistics":
        p = Path(path)
        return cls(file=p.name, path=str(p))

    @property
    def progress_percent(self) -> float:
        if not self.unlocked_words:
            return 0.0
        done = self.confirmed_words + self.partial_words
        return done / self.unlocked_words * 100.0
