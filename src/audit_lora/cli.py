"""Command line entry point."""

from __future__ import annotations

import argparse
from pathlib import Path

from audit_lora.generate import make_split
from audit_lora.schema import Example

DATA = Path("data")
SIZES = {"train": 4000, "valid": 200, "test": 400}


def load(path: Path) -> list[Example]:
    return [Example.from_json(line) for line in path.read_text(encoding="utf-8").splitlines()]


def cmd_data(args: argparse.Namespace) -> None:
    out = DATA / "generated"
    out.mkdir(parents=True, exist_ok=True)
    for split, size in SIZES.items():
        examples = make_split(split, size, args.seed)
        lines = "".join(e.to_json() + "\n" for e in examples)
        (out / f"{split}.jsonl").write_text(lines, encoding="utf-8")
        clean = sum(not e.findings for e in examples)
        print(f"{split}: {size} reports, {clean} without contradictions")


def main() -> None:
    parser = argparse.ArgumentParser(prog="audit-lora")
    commands = parser.add_subparsers(required=True)

    data = commands.add_parser("data", help="write the synthetic splits")
    data.add_argument("--seed", type=int, default=7)
    data.set_defaults(run=cmd_data)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
