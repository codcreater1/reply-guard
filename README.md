# Reply Guard

Support bots sometimes tell customers things that are not true: a 60-day return window that is
really 30, a refund nobody issued. Reply Guard compares a reply with the order record **before
it is sent** and points at the sentences that contradict it.

```
Record    Status: processing · Refund issued: none
Reply     Done, your order is cancelled. I also refunded the €249.00 to your card.

Findings  status   "Done, your order is cancelled."
          action   "I also refunded the €249.00 to your card."
```

The question behind it: **can a 1.5B model, tuned with LoRA on a laptop, do this well enough to
replace a call to a large hosted model?** Every answer is measured against simple baselines.

> Work in progress. Data, metrics and baselines are here; the tuned model comes next.

## Baselines so far

F1 with a 95 % bootstrap interval. The test split uses sentence patterns that never occur in
training; the challenge set was written separately from the generator.

| system | test F1 | test false alarms | challenge F1 | challenge false alarms |
|---|---|---|---|---|
| rules | 0.12 (0.08–0.16) | 32 % | 0.64 (0.46–0.77) | 4 % |
| TF-IDF, never sees the record | 0.21 (0.17–0.24) | 75 % | 0.42 (0.26–0.57) | 62 % |

Rules reach 0.99 on the wording they were written for and collapse on new wording. That gap is
the reason to try a language model.

## Run it

```bash
uv sync
uv run reply-guard data              # writes the synthetic splits, always identical
uv run reply-guard baseline rules
uv run reply-guard baseline tfidf
uv run reply-guard score
```

## Read more

- [Design](docs/design.md): the task, the decisions and what was rejected
- [Data](docs/data.md): how the replies are made and where they are weak
- [Evaluation](docs/evaluation.md): what counts as correct
