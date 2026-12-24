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

**So far: tuning works, but it does not reach far beyond the wording it was trained on.**

## Results

F1 with a 95 % bootstrap interval. The 400 test replies use sentence patterns that never occur in
training; the 50 challenge replies were written separately from the generator.

| system | test F1 | false alarms | extra findings | challenge F1 | false alarms | extra findings |
|---|---|---|---|---|---|---|
| **1.5B, tuned with LoRA** | 0.72 (0.67–0.76) | 5 % | 38 % | 0.68 (0.52–0.82) | 4 % | 8 % |
| 1.5B, untuned, 3 examples in the prompt | 0.05 (0.03–0.07) | 100 % | 87 % | 0.32 (0.17–0.47) | 100 % | 38 % |
| 1.5B, untuned | 0.06 (0.04–0.09) | 82 % | 70 % | 0.19 (0.08–0.32) | 88 % | 58 % |
| TF-IDF, never sees the record | 0.21 (0.17–0.24) | 77 % | 76 % | 0.42 (0.26–0.57) | 62 % | 15 % |
| rules | 0.12 (0.08–0.16) | 32 % | 34 % | 0.64 (0.46–0.77) | 4 % | 0 % |

False alarms are correct replies that were flagged. Extra findings are flawed replies where a sound
sentence was flagged as well.

- **Tuning moves the same model from 0.06 to 0.72** on new sentence patterns, and it rarely flags a
  correct reply.
- **Examples in the prompt do not replace it.** With three worked examples the untuned model scores
  0.05 and flags every correct reply.
- **On the challenge set it is not measurably better than rules.** Wording such as "lifetime
  warranty" or "arrived two weeks later" still gets past it.
- **It names too many sentences** once a reply contains one real contradiction.

[Results and error analysis](docs/results.md) shows where it fails and what follows from that. A
comparison with large hosted models comes next.

## How it works

- LoRA is [implemented here](src/reply_guard/lora.py), about a hundred lines, and tested against
  the paper's formula and `mlx-lm`
- The [training loop](src/reply_guard/train.py) computes the loss on answer tokens only and fits a
  16 GB laptop: 2.5 million of 1.5 billion numbers are trained, 4.4 GB peak, 46 minutes
- Data is synthetic and seeded, and a sentence can be true for one order and false for another, so
  wording alone gives nothing away

## Run it

```bash
uv sync
uv run reply-guard data              # writes the synthetic splits, always identical
uv run reply-guard baseline rules
uv run reply-guard baseline tfidf
uv run reply-guard score
uv run reply-guard errors lora-r16   # every mistake, sentence by sentence
```

On Apple silicon, train and measure the adapter (about an hour):

```bash
uv sync --extra train
uv run reply-guard train lora-r16
uv run reply-guard local lora-r16 --adapter artifacts/lora-r16
```

## Read more

- [Design](docs/design.md): the task, the decisions and what was rejected
- [Data](docs/data.md): how the replies are made and where they are weak
- [Evaluation](docs/evaluation.md): what counts as correct
- [Results](docs/results.md): numbers, error analysis and next experiment
