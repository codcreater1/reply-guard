"""Answers are stored as raw text and scored later, so metrics can change without a rerun."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

RESULTS = Path("results")


@dataclass(frozen=True)
class Answer:
    id: str
    text: str
    seconds: float


def save_answers(system: str, split: str, answers: list[Answer]) -> Path:
    path = RESULTS / system / f"{split}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = (json.dumps(a.__dict__, ensure_ascii=False) + "\n" for a in answers)
    path.write_text("".join(lines), encoding="utf-8")
    return path


def load_answers(system: str, split: str) -> list[Answer]:
    path = RESULTS / system / f"{split}.jsonl"
    return [Answer(**json.loads(x)) for x in path.read_text(encoding="utf-8").splitlines()]
