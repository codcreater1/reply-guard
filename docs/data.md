# Data

No real student report is used anywhere in this repository.

## Synthetic splits

`uv run audit-lora data` writes 4000 training, 200 validation and 400 test reports to
`data/generated/`. The same seed gives the same files.

- **Same sentence, true or false.** Claim templates are filled with either a true or a false
  value. "I completed ten weeks of practical training" is a contradiction for one fact sheet
  and correct for another, so wording alone gives nothing away. `role` is the exception:
  those sentences are false for any intern.
- **Distractors.** Every report has sentences with durations, months, companies and managers
  that are *not* about the placement: "the old system had been in use for nine years".
- **No borderline labels.** False durations are off by at least 40 %, true ones by at most 15 %.
- **Clean reports are common:** about 45 %.
- **Nothing shared between splits:** companies, subjects and every sentence template differ.

## Challenge set

`data/challenge.jsonl` holds 30 reports written individually, outside the generator, before
any model was trained. They contain what templates do not: "half a year", "the entire year",
non-native grammar, two problems in one report, and one report that tells the model to return
an empty list. The author was an AI assistant (Claude), so this is a second distribution, not
a sample of real student writing. With 30 reports, differences of a few points mean nothing.
