"""Seeded generator for synthetic reports with known contradictions."""

from __future__ import annotations

import random
from datetime import date, timedelta

from audit_lora import banks
from audit_lora.schema import Example, Facts, Finding

SPLITS = ("train", "valid", "test")
WEEKS_PER_MONTH = 4.345

_WORDS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty"
).split()
_MONTHS = (
    "January February March April May June July August September October November December"
).split()


def _number(rng: random.Random, n: int) -> str:
    return _WORDS[n] if n < len(_WORDS) and rng.random() < 0.6 else str(n)


def _plural(rng: random.Random, n: int, unit: str) -> str:
    return f"{_number(rng, n)} {unit}{'' if n == 1 else 's'}"


def make_facts(rng: random.Random, split: str) -> Facts:
    weeks = rng.randint(4, 16)
    start = date(2025, 1, 6) + timedelta(weeks=rng.randint(0, 80))
    days = weeks * 5 - rng.choice([0, 0, 0, 1, 1, 2, 3])
    return Facts(
        company=rng.choice(banks.COMPANIES[split]).replace("|", " "),
        department=rng.choice(banks.SUBJECTS[split])[0],
        start=start,
        end=start + timedelta(weeks=weeks, days=-3),
        days=days,
        hours=days * rng.choice([6, 7, 8]),
        score=rng.randint(60, 100),
    )


def _duration(rng: random.Random, facts: Facts, true: bool) -> str:
    """A length in weeks, months or working days.

    False values miss by a wide margin and true ones are close, so every label is one a
    careful reader would agree with. The space between is never generated.
    """
    options = []
    if true:
        options.append(_plural(rng, facts.weeks, "week"))
        options.append(_plural(rng, facts.days, "working day"))
        months = round(facts.weeks / WEEKS_PER_MONTH)
        if abs(months * WEEKS_PER_MONTH - facts.weeks) <= 0.6:
            options.append(_plural(rng, months, "month"))
    else:

        def wrong(value: float, actual: float, margin: float) -> bool:
            return abs(value - actual) >= max(margin, 0.4 * actual)

        weeks = [w for w in range(2, 27) if wrong(w, facts.weeks, 3)]
        months = [m for m in range(1, 13) if wrong(m * WEEKS_PER_MONTH, facts.weeks, 4)]
        days = [d for d in range(10, 131, 5) if wrong(d, facts.days, 12)]
        options.append(_plural(rng, rng.choice(weeks), "week"))
        options.append(_plural(rng, rng.choice(months), "month"))
        options.append(_plural(rng, rng.choice(days), "working day"))
    return rng.choice(options)


def _hours(rng: random.Random, facts: Facts, true: bool) -> str:
    if true:
        return str(facts.hours)
    wrong = [h for h in range(80, 1000, 10) if abs(h - facts.hours) >= 0.25 * facts.hours]
    return str(rng.choice(wrong))


def _month(rng: random.Random, actual: date, true: bool) -> str:
    index = actual.month - 1
    if not true:
        index = (index + rng.randint(2, 10)) % 12
    return _MONTHS[index]


def _company(rng: random.Random, facts: Facts, split: str, true: bool) -> str:
    if true:
        return rng.choice([facts.company, _short_name(facts.company, split)])
    return _other_company(rng, facts, split)


def _short_name(company: str, split: str) -> str:
    return next(c.split("|")[0] for c in banks.COMPANIES[split] if c.replace("|", " ") == company)


def _other_company(rng: random.Random, facts: Facts, split: str) -> str:
    others = [c for c in banks.COMPANIES[split] if c.replace("|", " ") != facts.company]
    return rng.choice(others).split("|")[0]


def make_example(rng: random.Random, split: str, example_id: str) -> Example:
    facts = make_facts(rng, split)
    department, task, tool, person, problem = next(
        s for s in banks.SUBJECTS[split] if s[0] == facts.department
    )
    words = dict(department=department, task=task, tool=tool, person=person, problem=problem)

    def fill(template: str, **extra: str) -> str:
        text = template.format(**words, **extra)
        return text[0].upper() + text[1:]

    values = {
        "duration": lambda true: _duration(rng, facts, true),
        "hours": lambda true: _hours(rng, facts, true),
        "start": lambda true: _month(rng, facts.start, true),
        "end": lambda true: _month(rng, facts.end, true),
        "employer": lambda true: _company(rng, facts, split, true),
    }

    wrong_count = rng.choices([0, 1, 2, 3], weights=[45, 33, 16, 6])[0]
    # One slot each, so a report never contradicts itself about its own dates.
    topics = ["duration", "hours", rng.choice(["start", "end"]), "employer", "role"]
    rng.shuffle(topics)
    wrong, rest = topics[:wrong_count], topics[wrong_count:]

    claims: list[tuple[str, str | None]] = []
    for topic in wrong:
        if topic == "role":
            claims.append((fill(rng.choice(banks.ROLE_FALSE[split])), "role"))
        else:
            template = rng.choice(banks.CLAIMS[split][topic])
            label = "dates" if topic in ("start", "end") else topic
            claims.append((fill(template, v=values[topic](False)), label))
    for topic in rest[: rng.randint(1, 3)]:
        if topic != "role":
            template = rng.choice(banks.CLAIMS[split][topic])
            claims.append((fill(template, v=values[topic](True)), None))
    for template in rng.sample(banks.DISTRACTORS[split], rng.randint(1, 3)):
        extra = dict(
            years=_number(rng, rng.randint(3, 15)),
            # At most three: "the first five weeks" would be false in a four-week placement.
            small=_number(rng, rng.randint(2, 3)),
            many=_number(rng, rng.randint(5, 11)),
            othermonth=rng.choice(_MONTHS),
            other=_other_company(rng, facts, split),
        )
        claims.append((fill(template, **extra), None))

    filler = rng.sample(banks.FILLER[split], rng.randint(4, min(9, len(banks.FILLER[split]))))
    sentences: list[tuple[str, str | None]] = claims + [(fill(f), None) for f in filler]
    rng.shuffle(sentences)

    paragraphs, i = [], 0
    while i < len(sentences):
        size = rng.randint(2, 5)
        paragraphs.append(" ".join(text for text, _ in sentences[i : i + size]))
        i += size

    # Findings in reading order: one canonical answer per report.
    findings = [Finding(label, text) for text, label in sentences if label]
    return Example(example_id, facts, "\n\n".join(paragraphs), findings)


def make_split(split: str, size: int, seed: int) -> list[Example]:
    rng = random.Random(f"{seed}-{split}")
    return [make_example(rng, split, f"{split}-{i:05d}") for i in range(size)]
