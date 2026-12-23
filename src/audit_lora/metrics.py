"""Scoring. Works on findings only, so every system is judged by the same code."""

from __future__ import annotations

import random
import re
from collections import Counter
from dataclasses import dataclass

from audit_lora.schema import TYPES, Example, Finding, Parsed


def _tokens(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def same_passage(predicted: str, gold: str) -> bool:
    """Whether a quote would lead a reader to the gold sentence.

    A fragment of the sentence counts. Quoting the whole report does not: overlap is
    measured in both directions.
    """
    p, g = _tokens(predicted), _tokens(gold)
    if len(p) >= 2 and f" {' '.join(p)} " in f" {' '.join(g)} ":
        return True
    shared = sum((Counter(p) & Counter(g)).values())
    return bool(shared) and 2 * shared / (len(p) + len(g)) >= 0.7


def match(
    predicted: list[Finding], gold: list[Finding], *, typed: bool = True
) -> list[tuple[Finding, Finding]]:
    """Pair predictions with gold findings, each used at most once."""
    pairs, free = [], list(gold)
    for p in predicted:
        for g in free:
            if (p.type == g.type or not typed) and same_passage(p.quote, g.quote):
                pairs.append((p, g))
                free.remove(g)
                break
    return pairs


@dataclass(frozen=True)
class Counts:
    hit: int = 0
    predicted: int = 0
    gold: int = 0

    @property
    def precision(self) -> float:
        return self.hit / self.predicted if self.predicted else 0.0

    @property
    def recall(self) -> float:
        return self.hit / self.gold if self.gold else 0.0

    @property
    def f1(self) -> float:
        total = self.predicted + self.gold
        return 2 * self.hit / total if total else 0.0


def _count(rows: list[tuple[Example, Parsed]], *, typed: bool = True) -> Counts:
    return Counts(
        sum(len(match(p.findings, e.findings, typed=typed)) for e, p in rows),
        sum(len(p.findings) for _, p in rows),
        sum(len(e.findings) for e, _ in rows),
    )


def _interval(rows: list[tuple[Example, Parsed]], samples: int = 1000) -> list[float]:
    """95 % bootstrap interval for F1, resampling whole reports."""
    rng = random.Random(0)
    per_report = [_count([row]) for row in rows]
    scores = []
    for _ in range(samples):
        drawn = rng.choices(per_report, k=len(per_report))
        scores.append(
            Counts(
                sum(c.hit for c in drawn),
                sum(c.predicted for c in drawn),
                sum(c.gold for c in drawn),
            ).f1
        )
    scores.sort()
    return [round(scores[int(samples * 0.025)], 3), round(scores[int(samples * 0.975)], 3)]


def score(examples: list[Example], answers: list[Parsed]) -> dict:
    if len(examples) != len(answers) or not examples:
        raise ValueError(f"{len(examples)} reports but {len(answers)} answers")
    rows = list(zip(examples, answers, strict=True))
    total = _count(rows)
    clean = [p for e, p in rows if not e.findings]
    quotes = [(f.quote, e.report) for e, p in rows for f in p.findings]

    per_type = {}
    for t in TYPES:
        hits = sum(sum(g.type == t for _, g in match(p.findings, e.findings)) for e, p in rows)
        counts = Counts(
            hits,
            sum(f.type == t for _, p in rows for f in p.findings),
            sum(f.type == t for e, _ in rows for f in e.findings),
        )
        per_type[t] = {
            "precision": round(counts.precision, 3),
            "recall": round(counts.recall, 3),
            "f1": round(counts.f1, 3),
            "gold": counts.gold,
        }

    return {
        "reports": len(rows),
        "precision": round(total.precision, 3),
        "recall": round(total.recall, 3),
        "f1": round(total.f1, 3),
        "f1_95ci": _interval(rows),
        # The right sentence, whatever type it was given.
        "f1_ignoring_type": round(_count(rows, typed=False).f1, 3),
        # Clean reports with at least one finding: what a coordinator would stop trusting.
        "false_alarm_rate": round(sum(bool(p.findings) for p in clean) / len(clean), 3)
        if clean
        else None,
        "valid_json": round(sum(p.valid for p in answers) / len(answers), 3),
        "quotes_verbatim": round(sum(q in r for q, r in quotes) / len(quotes), 3)
        if quotes
        else None,
        "per_type": per_type,
    }
