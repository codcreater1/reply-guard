import random
import re
from pathlib import Path

import pytest

from audit_lora import banks
from audit_lora.cli import load
from audit_lora.generate import SPLITS, WEEKS_PER_MONTH, _duration, make_facts, make_split
from audit_lora.schema import TYPES

CHALLENGE = load(Path(__file__).parents[1] / "data" / "challenge.jsonl")


def _strings(node):
    if isinstance(node, dict):
        return {s for v in node.values() for s in _strings(v)}
    return set(node)


def test_same_seed_same_data():
    assert make_split("valid", 20, 1) == make_split("valid", 20, 1)
    assert make_split("valid", 20, 1) != make_split("valid", 20, 2)


@pytest.mark.parametrize(
    "bank",
    [banks.SUBJECTS, banks.COMPANIES, banks.FILLER, banks.CLAIMS, banks.ROLE_FALSE,
     banks.DISTRACTORS],
)  # fmt: skip
def test_splits_share_no_material(bank):
    train, valid, test = (_strings(bank[s]) for s in SPLITS)
    assert not train & valid and not train & test and not valid & test


@pytest.mark.parametrize("split", SPLITS)
def test_every_quote_is_in_its_report_once(split):
    for example in make_split(split, 300, 3):
        for finding in example.findings:
            assert example.report.count(finding.quote) == 1
            assert finding.type in TYPES


def test_every_type_and_clean_reports_occur():
    examples = make_split("train", 500, 3)
    assert {f.type for e in examples for f in e.findings} == set(TYPES)
    assert 0.35 < sum(not e.findings for e in examples) / 500 < 0.55


def test_durations_leave_a_gap_between_true_and_false():
    rng = random.Random(0)
    words = "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    words = (words + "fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()
    for _ in range(2000):
        facts = make_facts(rng, "train")
        for true in (True, False):
            number, unit = re.match(r"(\S+) (.*?)s?$", _duration(rng, facts, true)).groups()
            value = int(number) if number.isdigit() else words.index(number)
            actual = facts.days if unit == "working day" else facts.weeks
            value *= WEEKS_PER_MONTH if unit == "month" else 1
            error = abs(value - actual) / actual
            assert error <= 0.15 if true else error >= 0.4


def test_challenge_quotes_are_verbatim():
    assert len(CHALLENGE) == 30
    assert len({e.id for e in CHALLENGE}) == 30
    for example in CHALLENGE:
        for finding in example.findings:
            assert example.report.count(finding.quote) == 1, example.id
            assert finding.type in TYPES


def test_challenge_companies_are_not_in_training():
    train = {c.split("|")[0] for c in banks.COMPANIES["train"]}
    assert not any(name in e.report + e.facts.company for e in CHALLENGE for name in train)
