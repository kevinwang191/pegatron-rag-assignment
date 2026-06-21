"""Text normalization and cleaning."""

import re


def clean_text(text: str) -> str:
    """Collapse excessive whitespace and strip leading/trailing space."""
    if not text:
        return ""

    cleaned = re.sub(r"[ \t]+", " ", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
