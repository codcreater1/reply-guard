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
from reply_guard.hosted import Endpoint, ask
from reply_guard.local import answer_all
from reply_guard.metrics import f1_difference, score
from reply_guard.schema import Example, dump_findings, parse_findings
from reply_guard.store import RESULTS, Answer, load_answers, save_answers
from reply_guard.text import sentences

DATA = Path("data")
ARTIFACTS = Path("artifacts")
SIZES = {"train": 4000, "valid": 200, "test": 400}
EVAL_SPLITS = ("valid", "test", "challenge")
# The first replies of the test split, for hosted models with a small daily quota.
# Replies are generated independently, so the first 60 are as random as any other 60.
SAMPLE, SAMPLE_SIZE = "test60", 60


def load(path: Path) -> list[Example]:
    return [Example.from_json(line) for line in path.read_text(encoding="utf-8").splitlines()]


def load_split(split: str) -> list[Example]:
    if split == SAMPLE:
        return load_split("test")[:SAMPLE_SIZE]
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


def cmd_hosted(args: argparse.Namespace) -> None:
    endpoint = Endpoint.from_env()
    for split in args.splits:
        # Every answer is kept as it arrives, so a spent quota loses nothing.
        partial = ARTIFACTS / "hosted" / args.name / f"{split}.jsonl"
        partial.parent.mkdir(parents=True, exist_ok=True)
        lines = partial.read_text(encoding="utf-8").splitlines() if partial.exists() else []
        done = {a.id: a for a in (Answer(**json.loads(x)) for x in lines)}
        examples = load_split(split)
        with partial.open("a", encoding="utf-8") as out:
            for example in examples:
                if example.id not in done:
                    done[example.id] = answer = ask(endpoint, example)
                    out.write(json.dumps(answer.__dict__, ensure_ascii=False) + "\n")
                    out.flush()
        print(save_answers(args.name, split, [done[e.id] for e in examples]))


def find_answers(system: str, split: str, ids: list[str]) -> list[Answer] | None:
    """A system's answers in order, taking the sample from its full test run if it has one."""
    for source in (split, "test") if split == SAMPLE else (split,):
        if (RESULTS / system / f"{source}.jsonl").exists():
            by_id = {a.id: a for a in load_answers(system, source)}
            if missing := set(ids) - set(by_id):
                raise SystemExit(f"{system} has no answer for {len(missing)} {split} replies")
            return [by_id[i] for i in ids]
    return None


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
        for system in sorted(p.name for p in RESULTS.iterdir() if p.is_dir()):
            answers = find_answers(system, split, [e.id for e in examples])
            if answers is None:
                continue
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
    examples = load_split(args.split)
    answers = find_answers(args.system, args.split, [e.id for e in examples])
    if answers is None:
        raise SystemExit(f"{args.system} has no answers for {args.split}")
    pairs = zip(examples, answers, strict=True)
    print(report([error for e, a in pairs for error in find_errors(e, parse_findings(a.text))]))


def cmd_compare(args: argparse.Namespace) -> None:
    for split in args.splits:
        examples = load_split(split)
        found = [find_answers(s, split, [e.id for e in examples]) for s in (args.a, args.b)]
        if None in found:
            continue
        a, b = ([parse_findings(x.text) for x in answers] for answers in found)
        gap, (low, high) = f1_difference(examples, a, b)
        print(f"{split:<10} F1 {args.a} - {args.b}: {gap:+.3f}  95% CI {low:+.3f} to {high:+.3f}")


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

    hosted = commands.add_parser("hosted", help="ask an OpenAI-compatible endpoint")
    hosted.add_argument("name", help="name for the results directory")
    splits = (*EVAL_SPLITS, SAMPLE)
    hosted.add_argument("--splits", nargs="+", choices=splits, default=("challenge", SAMPLE))
    hosted.set_defaults(run=cmd_hosted)

    annotating = commands.add_parser("annotate", help="label the challenge set by hand")
    annotating.add_argument("name", help="your name, used for the file")
    annotating.set_defaults(run=cmd_annotate)

    agreement = commands.add_parser("agreement", help="compare hand labels with the author's")
    agreement.add_argument("name")
    agreement.set_defaults(run=cmd_agreement)

    scoring = commands.add_parser("score", help="score all stored answers")
    scoring.add_argument("--splits", nargs="+", choices=splits, default=splits)
    scoring.set_defaults(run=cmd_score)

    comparing = commands.add_parser("compare", help="F1 difference of two systems, paired")
    comparing.add_argument("a")
    comparing.add_argument("b")
    comparing.add_argument("--splits", nargs="+", choices=splits, default=splits)
    comparing.set_defaults(run=cmd_compare)

    errors = commands.add_parser("errors", help="list what a system got wrong")
    errors.add_argument("system", help="a directory name in results/")
    errors.add_argument("--split", choices=splits, default="challenge")
    errors.set_defaults(run=cmd_errors)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
