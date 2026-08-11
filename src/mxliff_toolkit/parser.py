import re


def lname(tag):
    return tag.split("}", 1)[1] if "}" in tag else tag


def attrs_local(elem):
    return {lname(k): v for k, v in elem.attrib.items()}


def recursive_text(elem):
    if elem is None:
        return ""
    parts = [elem.text or ""]
    for child in elem:
        parts.append(recursive_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def count_words(text):
    """Count whitespace-separated words."""
    return len(re.findall(r"\S+", text or ""))


def locked_from_attrs(a):
    return (
        str(a.get("locked", "")).lower() == "true"
        or str(a.get("translate", "")).lower() == "no"
        or str(a.get("locked-by", "")).strip() not in ("", "null", "None")
    )


def match_bucket(a):
    origin = str(a.get("trans-origin", "null")).lower()

    try:
        score = float(a.get("score", 0) or 0)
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


def confirmation(a):
    try:
        c = int(float(a.get("confirmed", 0) or 0))
    except Exception:
        c = 0

    if c >= 2:
        return "Confirmed"
    if c == 1:
        return "Partial"

    return "Unconfirmed"