# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""MXLIFF statistics engine, independent of the GUI."""

from pathlib import Path
import xml.etree.ElementTree as ET

from .constants import MATCH_BUCKET_ORDER
from .models import BucketStats, FileStatistics
from .parser import (
    attrs_local,
    confirmation,
    count_words,
    lname,
    locked_from_attrs,
    match_bucket,
    recursive_text,
)


def _new_buckets() -> dict[str, BucketStats]:
    return {name: BucketStats() for name in MATCH_BUCKET_ORDER}


def analyze_file(path: str | Path) -> FileStatistics:
    """Analyze one MXLIFF file and return workload/match statistics."""
    path = Path(path)
    root = ET.parse(path).getroot()

    result = FileStatistics.for_path(path)
    result.buckets = _new_buckets()

    for tu in root.iter():
        if lname(tu.tag) != "trans-unit":
            continue

        attrs = attrs_local(tu)
        result.total_segments += 1

        source = None
        for child in tu:
            if lname(child.tag) == "source":
                source = child
                break

        words = count_words(recursive_text(source))
        is_locked = locked_from_attrs(attrs)

        if is_locked:
            result.locked_segments += 1
            result.locked_words += words
            continue

        result.unlocked_segments += 1
        result.unlocked_words += words

        state = confirmation(attrs)
        bucket_name = match_bucket(attrs)
        bucket = result.buckets.setdefault(bucket_name, BucketStats())
        bucket.segments += 1
        bucket.words += words

        if state == "Confirmed":
            result.confirmed_segments += 1
            result.confirmed_words += words
        elif state == "Partial":
            result.partial_segments += 1
            result.partial_words += words
        else:
            result.remaining_segments += 1
            result.remaining_words += words
            bucket.remaining_segments += 1
            bucket.remaining_words += words

    return result


def combine(results: list[FileStatistics], label: str = "TOTAL") -> FileStatistics:
    """Combine multiple file statistics into one summary object."""
    total = FileStatistics(file=label)
    total.buckets = _new_buckets()

    numeric_fields = (
        "total_segments",
        "locked_segments",
        "locked_words",
        "unlocked_segments",
        "unlocked_words",
        "confirmed_segments",
        "partial_segments",
        "remaining_segments",
        "confirmed_words",
        "partial_words",
        "remaining_words",
    )

    for result in results:
        for field_name in numeric_fields:
            setattr(total, field_name, getattr(total, field_name) + getattr(result, field_name))
        for bucket_name, bucket in result.buckets.items():
            total.buckets.setdefault(bucket_name, BucketStats()).add(bucket)

    return total
