from __future__ import annotations

import re


def sentences(text: str) -> list[str]:
    """Split where a sentence end is followed by a space. "€49.90" has none and stays whole."""
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
