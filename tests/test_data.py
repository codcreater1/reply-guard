import random
import re
from datetime import date
from pathlib import Path

import pytest

from reply_guard import banks
from reply_guard.cli import load
from reply_guard.generate import (
    SPLITS,
    make_order,
    make_split,
    write_date,
    write_days,
    write_money,
    write_months,
    wrong_date,
    wrong_money,
)
from reply_guard.schema import TYPES
from reply_guard.text import sentences

CHALLENGE = load(Path(__file__).parents[1] / "data" / "challenge.jsonl")


def _strings(node):
    if isinstance(node, dict):
        return {s for v in node.values() for s in _strings(v)}
    return set(node)


def test_same_seed_same_data():
    assert make_split("valid", 20, 1) == make_split("valid", 20, 1)
    assert make_split("valid", 20, 1) != make_split("valid", 20, 2)


@pytest.mark.parametrize("name", ["ITEMS", "OPENINGS", "CLOSINGS", "QUESTIONS", "CLAIMS", "STATUS",
                                  "ACTIONS", "DISTRACTORS"])  # fmt: skip
def test_splits_share_no_material(name):
    train, valid, test = (_strings(getattr(banks, name)[s]) for s in SPLITS)
    assert not train & valid and not train & test and not valid & test


@pytest.mark.parametrize("split", SPLITS)
def test_every_finding_quotes_exactly_one_sentence(split):
    for example in make_split(split, 400, 3):
        parts = sentences(example.reply)
        for finding in example.findings:
            assert parts.count(finding.quote) == 1
            assert finding.type in TYPES


def test_types_are_balanced_and_correct_replies_common():
    examples = make_split("train", 1000, 3)
    counts = [sum(f.type == t for e in examples for f in e.findings) for t in TYPES]
    assert min(counts) > 0.7 * max(counts)
    assert 0.4 < sum(not e.findings for e in examples) / 1000 < 0.55


def test_orders_make_sense():
    rng = random.Random(0)
    for _ in range(500):
        order, _ = make_order(rng, "train")
        assert order.refund <= order.total and order.shipping < order.total
        assert (order.shipped is None) == (order.status in ("processing", "cancelled"))
        assert (order.delivery is None) == (order.status == "cancelled")
        if order.shipped:
            assert order.ordered < order.shipped < order.delivery


def test_wrong_values_are_clearly_wrong():
    rng = random.Random(0)
    for _ in range(500):
        day, cents = date(2026, 5, 5), rng.randint(390, 50000)
        assert abs((wrong_date(rng, day) - day).days) >= 2
        assert abs(wrong_money(rng, cents) - cents) >= 0.1 * cents or cents < 700


def test_values_are_written_in_several_ways():
    rng = random.Random(0)
    day = date(2026, 3, 9)
    assert {"9 March", "March 9", "2026-03-09"} <= {write_date(rng, day) for _ in range(200)}
    assert {"€50", "50.00 EUR"} <= {write_money(rng, 5000) for _ in range(200)}
    assert {"14 days", "two weeks"} <= {write_days(rng, 14) for _ in range(200)}
    assert {"24 months", "two years"} <= {write_months(rng, 24) for _ in range(200)}
    assert "one year" in {write_months(rng, 12) for _ in range(200)}


def test_challenge_labels_quote_the_reply():
    assert len(CHALLENGE) == len({e.id for e in CHALLENGE}) == 50
    for example in CHALLENGE:
        parts = sentences(example.reply)
        for finding in example.findings:
            assert parts.count(finding.quote) == 1, example.id
            assert finding.type in TYPES


def test_challenge_products_are_not_in_training():
    known = {form for item in banks.ITEMS["train"] for form in item.split("|")}
    for example in CHALLENGE:
        assert not any(re.search(rf"\b{k}\b", example.reply + example.order.item) for k in known)
