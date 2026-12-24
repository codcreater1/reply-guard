import pytest

from reply_guard.errors import find_errors, report
from reply_guard.schema import Example, Finding, Parsed

DATE = Finding("date", "It was handed to the carrier on 19 March.")
ITEM = Finding("item", "You ordered three garden gnomes.")


@pytest.fixture
def example(order):
    reply = f"Hello! {DATE.quote} {ITEM.quote} Have a nice day!"
    return Example("a", order, "?", reply, [DATE, ITEM])


def kinds(example, *findings, valid=True):
    return [(e.kind, e.type) for e in find_errors(example, Parsed(list(findings), valid))]


def test_a_correct_answer_has_no_errors(example):
    assert kinds(example, ITEM, DATE) == []
    assert report([]) == "No errors."


def test_misses_and_false_alarms(example):
    greeting = Finding("status", "Have a nice day!")
    assert kinds(example, DATE, greeting) == [("missed", "item"), ("false alarm", "status")]


def test_a_wrong_name_is_one_error(example):
    assert kinds(example, DATE, Finding("amount", ITEM.quote)) == [("wrong type", "item")]


def test_repeating_a_finding_is_a_false_alarm(example):
    assert kinds(example, DATE, DATE, ITEM) == [("false alarm", "date")]


def test_an_unreadable_answer_misses_everything(example):
    assert kinds(example, valid=False) == [("missed", "date"), ("missed", "item")]


def test_invented_quotes_are_pointed_out(example):
    invented = Finding("policy", "You have ninety days to return it.")
    errors = find_errors(example, Parsed([DATE, ITEM, invented], True))
    assert "not in the reply" in report(errors)


def test_the_most_common_problem_comes_first(example):
    no_date = find_errors(example, Parsed([ITEM], True))
    no_item = find_errors(example, Parsed([DATE], True))
    text = report(no_item + no_date * 2)
    assert text.startswith("missed, date: 2") and "missed, item: 1" in text
