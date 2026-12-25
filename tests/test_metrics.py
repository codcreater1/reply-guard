import pytest

from reply_guard.metrics import f1_difference, same_passage, score
from reply_guard.schema import Example, Finding, Parsed

WRONG = "It was handed to the carrier on 19 March."
REPLY = f"Thanks for writing to us today. {WRONG} Let me know if you need anything else at all."


@pytest.fixture
def dirty(order):
    return Example("a", order, "?", REPLY, [Finding("date", WRONG)])


@pytest.fixture
def clean(order):
    return Example("b", order, "?", "All is well.")


def answer(*findings, valid=True):
    return Parsed(list(findings), valid)


def test_perfect_answers(dirty, clean):
    s = score([dirty, clean], [answer(*dirty.findings), answer()])
    assert (s["precision"], s["recall"], s["f1"], s["false_alarm_rate"]) == (1, 1, 1, 0)


def test_saying_nothing_earns_nothing(dirty, clean):
    assert score([dirty, clean], [answer(), answer()])["f1"] == 0


def test_repeating_a_correct_finding_costs_precision(dirty):
    s = score([dirty], [answer(*dirty.findings * 2)])
    assert s["precision"] == 0.5 and s["recall"] == 1


def test_wrong_type_only_counts_when_types_are_ignored(dirty):
    s = score([dirty], [answer(Finding("status", WRONG))])
    assert s["f1"] == 0 and s["f1_ignoring_type"] == 1


def test_a_finding_on_a_correct_reply_is_a_false_alarm(clean):
    s = score([clean], [answer(Finding("item", "All is well."))])
    assert s["false_alarm_rate"] == 1


def test_extra_findings_in_a_flawed_reply_are_counted(dirty, clean):
    greeting = Finding("status", "Thanks for writing to us today.")
    s = score([dirty, clean], [answer(*dirty.findings, greeting), answer()])
    assert s["extra_finding_rate"] == 1 and s["false_alarm_rate"] == 0
    # The right sentence under the wrong name is a different mistake.
    assert score([dirty], [answer(Finding("status", WRONG))])["extra_finding_rate"] == 0


def test_invented_quotes_are_visible(dirty):
    s = score([dirty], [answer(Finding("date", "Handed over on 19 March"))])
    assert s["quotes_verbatim"] == 0


def test_paired_difference(dirty, clean):
    examples = [dirty, clean] * 10
    right = [answer(*e.findings) for e in examples]
    silent = [answer() for _ in examples]
    assert f1_difference(examples, right, silent) == (1, [1, 1])
    assert f1_difference(examples, right, right) == (0, [0, 0])


def test_quote_matching():
    assert same_passage("handed to the carrier on 19 March", WRONG)
    assert same_passage(WRONG.lower(), WRONG)
    assert not same_passage("Thanks for writing to us today.", WRONG)
    assert not same_passage("carrier", WRONG)
    assert not same_passage(REPLY, WRONG)


def test_missing_answers_are_an_error(dirty, clean):
    with pytest.raises(ValueError):
        score([dirty, clean], [answer()])
