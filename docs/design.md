# Design

## Why this exists

[Internship-report-reviewer](https://github.com/codcreater1/Internship-report-reviewer)
decides everything with deterministic checks and uses a hosted language model
for commentary only. One of its model steps, `audit`, compares what a student
*wrote* with what the documents *established*: "over the four months I spent
here" against a verified six-week placement.

That step is narrow, has a checkable answer and reads personal documents. Those
are three good reasons to ask whether a small model, running locally, can do it.

**Question:** how close does a LoRA-tuned small model get to a hosted LLM on this
one step, and what does it take to beat simple baselines?

## Task

Input: the same fact sheet the reviewer builds, plus the report text.
Output: JSON, `{"inconsistencies": [{"type": ..., "quote": ...}]}`.

| type | the sentence contradicts |
|---|---|
| `duration` | the length of the placement, or the days attended |
| `hours` | total hours worked |
| `dates` | when the placement started or ended |
| `employer` | the host organisation |
| `role` | the fact that this was an internship (hiring, signing contracts…) |

`quote` is copied from the report. A coordinator can find the sentence, and
code can verify that the model did not invent it. An empty list is a correct
and common answer.

## Goals

- Every number in the README is produced by a script in this repository.
- Evaluation separates "learned the task" from "memorised the generator".
- False alarms on clean reports are a headline metric, next to F1.

## Non-goals

- Accepting or rejecting an internship. The model raises questions for a person.
- Using real student reports. All data here is synthetic or written for this repo.

## Approaches considered

| | Trade-off | |
|---|---|---|
| Classify a report as accept / reject | Easy to score, but contradicts the reviewer's own rule that a model decides nothing | rejected |
| Classify document type | Easy, but the reviewer already does it deterministically | rejected |
| Extract contradicting sentences | Harder to score; it is the job a model is actually needed for | **chosen** |

## Known risk

Synthetic text is more regular than student writing, so a high score on it
proves little by itself. Two defences: the test split uses company names,
subjects **and sentence templates** that never occur in training, and a separate
hand-written challenge set does not come from the generator at all.
