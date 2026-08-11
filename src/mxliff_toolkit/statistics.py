from .constants import MS_NS
from .parser import (
    lname,
    attrs_local,
    recursive_text,
    count_words,
    locked_from_attrs,
    match_bucket,
    confirmation,
)

import xml.etree.ElementTree as ET
from collections import Counter



def analyze_file(path):
    path = Path(path)
    root = ET.parse(path).getroot()

    result = {
        "file": path.name,
        "path": str(path),
        "total_segments": 0,
        "locked_segments": 0,
        "locked_words": 0,
        "unlocked_segments": 0,
        "unlocked_words": 0,
        "confirmed_segments": 0,
        "partial_segments": 0,
        "remaining_segments": 0,
        "confirmed_words": 0,
        "partial_words": 0,
        "remaining_words": 0,
        "buckets": {}
    }

    bucket_names = [
        "Context match", "100%", "95–99%", "85–94%",
        "75–84%", "50–74%", "New / no TM", "Non-translatable"
    ]
    for b in bucket_names:
        result["buckets"][b] = {"segments": 0, "words": 0, "remaining_segments": 0, "remaining_words": 0}

    for tu in root.iter():
        if lname(tu.tag) != "trans-unit":
            continue

        a = attrs_local(tu)
        result["total_segments"] += 1

        source = None
        for child in tu:
            if lname(child.tag) == "source":
                source = child
                break

        words = count_words(recursive_text(source))
        is_locked = locked_from_attrs(a)

        if is_locked:
            result["locked_segments"] += 1
            result["locked_words"] += words
            continue

        result["unlocked_segments"] += 1
        result["unlocked_words"] += words

        state = confirmation(a)
        bucket = match_bucket(a)
        bd = result["buckets"][bucket]
        bd["segments"] += 1
        bd["words"] += words

        if state == "Confirmed":
            result["confirmed_segments"] += 1
            result["confirmed_words"] += words
        elif state == "Partial":
            result["partial_segments"] += 1
            result["partial_words"] += words
        else:
            result["remaining_segments"] += 1
            result["remaining_words"] += words
            bd["remaining_segments"] += 1
            bd["remaining_words"] += words

    return result

def combine(results, label="TOTAL"):
    total = {
        "file": label, "path": "",
        "total_segments": 0, "locked_segments": 0, "locked_words": 0,
        "unlocked_segments": 0, "unlocked_words": 0,
        "confirmed_segments": 0, "partial_segments": 0, "remaining_segments": 0,
        "confirmed_words": 0, "partial_words": 0, "remaining_words": 0,
        "buckets": {}
    }
    keys = [k for k in total if k not in ("file", "path", "buckets")]
    for r in results:
        for k in keys:
            total[k] += r[k]
        for b, d in r["buckets"].items():
            dst = total["buckets"].setdefault(b, {"segments":0,"words":0,"remaining_segments":0,"remaining_words":0})
            for k in dst:
                dst[k] += d[k]
    return total
