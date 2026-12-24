"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

from reply_guard.annotate import annotate, cohen_kappa, load_annotations, sentence_labels
from reply_guard.baselines import BASELINES
from reply_guard.errors import find_errors, report
from reply_guard.generate import make_split
from reply_guard.local import answer_all
from reply_guard.metrics import score
from reply_guard.schema import Example, dump_findings, parse_findings
from reply_guard.store import RESULTS, Answer, load_answers, save_answers
from reply_guard.text import sentences

DATA = Path("data")
ARTIFACTS = Path("artifacts")
SIZES = {"train": 4000, "valid": 200, "test": 400}
EVAL_SPLITS = ("valid", "test", "challenge")


def load(path: Path) -> list[Example]:
    return [Example.from_json(line) for line in path.read_text(encoding="utf-8").splitlines()]


def load_split(split: str) -> list[Example]:
    return load(DATA / ("" if split == "challenge" else "generated") / f"{split}.jsonl")


def cmd_data(args: argparse.Namespace) -> None:
    out = DATA / "generated"
    out.mkdir(parents=True, exist_ok=True)
    for split, size in SIZES.items():
        examples = make_split(split, size, args.seed)
        lines = "".join(e.to_json() + "\n" for e in examples)
        (out / f"{split}.jsonl").write_text(lines, encoding="utf-8")
        clean = sum(not e.findings for e in examples)
        print(f"{split}: {size} replies, {clean} without contradictions")


def cmd_baseline(args: argparse.Namespace) -> None:
    system = BASELINES[args.name]()
    system.fit(load_split("train"))
    for split in args.splits:
        answers = []
        for example in load_split(split):
            began = time.perf_counter()
            text = dump_findings(system.predict(example))
            answers.append(Answer(example.id, text, round(time.perf_counter() - began, 5)))
        print(save_answers(system.name, split, answers))


def cmd_train(args: argparse.Namespace) -> None:
    from reply_guard.lora import LoraConfig
    from reply_guard.train import TrainConfig, run

    lora = LoraConfig(rank=args.rank, alpha=2.0 * args.rank)
    config = TrainConfig(epochs=args.epochs, evaluations=args.evaluations)
    out, log = ARTIFACTS / args.name, RESULTS / "training" / f"{args.name}.jsonl"
    run(load_split("train")[: args.examples], load_split("valid"), lora, config, out, log)


def cmd_local(args: argparse.Namespace) -> None:
    # The first training replies that show each case: nothing wrong, one finding, several.
    train = load_split("train") if args.shots else []
    shots = [next(e for e in train if len(e.findings) == n) for n in range(args.shots)]
    for split in args.splits:
        answers = answer_all(load_split(split), args.adapter, shots)
        print(save_answers(args.name, split, answers))


def cmd_annotate(args: argparse.Namespace) -> None:
    annotate(load_split("challenge"), DATA / "annotations" / f"{args.name}.jsonl")


def cmd_agreement(args: argparse.Namespace) -> None:
    labels = load_annotations(DATA / "annotations" / f"{args.name}.jsonl")
    examples = [e for e in load_split("challenge") if e.id in labels]
    ours = [x for e in examples for x in sentence_labels(e)]
    theirs = [x for e in examples for x in labels[e.id]]
    print(f"{len(examples)} replies, {len(ours)} sentences")
    print(f"Cohen's kappa: {cohen_kappa(ours, theirs):.3f}\n\nDisagreements:")
    for example in examples:
        parts, mine = sentences(example.reply), sentence_labels(example)
        for sentence, a, b in zip(parts, mine, labels[example.id], strict=True):
            if a != b:
                print(f"- {example.id}: author={a}, {args.name}={b}: {sentence}")


def cmd_score(args: argparse.Namespace) -> None:
    summary = {}
    for split in args.splits:
        examples = load_split(split)
        for path in sorted(RESULTS.glob(f"*/{split}.jsonl")):
            system = path.parent.name
            by_id = {a.id: a for a in load_answers(system, split)}
            if set(by_id) != {e.id for e in examples}:
                raise SystemExit(f"{path} does not cover the {split} split exactly")
            answers = [by_id[e.id] for e in examples]
            row = score(examples, [parse_findings(a.text) for a in answers])
            row["median_seconds"] = round(statistics.median(a.seconds for a in answers), 4)
            summary.setdefault(split, {})[system] = row

    for split, systems in summary.items():
        header = f"{'P':>7}{'R':>7}{'F1':>7}  {'95% CI':<16}{'alarms':>7}{'extra':>7}"
        print(f"\n{split}\n{'system':<16}{header}")
        for system, r in sorted(systems.items(), key=lambda kv: -kv[1]["f1"]):
            low, high = r["f1_95ci"]
            print(
                f"{system:<16}{r['precision']:>7.3f}{r['recall']:>7.3f}{r['f1']:>7.3f}"
                f"  {low:.3f}-{high:.3f}     "
                f"{r['false_alarm_rate']:>7.3f}{r['extra_finding_rate']:>7.3f}"
            )
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


def cmd_errors(args: argparse.Namespace) -> None:
    answers = {a.id: parse_findings(a.text) for a in load_answers(args.system, args.split)}
    examples = [e for e in load_split(args.split) if e.id in answers]
    print(report([error for e in examples for error in find_errors(e, answers[e.id])]))


def main() -> None:
    parser = argparse.ArgumentParser(prog="reply-guard")
    commands = parser.add_subparsers(required=True)

    data = commands.add_parser("data", help="write the synthetic splits")
    data.add_argument("--seed", type=int, default=7)
    data.set_defaults(run=cmd_data)

    baseline = commands.add_parser("baseline", help="run a system without a language model")
    baseline.add_argument("name", choices=BASELINES)
    baseline.add_argument("--splits", nargs="+", choices=EVAL_SPLITS, default=EVAL_SPLITS)
    baseline.set_defaults(run=cmd_baseline)

    train = commands.add_parser("train", help="fine-tune with LoRA (Apple silicon)")
    train.add_argument("name", help="name for the adapter and its log")
    train.add_argument("--examples", type=int, help="use only the first N training replies")
    train.add_argument("--rank", type=int, default=16)
    train.add_argument("--epochs", type=int, default=1)
    train.add_argument("--evaluations", type=int, default=8)
    train.set_defaults(run=cmd_train)

    local = commands.add_parser("local", help="run the local model, with or without an adapter")
    local.add_argument("name", help="name for the results directory")
    local.add_argument("--adapter", type=Path)
    local.add_argument("--shots", type=int, default=0, choices=range(4))
    local.add_argument("--splits", nargs="+", choices=EVAL_SPLITS, default=EVAL_SPLITS)
    local.set_defaults(run=cmd_local)

    annotating = commands.add_parser("annotate", help="label the challenge set by hand")
    annotating.add_argument("name", help="your name, used for the file")
    annotating.set_defaults(run=cmd_annotate)

    agreement = commands.add_parser("agreement", help="compare hand labels with the author's")
    agreement.add_argument("name")
    agreement.set_defaults(run=cmd_agreement)

    scoring = commands.add_parser("score", help="score all stored answers")
    scoring.add_argument("--splits", nargs="+", choices=EVAL_SPLITS, default=EVAL_SPLITS)
    scoring.set_defaults(run=cmd_score)

    errors = commands.add_parser("errors", help="list what a system got wrong")
    errors.add_argument("system", help="a directory name in results/")
    errors.add_argument("--split", choices=EVAL_SPLITS, default="challenge")
    errors.set_defaults(run=cmd_errors)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
