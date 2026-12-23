"""Two systems without a language model. A tuned model has to beat both to be worth running.

The rules were written by reading training reports only.
"""

from __future__ import annotations

import re

from audit_lora.generate import WEEKS_PER_MONTH
from audit_lora.schema import Example, Facts, Finding
from audit_lora.text import sentences

_NUMBERS = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen twenty".split()
    )
}
_MONTHS = (
    "January February March April May June July August September October November December"
).split()
_PLACEMENT = re.compile(r"\b(intern(ship)?|placement|practical training|spent here|traineeship)\b")
_LENGTH = re.compile(r"\b(\d+|[a-z]+) (?:working )?(day|week|month)s?\b", re.I)
_HOURS = re.compile(r"\b(\d{2,4}) (?:working )?hours\b")
_MONTH = re.compile(rf"\b({'|'.join(_MONTHS)})\b")
_START = re.compile(r"\b(started|began|begin|first day|joined)\b")
_END = re.compile(r"\b(finished|ended|last day|left|completed)\b")
_NAME = re.compile(r"\b(?:at|thank|to) ((?:[A-Z][\w&]+ ?)+)|^((?:[A-Z][\w&]+ ){2,})accepted me")
_ROLE = re.compile(
    r"\bI (hired|dismissed|fired|managed|signed|negotiated|decided the strategy|was the head"
    r"|approved|conducted the annual|carried sole)\b"
)


class Rules:
    name = "rules"

    def fit(self, examples: list[Example]) -> None:
        pass

    def predict(self, example: Example) -> list[Finding]:
        found = []
        for sentence in sentences(example.report):
            kind = self._check(sentence, example.facts)
            if kind:
                found.append(Finding(kind, sentence))
        return found

    @staticmethod
    def _check(sentence: str, facts: Facts) -> str | None:
        if _ROLE.search(sentence):
            return "role"
        if (m := _HOURS.search(sentence)) and abs(int(m[1]) - facts.hours) > 0.1 * facts.hours:
            return "hours"
        if not _PLACEMENT.search(sentence) and not re.search(r"\b(company|team)\b", sentence):
            return None
        if m := _LENGTH.search(sentence):
            value = int(m[1]) if m[1].isdigit() else _NUMBERS.get(m[1].lower())
            if value is not None:
                actual = facts.days if m[2].lower() == "day" else facts.weeks
                value *= WEEKS_PER_MONTH if m[2].lower() == "month" else 1
                if abs(value - actual) > 0.25 * actual:
                    return "duration"
        if m := _MONTH.search(sentence):
            if _START.search(sentence) and m[1] != _MONTHS[facts.start.month - 1]:
                return "dates"
            if _END.search(sentence) and m[1] != _MONTHS[facts.end.month - 1]:
                return "dates"
        if m := _NAME.search(sentence):
            name = (m[1] or m[2]).split()[0]
            if name not in facts.company:
                return "employer"
        return None


class TfidfClassifier:
    """Sentence classifier on word n-grams. It never sees the fact sheet.

    That is the point: whatever it scores is the share of the task that can be solved
    from wording alone.
    """

    name = "tfidf"

    def fit(self, examples: list[Example]) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline

        texts, labels = [], []
        for example in examples:
            gold = {f.quote: f.type for f in example.findings}
            for sentence in sentences(example.report):
                texts.append(sentence)
                labels.append(gold.get(sentence, "none"))
        self._model = make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2),
            LogisticRegression(max_iter=2000, class_weight="balanced"),
        ).fit(texts, labels)

    def predict(self, example: Example) -> list[Finding]:
        parts = sentences(example.report)
        kinds = self._model.predict(parts)
        return [Finding(k, s) for k, s in zip(kinds, parts, strict=True) if k != "none"]


BASELINES = {b.name: b for b in (Rules, TfidfClassifier)}
