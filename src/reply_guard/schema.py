"""The data that crosses every boundary: an order and a reply in, findings out."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date

TYPES = ("status", "date", "amount", "policy", "item", "action")
STATUSES = ("processing", "shipped", "delivered", "cancelled")


@dataclass(frozen=True)
class Order:
    """What the shop's database says. Money is in cents: floats do not compare exactly."""

    order_id: str
    quantity: int
    item: str
    total: int
    shipping: int
    status: str
    ordered: date
    shipped: date | None
    delivery: date | None  # expected, or actual once the status is "delivered"
    return_days: int
    warranty_months: int
    refund: int = 0
    voucher_percent: int = 0
    replacement: bool = False


@dataclass(frozen=True)
class Finding:
    type: str
    quote: str


@dataclass(frozen=True)
class Example:
    id: str
    order: Order
    question: str
    reply: str
    findings: list[Finding] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, default=date.isoformat)

    @classmethod
    def from_json(cls, line: str) -> Example:
        raw = json.loads(line)
        order = raw["order"]
        for name in ("ordered", "shipped", "delivery"):
            if order[name]:
                order[name] = date.fromisoformat(order[name])
        findings = [Finding(**f) for f in raw["findings"]]
        return cls(raw["id"], Order(**order), raw["question"], raw["reply"], findings)


@dataclass(frozen=True)
class Parsed:
    """A model answer after parsing. ``valid`` is False when it was not the agreed JSON."""

    findings: list[Finding]
    valid: bool


def dump_findings(findings: list[Finding]) -> str:
    return json.dumps({"contradictions": [asdict(f) for f in findings]}, ensure_ascii=False)


def parse_findings(text: str) -> Parsed:
    """Read a model's answer. Never raises: a bad answer is a result to be counted.

    Code fences and surrounding chatter are tolerated, because a hosted model that
    adds them has still answered. Unknown types and malformed entries are not.
    """
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        return Parsed([], False)
    try:
        items = json.loads(text[start : end + 1])["contradictions"]
        findings = [Finding(i["type"], i["quote"].strip()) for i in items]
    except (ValueError, KeyError, TypeError, AttributeError):
        return Parsed([], False)
    if any(f.type not in TYPES or not f.quote for f in findings):
        return Parsed([], False)
    return Parsed(findings, True)
