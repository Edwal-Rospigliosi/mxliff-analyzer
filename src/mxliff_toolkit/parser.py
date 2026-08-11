# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Low-level helpers for reading Phrase/Memsource MXLIFF content."""

import re


def lname(tag: str) -> str:
    """Return an XML tag/attribute name without its namespace prefix."""
    return tag.split("}", 1)[1] if "}" in tag else tag


def attrs_local(elem) -> dict[str, str]:
    """Return element attributes keyed by namespace-free local names."""
    return {lname(k): v for k, v in elem.attrib.items()}


def recursive_text(elem) -> str:
    """Extract visible text recursively, including child tails."""
    if elem is None:
        return ""
    parts = [elem.text or ""]
    for child in elem:
        parts.append(recursive_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def count_words(text: str) -> int:
    """Practical whitespace-token count used by the original application."""
    return len(re.findall(r"\S+", text or ""))


def locked_from_attrs(attrs: dict[str, str]) -> bool:
    """Detect common Phrase/Memsource markers for locked/non-translatable units."""
    return (
        str(attrs.get("locked", "")).lower() == "true"
        or str(attrs.get("translate", "")).lower() == "no"
        or str(attrs.get("locked-by", "")).strip() not in ("", "null", "None")
    )


def match_bucket(attrs: dict[str, str]) -> str:
    """Map Phrase match metadata to the same buckets used by the original app."""
    origin = str(attrs.get("trans-origin", "null")).lower()
    try:
        score = float(attrs.get("score", 0) or 0)
    except Exception:
        score = 0.0

    if origin == "nt":
        return "Non-translatable"
    if score >= 1.005:
        return "Context match"
    if score >= 0.9995:
        return "100%"
    if score >= 0.95:
        return "95–99%"
    if score >= 0.85:
        return "85–94%"
    if score >= 0.75:
        return "75–84%"
    if score >= 0.50:
        return "50–74%"
    return "New / no TM"


def confirmation(attrs: dict[str, str]) -> str:
    """Return Confirmed, Partial, or Unconfirmed from Phrase metadata."""
    try:
        value = int(float(attrs.get("confirmed", 0) or 0))
    except Exception:
        value = 0

    if value >= 2:
        return "Confirmed"
    if value == 1:
        return "Partial"
    return "Unconfirmed"
