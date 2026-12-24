# Evaluation

Every system's answers are stored in `results/<system>/<split>.jsonl` as raw text and scored
by one piece of code (`uv run reply-guard score`).

A finding is correct when its **type** matches and its **quote** leads to the right sentence:
a fragment of it, or at least 70 % token overlap. Quoting half the reply does not count, and
neither does reporting the same sentence twice.

| metric | why |
|---|---|
| precision, recall, F1 | micro-averaged over findings; F1 has a 95 % bootstrap interval over replies |
| `false_alarm_rate` | share of correct replies with any finding |
| `extra_finding_rate` | share of flawed replies where a sound sentence was flagged too |
| `f1_ignoring_type` | separates "found the wrong sentence" from "found it, named it wrongly" |
| `quotes_verbatim` | share of quotes that really occur in the reply |
| `valid_json` | an unparseable answer counts as finding nothing |

**Read the intervals with care.** They describe chance among replies. Test replies are built from
a few dozen sentence templates, so one template a system misreads shows up in many replies. For
wording outside these templates the real uncertainty is larger than the interval says.

## Baselines

- **rules**: regular expressions plus a comparison with the record, written from training
  replies. They stay silent when no keyword says what a value refers to.
- **tfidf**: word n-grams and logistic regression, one sentence at a time, without the record.
  Its score is what wording alone can achieve.
