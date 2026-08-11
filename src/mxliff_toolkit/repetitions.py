# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Internal repetition and translation-consistency analysis for MXLIFF files."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import unicodedata
import xml.etree.ElementTree as ET

from .parser import attrs_local, count_words, lname, locked_from_attrs, recursive_text


@dataclass(frozen=True)
class SegmentOccurrence:
    """One source/target occurrence from an MXLIFF trans-unit."""

    file: str
    path: str
    segment_id: str
    source: str
    target: str
    locked: bool


@dataclass
class RepetitionGroup:
    """A group of source segments considered repetitions under current options."""

    key: str
    source: str
    occurrences: list[SegmentOccurrence] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.occurrences)

    @property
    def repeated_occurrences(self) -> int:
        return max(0, self.count - 1)

    @property
    def words_per_segment(self) -> int:
        return count_words(self.source)

    @property
    def repeated_words(self) -> int:
        return self.words_per_segment * self.repeated_occurrences

    @property
    def distinct_translations(self) -> list[str]:
        """Return distinct non-empty target texts, whitespace-normalized."""
        seen: dict[str, str] = {}
        for occurrence in self.occurrences:
            target = normalize_whitespace(occurrence.target)
            if not target:
                continue
            seen.setdefault(target, target)
        return list(seen.values())

    @property
    def translation_count(self) -> int:
        return len(self.distinct_translations)

    @property
    def inconsistent(self) -> bool:
        return self.translation_count > 1


@dataclass(frozen=True)
class RepetitionOptions:
    ignore_locked: bool = True
    ignore_case: bool = False
    ignore_punctuation: bool = False
    minimum_occurrences: int = 2
    only_inconsistent: bool = False


def normalize_whitespace(text: str) -> str:
    """Collapse runs of whitespace and strip surrounding whitespace."""
    return " ".join((text or "").split())


def _remove_punctuation(text: str) -> str:
    """Remove Unicode punctuation while retaining letters, numbers, symbols and spaces."""
    return "".join(ch for ch in text if not unicodedata.category(ch).startswith("P"))


def normalize_source(
    text: str,
    *,
    ignore_case: bool = False,
    ignore_punctuation: bool = False,
) -> str:
    """Normalize source text for repetition matching."""
    normalized = normalize_whitespace(text)
    if ignore_punctuation:
        normalized = normalize_whitespace(_remove_punctuation(normalized))
    if ignore_case:
        normalized = normalized.casefold()
    return normalized


def extract_occurrences(path: str | Path) -> list[SegmentOccurrence]:
    """Extract source/target occurrences from one MXLIFF file."""
    path = Path(path)
    root = ET.parse(path).getroot()
    output: list[SegmentOccurrence] = []

    for tu in root.iter():
        if lname(tu.tag) != "trans-unit":
            continue

        attrs = attrs_local(tu)
        source_elem = None
        target_elem = None
        for child in tu:
            local = lname(child.tag)
            if local == "source":
                source_elem = child
            elif local == "target":
                target_elem = child

        source = normalize_whitespace(recursive_text(source_elem))
        target = normalize_whitespace(recursive_text(target_elem))
        if not source:
            continue

        segment_id = str(attrs.get("id", tu.attrib.get("id", "")))
        output.append(
            SegmentOccurrence(
                file=path.name,
                path=str(path),
                segment_id=segment_id,
                source=source,
                target=target,
                locked=locked_from_attrs(attrs),
            )
        )

    return output


def analyze_repetitions(
    paths: list[str | Path],
    options: RepetitionOptions | None = None,
) -> list[RepetitionGroup]:
    """Analyze repetitions across one or more MXLIFF files."""
    options = options or RepetitionOptions()
    groups: dict[str, RepetitionGroup] = {}

    for path in paths:
        for occurrence in extract_occurrences(path):
            if options.ignore_locked and occurrence.locked:
                continue

            key = normalize_source(
                occurrence.source,
                ignore_case=options.ignore_case,
                ignore_punctuation=options.ignore_punctuation,
            )
            if not key:
                continue

            if key not in groups:
                groups[key] = RepetitionGroup(key=key, source=occurrence.source)
            groups[key].occurrences.append(occurrence)

    minimum = max(2, int(options.minimum_occurrences or 2))
    result = [group for group in groups.values() if group.count >= minimum]
    if options.only_inconsistent:
        result = [group for group in result if group.inconsistent]

    return sorted(
        result,
        key=lambda group: (
            not group.inconsistent,
            -group.count,
            group.source.casefold(),
        ),
    )


def repetition_summary(groups: list[RepetitionGroup]) -> dict[str, int | float]:
    """Return useful aggregate figures for a set of repetition groups."""
    repeated_occurrences = sum(group.repeated_occurrences for group in groups)
    repeated_words = sum(group.repeated_words for group in groups)
    inconsistent_groups = sum(1 for group in groups if group.inconsistent)
    total_occurrences = sum(group.count for group in groups)
    return {
        "groups": len(groups),
        "occurrences": total_occurrences,
        "repeated_occurrences": repeated_occurrences,
        "repeated_words": repeated_words,
        "inconsistent_groups": inconsistent_groups,
    }
