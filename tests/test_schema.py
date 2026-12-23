from dataclasses import replace

import pytest

from reply_guard.record import record_text
from reply_guard.schema import Example, Finding, dump_findings, parse_findings


def test_example_survives_a_round_trip(order):
    for o in (order, replace(order, status="cancelled", shipped=None, delivery=None)):
        example = Example("x", o, "Where is it?", "Es kostet 5 €.", [Finding("amount", "5 €")])
        assert Example.from_json(example.to_json()) == example


def test_findings_survive_a_round_trip():
    findings = [Finding("action", 'I sent a "replacement".')]
    assert parse_findings(dump_findings(findings)).findings == findings


def test_fenced_json_is_accepted():
    parsed = parse_findings('Sure:\n```json\n{"contradictions": []}\n```')
    assert parsed.valid and parsed.findings == []


@pytest.mark.parametrize(
    "text",
    [
        "",
        "no problems found",
        "}{",
        '{"contradictions": null}',
        '{"contradictions": ["a string"]}',
        '{"contradictions": [{"type": "mood", "quote": "x"}]}',
        '{"contradictions": [{"type": "date", "quote": " "}]}',
        '{"contradictions": [{"type": "date", "quote": "cut o',
    ],
)
def test_anything_else_is_invalid_rather_than_an_exception(text):
    assert not parse_findings(text).valid


def test_record_names_what_did_not_happen(order):
    text = record_text(order)
    assert "Refund issued: none" in text and "Expected delivery: 2026-03-09" in text
    text = record_text(replace(order, status="delivered", refund=4990))
    assert "Refund issued: 49.90 EUR" in text and "- Delivered: 2026-03-09" in text
