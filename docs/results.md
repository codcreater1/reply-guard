# Results of the first adapter

`lora-r16`: Qwen2.5-1.5B-Instruct with a rank-16 LoRA update on the attention layers of the last
16 blocks. 2.5 million trained numbers, 4000 synthetic replies, 46 minutes on a 16 GB M5 laptop,
4.4 GB peak memory. Every answer is in `results/`, and CI recomputes the scores.

| system | test F1 | false alarms | extra findings | challenge F1 | false alarms | extra findings |
|---|---|---|---|---|---|---|
| **1.5B, tuned with LoRA** | 0.72 (0.67–0.76) | 5 % | 38 % | 0.68 (0.52–0.82) | 4 % | 8 % |
| 1.5B, untuned, 3 examples in the prompt | 0.05 (0.03–0.07) | 100 % | 87 % | 0.32 (0.17–0.47) | 100 % | 38 % |
| 1.5B, untuned | 0.06 (0.04–0.09) | 82 % | 70 % | 0.19 (0.08–0.32) | 88 % | 58 % |
| TF-IDF, never sees the record | 0.21 (0.17–0.24) | 77 % | 76 % | 0.42 (0.26–0.57) | 62 % | 15 % |
| rules | 0.12 (0.08–0.16) | 32 % | 34 % | 0.64 (0.46–0.77) | 4 % | 0 % |

- **false alarms**: correct replies that were flagged
- **extra findings**: flawed replies where a sound sentence was flagged as well

## What worked

**Tuning made the difference.** On the same 400 test replies the untuned model reaches
F1 0.06; the tuned one reaches 0.72. The untuned model often checks the wrong text: 97 of its 355 quotes come from the customer's message, and only
54 % occur in the reply, against 99 % after tuning. Its JSON is readable in 84 % of answers, after
tuning in 100 %.

**Examples in the prompt did not replace it.** Three worked examples (one reply without a
contradiction, one with one, one with two) fix the format: the JSON is now readable in 100 % of
answers. They do not teach the comparison. F1 on the test replies stays at 0.05 and every correct
reply is flagged, although one example shows an empty list. On the challenge set F1 rises from 0.19
to 0.32. This is one fixed choice and order of examples; others may do somewhat better.

**Correct replies mostly pass.** 5 % are flagged, against 82 % before tuning.

## What did not

**It over-reports once it is suspicious.** Only 5 % of correct test replies are flagged, but in
38 % of the flawed ones a sound sentence is flagged too. The same harmless sentence shows it: "We
are moving to a new warehouse on ..." is flagged in 3 of 28 correct replies and in 18 of 34
flawed ones. The model judges the reply as a whole and then lists too much. Looking at the false
alarm rate alone would have hidden this.

**It does not generalise far.** On the challenge set it finds 16 of 28 contradictions. With 50
replies that is not distinguishable from the rules (0.68 against 0.64, with widely overlapping
intervals). It misses claims phrased unlike any template: "lifetime warranty", "arrived two weeks
later", "you have 60 days for the coat".

**It overfits early.** Validation loss is lowest at step 375 of 1000 and never returns there, while
training loss falls to a quarter of its value at that point. The adapter from step 375 is the one
that was kept and measured.

![Training and validation loss](training-lora-r16.svg)

**Quotes are not always verbatim on the challenge set** (74 %). All five cases are the end of a
sentence with its first letter changed to a capital, not invented text. A case-insensitive search
finds them.

## Against large hosted models

Asked on 23 and 24 December 2026 through Groq, with the prompt used for every model, temperature 0
and no examples. Hosted models change, so the raw answers are in `results/`.

| system | F1, 60 test replies | false alarms | extra findings | challenge F1 | false alarms |
|---|---|---|---|---|---|
| `qwen3.8-27b`, hosted | 0.81 (0.73–0.87) | 28 % | 37 % | 0.98 (0.95–1.00) | 0 % |
| `gpt-oss-120b`, hosted | 0.77 (0.67–0.84) | 48 % | 31 % | 0.95 (0.90–1.00) | 0 % |
| **1.5B, tuned with LoRA** | 0.69 (0.57–0.79) | 4 % | 46 % | 0.68 (0.52–0.82) | 4 % |

Paired differences in F1, hosted minus tuned (`uv run reply-guard compare qwen3.8-27b lora-r16`):

| | 60 test replies | challenge |
|---|---|---|
| `qwen3.8-27b` | +0.12 (0.01 to 0.22) | +0.30 (0.17 to 0.47) |
| `gpt-oss-120b` | +0.08 (−0.04 to 0.18) | +0.27 (0.13 to 0.44) |

**They fail differently.** The hosted models miss 1 and 2 of 51 contradictions in the test replies
but flag sentences that claim nothing about this order: "Say the word and I will start a refund",
"Our members get 90 days for returns, which does not apply to this order". The prompt says that
offers are not contradictions. The tuned model misses 9 and gives 3 a wrong type.

**What limits this comparison**

- The training data contains offers and rules for other customers, in other words. The tuned model
  knows these kinds of sentence; the hosted models saw only the prompt.
- Both hosted models agree with almost every challenge label. The labels were written by a language
  model too, so part of that agreement may be a shared way of reading.
- Disagreements of the hosted models led to rewording four ambiguous templates. All systems were
  measured again afterwards, but the hint came from these two.
- Response times are not compared. One is a shared data centre, the other a laptop that answers in
  batches.

## What follows

More steps or a higher rank would fit the same templates better, which is not the problem. The next
experiment is more varied wording in the training data, above all harmless sentences inside flawed
replies. Validation shows the same weakness (39 % of flawed replies have an extra finding), so it
can guide that work.

The analysis above has looked at test and challenge errors. They are therefore no longer unseen,
and a second adapter needs newly written test sentences for a fair measurement.

`uv run reply-guard errors lora-r16 --split test` lists every mistake.
