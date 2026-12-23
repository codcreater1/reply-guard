from datetime import date

import pytest

from audit_lora.schema import Example, Facts, Finding, dump_findings, parse_findings

FACTS = Facts("Acme", "IT", date(2026, 7, 6), date(2026, 8, 14), 29, 232, 88)


def test_monday_to_friday_period_counts_whole_weeks():
    assert FACTS.weeks == 6


def test_example_survives_a_round_trip():
    example = Example("x", FACTS, "Çalıştım.", [Finding("hours", "Çalıştım.")])
    assert Example.from_json(example.to_json()) == example


def test_findings_survive_a_round_trip():
    findings = [Finding("role", 'I "hired" two people.')]
    assert parse_findings(dump_findings(findings)).findings == findings


def test_fenced_json_is_accepted():
    parsed = parse_findings('Sure:\n```json\n{"inconsistencies": []}\n```')
    assert parsed.valid and parsed.findings == []


@pytest.mark.parametrize(
    "text",
    [
        "",
        "no problems found",
        "}{",
        '{"inconsistencies": null}',
        '{"inconsistencies": ["a string"]}',
        '{"inconsistencies": [{"type": "mood", "quote": "x"}]}',
        '{"inconsistencies": [{"type": "hours", "quote": " "}]}',
        '{"inconsistencies": [{"type": "hours", "quote": "cut o',
    ],
)
def test_anything_else_is_invalid_rather_than_an_exception(text):
    assert not parse_findings(text).valid
