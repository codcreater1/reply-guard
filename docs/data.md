# Data

No real customer data is used anywhere in this repository.

## Synthetic splits

`uv run reply-guard data` writes 4000 training, 200 validation and 400 test replies to
`data/generated/`. The same seed gives the same files.

- **Same sentence, true or false.** Templates are filled with either a true or a false value.
  "The return window is 30 days" is wrong for one order and right for another, so wording alone
  gives nothing away. The TF-IDF baseline checks this claim: it never sees the record and scores
  accordingly.
- **Values in many forms.** 14 days or two weeks, 24 months or two years, `9 March` or
  `2026-03-09`, `€49.90` or `49.90 EUR`.
- **Sentences that only look like claims:** "I can request a refund if you want me to", "You
  mentioned that you expected the parcel on 9 March".
- **No borderline labels.** A wrong date is off by at least two days, a wrong amount by roughly
  15 % or more.
- **Correct replies are common:** about 48 %.
- **Nothing shared between splits:** products and all sentence templates differ, and a test
  enforces it.

## Challenge set

`data/challenge.jsonl` holds 50 replies written one by one, outside the generator, before any
model was trained on this task. 24 are correct. They contain what templates do not: "lifetime
warranty", "arrived two weeks later", amounts in words, non-native grammar, and a customer who
tells the checker to ignore the record.

The replies and their labels were written by an AI assistant (Claude), so they are a second
distribution, not a sample of real support chats. To check the labels, a person can annotate the
set without seeing them:

```bash
uv run reply-guard annotate yourname     # about 30 minutes, can be interrupted
uv run reply-guard agreement yourname    # Cohen's kappa and every disagreement
```
