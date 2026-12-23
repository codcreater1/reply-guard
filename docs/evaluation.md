# Evaluation

Every system's answers are stored in `results/<system>/<split>.jsonl` as raw text and scored
by one piece of code (`uv run audit-lora score`).

A finding is correct when its **type** matches and its **quote** leads to the right sentence:
a fragment of it, or at least 70 % token overlap. Quoting half the report does not count, and
neither does reporting the same sentence twice.

| metric | why |
|---|---|
| precision, recall, F1 | micro-averaged over findings; F1 has a 95 % bootstrap interval over reports |
| `false_alarm_rate` | share of clean reports with any finding |
| `f1_ignoring_type` | separates "found the wrong sentence" from "found it, named it wrongly" |
| `quotes_verbatim` | share of quotes that really occur in the report |
| `valid_json` | an unparseable answer counts as finding nothing |

## Baselines

- **rules**: regular expressions plus arithmetic on the fact sheet, written from training reports.
- **tfidf**: word n-grams and logistic regression, one sentence at a time, without the facts.
  Its score is what wording alone can achieve.

The rules score far higher on wording they were written for than on new wording. That gap is
the case for trying a language model.
