from datetime import date

import pytest

from audit_lora.metrics import same_passage, score
from audit_lora.schema import Example, Facts, Finding, Parsed

FACTS = Facts("Acme Ltd", "IT", date(2026, 7, 6), date(2026, 8, 14), 30, 240, 88)
WRONG = "Over the four months I spent here I learned a lot."
REPORT = f"I like databases and I like tests. {WRONG} My supervisor was patient with me."
DIRTY = Example("a", FACTS, REPORT, [Finding("duration", WRONG)])
CLEAN = Example("b", FACTS, "All was well.")


def answer(*findings, valid=True):
    return Parsed(list(findings), valid)


def test_perfect_answers():
    s = score([DIRTY, CLEAN], [answer(*DIRTY.findings), answer()])
    assert (s["precision"], s["recall"], s["f1"], s["false_alarm_rate"]) == (1, 1, 1, 0)


def test_saying_nothing_earns_nothing():
    assert score([DIRTY, CLEAN], [answer(), answer()])["f1"] == 0


def test_repeating_a_correct_finding_costs_precision():
    s = score([DIRTY], [answer(*DIRTY.findings * 2)])
    assert s["precision"] == 0.5 and s["recall"] == 1


def test_wrong_type_only_counts_when_types_are_ignored():
    s = score([DIRTY], [answer(Finding("hours", WRONG))])
    assert s["f1"] == 0 and s["f1_ignoring_type"] == 1


def test_a_finding_on_a_clean_report_is_a_false_alarm():
    assert score([CLEAN], [answer(Finding("role", "All was well."))])["false_alarm_rate"] == 1


def test_invented_quotes_are_visible():
    s = score([DIRTY], [answer(Finding("duration", "Over the four months here"))])
    assert s["quotes_verbatim"] == 0


def test_quote_matching():
    assert same_passage("four months I spent here", WRONG)
    assert same_passage(WRONG.lower(), WRONG)
    assert not same_passage("My supervisor was patient with me.", WRONG)
    assert not same_passage("four", WRONG)
    assert not same_passage(REPORT, WRONG)


def test_missing_answers_are_an_error():
    with pytest.raises(ValueError):
        score([DIRTY, CLEAN], [answer()])
