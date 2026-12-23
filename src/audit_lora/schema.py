"""The data that crosses every boundary: facts in, findings out."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date

TYPES = ("duration", "hours", "dates", "employer", "role")


@dataclass(frozen=True)
class Facts:
    """What the documents established. Mirrors the reviewer's fact sheet."""

    company: str
    department: str
    start: date
    end: date
    days: int
    hours: int
    score: int

    @property
    def weeks(self) -> int:
        """Calendar weeks, counting a Monday-to-Friday week as a whole one."""
        return round(((self.end - self.start).days + 1) / 7)


@dataclass(frozen=True)
class Finding:
    type: str
    quote: str


@dataclass(frozen=True)
class Example:
    id: str
    facts: Facts
    report: str
    findings: list[Finding] = field(default_factory=list)

    def to_json(self) -> str:
        raw = asdict(self)
        raw["facts"]["start"] = self.facts.start.isoformat()
        raw["facts"]["end"] = self.facts.end.isoformat()
        return json.dumps(raw, ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> Example:
        raw = json.loads(line)
        facts = raw["facts"]
        facts["start"] = date.fromisoformat(facts["start"])
        facts["end"] = date.fromisoformat(facts["end"])
        return cls(
            raw["id"], Facts(**facts), raw["report"], [Finding(**f) for f in raw["findings"]]
        )


@dataclass(frozen=True)
class Parsed:
    """A model answer after parsing. ``valid`` is False when it was not the agreed JSON."""

    findings: list[Finding]
    valid: bool


def dump_findings(findings: list[Finding]) -> str:
    return json.dumps({"inconsistencies": [asdict(f) for f in findings]}, ensure_ascii=False)


def parse_findings(text: str) -> Parsed:
    """Read a model's answer. Never raises: a bad answer is a result to be counted.

    Code fences and surrounding chatter are tolerated, because a hosted model that
    adds them has still answered. Unknown types and malformed entries are not.
    """
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        return Parsed([], False)
    try:
        items = json.loads(text[start : end + 1])["inconsistencies"]
        findings = [Finding(i["type"], i["quote"].strip()) for i in items]
    except (ValueError, KeyError, TypeError, AttributeError):
        return Parsed([], False)
    if any(f.type not in TYPES or not f.quote for f in findings):
        return Parsed([], False)
    return Parsed(findings, True)
