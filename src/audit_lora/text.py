from __future__ import annotations

import re


def sentences(report: str) -> list[str]:
    """Split on sentence ends, keeping legal forms such as "Sp. z o.o." and "S.A." whole."""
    parts = re.split(r"(?<!Sp\.)(?<!o\.o\.)(?<!S\.A\.)(?<=[.!?])\s+|\n+", report)
    return [p.strip() for p in parts if p and p.strip()]
