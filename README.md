<div align="center">

# Reply Guard

**Catches support-bot replies that contradict the order record, before the customer reads them.**

[![CI](https://github.com/codcreater1/reply-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/codcreater1/reply-guard/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-257de0)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-257de0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-dark.svg">
  <img src="docs/img/hero-light.svg" alt="Three sentences of a support reply pass a gate that compares them with the order record. Two are flagged: the order was not cancelled and no refund was issued." width="100%">
</picture>

<sub>A real reply from the challenge set. The two flags are what the tuned 1.5B model answers.</sub>

</div>

A support bot writes: *"Done, your order is cancelled. I also refunded the €249.00."* The record says
the order is still processing and nothing was refunded. The sentence reads perfectly, so only a
comparison with the record can catch it.

This project trains a small model to make that comparison, with **LoRA written from scratch** and
trained on a laptop. It then asks whether the result can replace a call to a large hosted model.

| **0.06 → 0.72** | **0.16 %** | **46 min, 4.4 GB** | **0.68 vs 0.98** |
|:---:|:---:|:---:|:---:|
| F1 before and after tuning, 400 replies in unseen sentence patterns | of the model's numbers are trained | training on a 16 GB laptop | tuned model against the best hosted one on the harder set: **not there yet** |

## Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/results-dark.svg">
  <img src="docs/img/results-light.svg" alt="F1 with intervals for seven systems. Hosted models lead, the tuned 1.5B model follows, the same model untuned is close to zero on new sentence patterns." width="100%">
</picture>

- **Tuning teaches the comparison, prompting did not.** Three worked examples fix the output format of
  the untuned model, but it then flags every correct reply.
- **Large hosted models are better.** On the challenge set they lead by about 0.3 F1. On the 60 test
  replies the gap is small, and for `gpt-oss-120b` it could be chance.
- **Unfamiliar wording is the weak spot.** On the challenge set the tuned model is not measurably better
  than hand-written rules. "Lifetime warranty" and "arrived two weeks later" get past it.

So today the hosted model is the better checker. The small one is an option where customer data must
not leave the building.

<details>
<summary><b>All numbers</b></summary>

F1 with a 95 % bootstrap interval. Hosted models answered the first 60 test replies because the free
quota allows 100 requests a day.

| system | F1, 400 test replies | F1, first 60 | false alarms | extra findings | F1, challenge | false alarms |
|---|---|---|---|---|---|---|
| `qwen3.8-27b`, hosted | – | 0.81 (0.73–0.87) | 28 % | 37 % | 0.98 (0.95–1.00) | 0 % |
| `gpt-oss-120b`, hosted | – | 0.77 (0.67–0.84) | 48 % | 31 % | 0.95 (0.90–1.00) | 0 % |
| **1.5B, tuned with LoRA** | 0.72 (0.67–0.76) | 0.69 (0.57–0.79) | 4 % | 46 % | 0.68 (0.52–0.82) | 4 % |
| Hand-written rules | 0.12 (0.08–0.16) | 0.08 (0.00–0.16) | 24 % | 37 % | 0.64 (0.46–0.77) | 4 % |
| TF-IDF, never sees the record | 0.21 (0.17–0.24) | 0.24 (0.15–0.33) | 76 % | 71 % | 0.42 (0.26–0.57) | 62 % |
| 1.5B, untuned, 3 examples in the prompt | 0.05 (0.03–0.07) | 0.03 (0.00–0.08) | 100 % | 86 % | 0.32 (0.17–0.47) | 100 % |
| 1.5B, untuned | 0.06 (0.04–0.09) | 0.02 (0.00–0.06) | 76 % | 89 % | 0.19 (0.08–0.32) | 88 % |

*False alarms* are correct replies that were flagged. *Extra findings* are flawed replies where a sound
sentence was flagged as well. The columns next to an F1 belong to the same replies.

</details>

## LoRA, written out

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/lora-dark.svg">
  <img src="docs/img/lora-light.svg" alt="One attention weight as a large frozen plate next to two thin trained strips, drawn to scale" width="100%">
</picture>

One attention layer, to scale. The large matrix stays frozen; only the two strips are trained. In essence:

```python
y = self.base(x)  # frozen
update = (self.dropout(x) @ self.lora_a) @ self.lora_b  # trained; B starts at zero
return y + self.scale * update
```

The [layer](src/reply_guard/lora.py) is about a hundred lines and tested against the paper's formula
and `mlx-lm`. The [training loop](src/reply_guard/train.py) computes the loss on answer tokens only.

<details>
<summary><b>Rotate it: the same layer as an interactive 3D model</b></summary>

```stl
solid lora
facet normal 0 0 -1
outer loop
vertex 0 0 0
vertex 0 96 0
vertex 96 96 0
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 0 0 0
vertex 96 96 0
vertex 96 0 0
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 0 0 6
vertex 96 0 6
vertex 96 96 6
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 0 0 6
vertex 96 96 6
vertex 0 96 6
endloop
endfacet
facet normal 0 -1 0
outer loop
vertex 0 0 0
vertex 96 0 0
vertex 96 0 6
endloop
endfacet
facet normal 0 -1 0
outer loop
vertex 0 0 0
vertex 96 0 6
vertex 0 0 6
endloop
endfacet
facet normal 0 1 0
outer loop
vertex 0 96 0
vertex 0 96 6
vertex 96 96 6
endloop
endfacet
facet normal 0 1 0
outer loop
vertex 0 96 0
vertex 96 96 6
vertex 96 96 0
endloop
endfacet
facet normal -1 0 0
outer loop
vertex 0 0 0
vertex 0 0 6
vertex 0 96 6
endloop
endfacet
facet normal -1 0 0
outer loop
vertex 0 0 0
vertex 0 96 6
vertex 0 96 0
endloop
endfacet
facet normal 1 0 0
outer loop
vertex 96 0 0
vertex 96 96 0
vertex 96 96 6
endloop
endfacet
facet normal 1 0 0
outer loop
vertex 96 0 0
vertex 96 96 6
vertex 96 0 6
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 104 0 0
vertex 104 96 0
vertex 105 96 0
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 104 0 0
vertex 105 96 0
vertex 105 0 0
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 104 0 6
vertex 105 0 6
vertex 105 96 6
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 104 0 6
vertex 105 96 6
vertex 104 96 6
endloop
endfacet
facet normal 0 -1 0
outer loop
vertex 104 0 0
vertex 105 0 0
vertex 105 0 6
endloop
endfacet
facet normal 0 -1 0
outer loop
vertex 104 0 0
vertex 105 0 6
vertex 104 0 6
endloop
endfacet
facet normal 0 1 0
outer loop
vertex 104 96 0
vertex 104 96 6
vertex 105 96 6
endloop
endfacet
facet normal 0 1 0
outer loop
vertex 104 96 0
vertex 105 96 6
vertex 105 96 0
endloop
endfacet
facet normal -1 0 0
outer loop
vertex 104 0 0
vertex 104 0 6
vertex 104 96 6
endloop
endfacet
facet normal -1 0 0
outer loop
vertex 104 0 0
vertex 104 96 6
vertex 104 96 0
endloop
endfacet
facet normal 1 0 0
outer loop
vertex 105 0 0
vertex 105 96 0
vertex 105 96 6
endloop
endfacet
facet normal 1 0 0
outer loop
vertex 105 0 0
vertex 105 96 6
vertex 105 0 6
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 0 104 0
vertex 0 105 0
vertex 96 105 0
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 0 104 0
vertex 96 105 0
vertex 96 104 0
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 0 104 6
vertex 96 104 6
vertex 96 105 6
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 0 104 6
vertex 96 105 6
vertex 0 105 6
endloop
endfacet
facet normal 0 -1 0
outer loop
vertex 0 104 0
vertex 96 104 0
vertex 96 104 6
endloop
endfacet
facet normal 0 -1 0
outer loop
vertex 0 104 0
vertex 96 104 6
vertex 0 104 6
endloop
endfacet
facet normal 0 1 0
outer loop
vertex 0 105 0
vertex 0 105 6
vertex 96 105 6
endloop
endfacet
facet normal 0 1 0
outer loop
vertex 0 105 0
vertex 96 105 6
vertex 96 105 0
endloop
endfacet
facet normal -1 0 0
outer loop
vertex 0 104 0
vertex 0 104 6
vertex 0 105 6
endloop
endfacet
facet normal -1 0 0
outer loop
vertex 0 104 0
vertex 0 105 6
vertex 0 105 0
endloop
endfacet
facet normal 1 0 0
outer loop
vertex 96 104 0
vertex 96 105 0
vertex 96 105 6
endloop
endfacet
facet normal 1 0 0
outer loop
vertex 96 104 0
vertex 96 105 6
vertex 96 104 6
endloop
endfacet
endsolid lora
```

</details>

## What the first numbers hid

The most useful lessons came from doubting good-looking and bad-looking numbers alike.

| It looked like | Looking closer | What changed |
|---|---|---|
| Only 5 % false alarms | That rate covers correct replies only. In 38 % of the *flawed* ones a harmless sentence was flagged too | [A metric](docs/evaluation.md) that shows it, for every system |
| Strong hosted models raise many false alarms | Most of these flags were wrong, but four sentence templates in the data were ambiguous | [Fixed the data](https://github.com/codcreater1/reply-guard/pull/10), measured everything again |
| More training helps | Validation loss was lowest at step 375 of 1000 | The loop keeps the best adapter, not the last |
| A 1.5B model does not fit in training | One step peaked at 15 GB. It predicted every token, kept every activation and adapted every layer type | [4.4 GB](https://github.com/codcreater1/reply-guard/pull/7) after changing all three. A test checks that recomputing activations leaves the gradients unchanged |

[Results and error analysis](docs/results.md) has the details and the next experiment.

## Run it

```bash
uv sync
uv run reply-guard data              # writes the synthetic replies, always identical
uv run reply-guard score             # recomputes every number above from the stored answers
uv run reply-guard errors lora-r16   # every mistake, sentence by sentence
uv run reply-guard compare gpt-oss-120b lora-r16   # is the difference more than chance?
```

On Apple silicon, train and measure the adapter (about an hour):

```bash
uv sync --extra train
uv run reply-guard train lora-r16
uv run reply-guard local lora-r16 --adapter artifacts/lora-r16
```

CI repeats the scoring on every change and fails if a published number or chart no longer follows from
the stored answers.

## Limits

- **All data is synthetic.** Training and test replies come from templates; no template is shared
  between them. Real support chats will differ.
- **The challenge set was written by a language model**, and no person has checked its labels yet.
  [`reply-guard annotate`](docs/data.md#challenge-set) exists for that.
- **50 and 60 replies are few.** The intervals are wide, so read them along with the scores.

## Read more

[Design](docs/design.md) · [Data](docs/data.md) · [Evaluation](docs/evaluation.md) · [Results](docs/results.md)
