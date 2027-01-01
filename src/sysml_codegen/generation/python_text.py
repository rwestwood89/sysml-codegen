"""Quote model prose for the literal delimiters already present in Python templates."""

import json


def string_content(text: str) -> str:
    """Content between double quotes, including escapes for physical newlines."""
    return json.dumps(text, ensure_ascii=False)[1:-1]


def doc_content(text: str) -> str:
    """Preserve line layout in triple-quoted docstrings, including in the source."""
    escaped = text.replace("\\", "\\\\").replace("\x00", "\\x00").replace("\r", "\\r")
    if '"""' in escaped:
        escaped = escaped.replace('"', '\\"')
    return escaped
