"""List what a system got wrong, sentence by sentence.

A score says how often a system fails. Improving it needs the sentences: ten missed dates that
are all written as "two weeks later" call for a different fix than ten random ones.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from reply_guard.metrics import match
from reply_guard.schema import Example, Finding, Parsed


@dataclass(frozen=True)
class Error:
    kind: str  # "missed", "false alarm" or "wrong type"
    example_id: str
    type: str
    quote: str
    note: str = ""


def find_errors(example: Example, answer: Parsed) -> list[Error]:
    if not answer.valid:
        note = "no valid answer"
        return [Error("missed", example.id, g.type, g.quote, note) for g in example.findings]
    exact = match(answer.findings, example.findings)
    extra = _without(answer.findings, [p for p, _ in exact])
    missed = _without(example.findings, [g for _, g in exact])
    # The right sentence under the wrong name is one mistake, not a miss plus a false alarm.
    renamed = match(extra, missed, typed=False)
    errors = [
        Error("wrong type", example.id, g.type, g.quote, f"called it {p.type}") for p, g in renamed
    ]
    errors += [
        Error("missed", example.id, g.type, g.quote)
        for g in _without(missed, [g for _, g in renamed])
    ]
    for p in _without(extra, [p for p, _ in renamed]):
        note = "" if p.quote in example.reply else "quote is not in the reply"
        errors.append(Error("false alarm", example.id, p.type, p.quote, note))
    return errors


def _without(findings: list[Finding], used: list[Finding]) -> list[Finding]:
    """Remove each used finding once. A system may repeat itself, and repeats are errors."""
    rest = list(findings)
    for finding in used:
        rest.remove(finding)
    return rest


def report(errors: list[Error]) -> str:
    if not errors:
        return "No errors."
    lines = []
    for (kind, type_), count in Counter((e.kind, e.type) for e in errors).most_common():
        lines.append(f"\n{kind}, {type_}: {count}")
        for e in errors:
            if (e.kind, e.type) == (kind, type_):
                lines.append(f"  {e.example_id}: {e.quote}" + (f"  [{e.note}]" if e.note else ""))
    return "\n".join(lines).strip()
