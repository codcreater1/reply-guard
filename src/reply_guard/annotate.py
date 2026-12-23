"""Label the challenge set by hand, without seeing the existing labels.

Labels written by one author carry that author's blind spots. A second person labelling the
same replies independently shows how clear the task is: where two people disagree, a model
cannot be expected to be right.
"""

from __future__ import annotations

import json
import random
from collections.abc import Callable
from pathlib import Path

from reply_guard.record import record_text
from reply_guard.schema import TYPES, Example
from reply_guard.text import sentences

NONE = "none"
HELP = f"""\
Which sentences contradict the record?
  Enter   nothing is wrong
  2 date  sentence 2 has a wrong date; separate several with commas: 1 item, 3 date
  q       stop; you can continue later
Types: {", ".join(TYPES)}"""


def read_labels(text: str, count: int) -> dict[int, str]:
    """Parse "1 item, 3 date" into {1: "item", 3: "date"}. Raises ValueError with a reason."""
    labels: dict[int, str] = {}
    for part in filter(None, (p.strip() for p in text.split(","))):
        number, _, kind = part.partition(" ")
        kind = kind.strip().lower()
        if not number.isdigit() or not 1 <= int(number) <= count:
            raise ValueError(f"'{part}': the sentence number has to be 1 to {count}")
        if kind not in TYPES:
            raise ValueError(f"'{part}': the type has to be one of {', '.join(TYPES)}")
        labels[int(number)] = kind
    return labels


def annotate(
    examples: list[Example],
    path: Path,
    ask: Callable[[str], str] = input,
    show: Callable[[str], None] = print,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    done = set(load_annotations(path)) if path.exists() else set()
    # A fixed shuffle: neighbouring replies in the file share an order and would give hints.
    todo = [e for e in examples if e.id not in done]
    random.Random(0).shuffle(todo)
    show(HELP)
    with path.open("a", encoding="utf-8") as out:
        for position, example in enumerate(todo, len(done) + 1):
            parts = sentences(example.reply)
            show(f"\n===== {position}/{len(examples)} =====\n{record_text(example.order)}")
            show(f"\nCustomer: {example.question}\n")
            for number, sentence in enumerate(parts, 1):
                show(f"  {number}. {sentence}")
            while True:
                text = ask("\n> ").strip()
                if text.lower() == "q":
                    return
                try:
                    labels = read_labels(text, len(parts))
                except ValueError as error:
                    show(str(error))
                    continue
                break
            row = [labels.get(n, NONE) for n in range(1, len(parts) + 1)]
            out.write(json.dumps({"id": example.id, "labels": row}) + "\n")
            out.flush()


def load_annotations(path: Path) -> dict[str, list[str]]:
    rows = map(json.loads, path.read_text(encoding="utf-8").splitlines())
    return {row["id"]: row["labels"] for row in rows}


def sentence_labels(example: Example) -> list[str]:
    gold = {f.quote: f.type for f in example.findings}
    return [gold.get(s, NONE) for s in sentences(example.reply)]


def cohen_kappa(first: list[str], second: list[str]) -> float:
    """Agreement beyond chance: 1 is perfect, 0 is what random labelling would reach.

    Plain agreement flatters this task, because most sentences are "none" and two people
    who never find anything would agree almost always.
    """
    if len(first) != len(second) or not first:
        raise ValueError("Both annotators need the same, non-empty set of sentences.")
    n = len(first)
    observed = sum(a == b for a, b in zip(first, second, strict=True)) / n
    by_chance = sum(first.count(x) / n * second.count(x) / n for x in {*first, *second})
    return 1.0 if by_chance == 1 else (observed - by_chance) / (1 - by_chance)
