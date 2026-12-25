"""Scoring. Works on findings only, so every system is judged by the same code."""

from __future__ import annotations

import random
import re
from collections import Counter
from dataclasses import dataclass

from reply_guard.schema import TYPES, Example, Finding, Parsed


def _tokens(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def same_passage(predicted: str, gold: str) -> bool:
    """Whether a quote would lead a reader to the gold sentence.

    A fragment of the sentence counts. Quoting the whole reply does not: overlap is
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


def _has_extra(example: Example, answer: Parsed) -> bool:
    """Whether any finding points at a sentence that is fine. A wrong type does not count."""
    right_sentence = match(answer.findings, example.findings, typed=False)
    return len(answer.findings) > len(right_sentence)


def _interval(rows: list[tuple[Example, Parsed]], samples: int = 1000) -> list[float]:
    """95 % bootstrap interval for F1, resampling whole replies."""
    rng = random.Random(0)
    per_reply = [_count([row]) for row in rows]
    scores = []
    for _ in range(samples):
        drawn = rng.choices(per_reply, k=len(per_reply))
        scores.append(
            Counts(
                sum(c.hit for c in drawn),
                sum(c.predicted for c in drawn),
                sum(c.gold for c in drawn),
            ).f1
        )
    scores.sort()
    return [round(scores[int(samples * 0.025)], 3), round(scores[int(samples * 0.975)], 3)]


def f1_difference(
    examples: list[Example], a: list[Parsed], b: list[Parsed], samples: int = 1000
) -> tuple[float, list[float]]:
    """F1 of ``a`` minus F1 of ``b`` with a paired 95 % bootstrap interval.

    Both systems are resampled on the same replies, so a hard reply counts against both. This
    can separate systems whose own intervals overlap.
    """
    counts = [(_count([(e, x)]), _count([(e, y)])) for e, x, y in zip(examples, a, b, strict=True)]

    def difference(drawn: list[tuple[Counts, Counts]]) -> float:
        first, second = (
            Counts(sum(c.hit for c in s), sum(c.predicted for c in s), sum(c.gold for c in s)).f1
            for s in zip(*drawn, strict=True)
        )
        return first - second

    rng = random.Random(0)
    drawn = sorted(difference(rng.choices(counts, k=len(counts))) for _ in range(samples))
    low, high = drawn[int(samples * 0.025)], drawn[int(samples * 0.975)]
    return round(difference(counts), 3), [round(low, 3), round(high, 3)]


def score(examples: list[Example], answers: list[Parsed]) -> dict:
    if len(examples) != len(answers) or not examples:
        raise ValueError(f"{len(examples)} replies but {len(answers)} answers")
    rows = list(zip(examples, answers, strict=True))
    total = _count(rows)
    clean = [p for e, p in rows if not e.findings]
    flawed = [(e, p) for e, p in rows if e.findings]
    quotes = [(f.quote, e.reply) for e, p in rows for f in p.findings]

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
        "replies": len(rows),
        "precision": round(total.precision, 3),
        "recall": round(total.recall, 3),
        "f1": round(total.f1, 3),
        "f1_95ci": _interval(rows),
        # The right sentence, whatever type it was given.
        "f1_ignoring_type": round(_count(rows, typed=False).f1, 3),
        # Correct replies that were flagged anyway: each one is a customer kept waiting.
        "false_alarm_rate": round(sum(bool(p.findings) for p in clean) / len(clean), 3)
        if clean
        else None,
        # Flawed replies where a sound sentence was flagged as well. False alarms on correct
        # replies alone make a system look better than its users would find it.
        "extra_finding_rate": round(sum(_has_extra(e, p) for e, p in flawed) / len(flawed), 3)
        if flawed
        else None,
        "valid_json": round(sum(p.valid for p in answers) / len(answers), 3),
        "quotes_verbatim": round(sum(q in r for q, r in quotes) / len(quotes), 3)
        if quotes
        else None,
        "per_type": per_type,
    }
