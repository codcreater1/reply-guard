"""Two systems without a language model. A tuned model has to beat both to be worth running.

The rules were written by reading training replies only. They stay silent about a value when
no keyword says what it refers to; guessing raised false alarms on validation replies to 78 %.
"""

from __future__ import annotations

import re
from datetime import date

from reply_guard.generate import _MONTHS, _WORDS
from reply_guard.schema import Example, Finding, Order
from reply_guard.text import sentences

_NUMBER = rf"(\d+|{'|'.join(_WORDS)}|an?)"
_ISO = re.compile(r"\b(\d{4})-(\d\d)-(\d\d)\b")
_MONTH = "|".join(f"{m}|{m[:3]}" for m in _MONTHS)
_DAY_MONTH = re.compile(rf"\b(\d{{1,2}}) ({_MONTH})\b")
_MONTH_DAY = re.compile(rf"\b({_MONTH}) (\d{{1,2}})\b")
_MONEY = re.compile(r"€(\d+(?:\.\d\d)?)|(\d+(?:\.\d\d)?) (?:EUR|euros)")
_PERIOD = re.compile(rf"\b{_NUMBER} (day|week|month|year)s?\b", re.I)
_QUANTITY = re.compile(rf"\b{_NUMBER} ([a-z][a-z -]+)", re.I)

# Sentences about something else, or about what might happen.
_NOT_A_CLAIM = re.compile(
    r"\b(if you want|would you|if the parcel|you asked about|you were told|you mentioned|you wrote"
    r"|usually|outlet|newsletter|sale|gift wrapping|back in stock|as long as)\b",
    re.I,
)
_STATUS = {
    "processing": re.compile(r"being prepared|not been shipped|still packing"),
    "shipped": re.compile(r"on its way|in transit|has not delivered it"),
    "delivered": re.compile(r"already been delivered|marked as delivered|completed the delivery"),
    "cancelled": re.compile(r"cancelled"),
}


def _number(word: str) -> int:
    word = word.lower()
    return 1 if word in ("a", "an") else int(word) if word.isdigit() else _WORDS.index(word)


def _find_date(sentence: str, year: int) -> date | None:
    if m := _ISO.search(sentence):
        return date(int(m[1]), int(m[2]), int(m[3]))
    if m := _DAY_MONTH.search(sentence):
        day, month = m[1], m[2]
    elif m := _MONTH_DAY.search(sentence):
        month, day = m[1], m[2]
    else:
        return None
    return date(year, [x[:3] for x in _MONTHS].index(month[:3]) + 1, int(day))


class Rules:
    name = "rules"

    def fit(self, examples: list[Example]) -> None:
        pass

    def predict(self, example: Example) -> list[Finding]:
        found = []
        for sentence in sentences(example.reply):
            kind = self._check(sentence, example.order)
            if kind:
                found.append(Finding(kind, sentence))
        return found

    @staticmethod
    def _check(sentence: str, order: Order) -> str | None:
        if _NOT_A_CLAIM.search(sentence):
            return None
        text = sentence.lower()

        if m := _MONEY.search(sentence):
            said = round(float(m[1] or m[2]) * 100)
            if "refund" in text:
                actual = order.refund
            elif "shipping" in text and "including" not in text:
                actual = order.shipping
            elif re.search(r"\b(paid|total|came to|charged|full price)\b", text):
                actual = order.total
            else:
                return None
            return None if said == actual else "amount"

        if said := _find_date(sentence, order.ordered.year):
            if re.search(r"\b(placed|received your order|order dates|order from)\b", text):
                actual = order.ordered
            elif re.search(r"\b(left|shipped|handed|shipping|sent out)\b", text):
                actual = order.shipped
            elif re.search(r"\b(arrive|delivery|delivered|expect|due|reached|received it)\b", text):
                actual = order.delivery
            else:
                return None
            same = actual and (said.month, said.day) == (actual.month, actual.day)
            return None if same else "date"

        for kind, happened in (
            ("refund", order.refund),
            ("voucher", order.voucher_percent),
            ("replacement", order.replacement),
        ):
            if kind in text:
                denied = bool(re.search(r"\b(no|not)\b", text))
                return "action" if denied == bool(happened) else None

        if m := _PERIOD.search(sentence):
            days = _number(m[1]) * {"day": 1, "week": 7, "month": 30, "year": 365}[m[2].lower()]
            if "warranty" in text:
                actual = order.warranty_months * 30.4
            elif re.search(r"\b(return|returns|send it back)\b", text):
                actual = order.return_days
            else:
                return None
            return "policy" if abs(days - actual) > 0.1 * actual else None

        for status, pattern in _STATUS.items():
            if pattern.search(text):
                return None if status == order.status else "status"

        if re.search(r"\b(order|ordered|bought)\b", text) and (m := _QUANTITY.search(sentence)):
            wrong = _number(m[1]) != order.quantity or order.item not in text
            return "item" if wrong else None
        return None


class TfidfClassifier:
    """Sentence classifier on word n-grams. It never sees the order record.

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
            for sentence in sentences(example.reply):
                texts.append(sentence)
                labels.append(gold.get(sentence, "none"))
        self._model = make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2),
            LogisticRegression(max_iter=2000, class_weight="balanced"),
        ).fit(texts, labels)

    def predict(self, example: Example) -> list[Finding]:
        parts = sentences(example.reply)
        kinds = self._model.predict(parts)
        return [Finding(k, s) for k, s in zip(kinds, parts, strict=True) if k != "none"]


BASELINES = {b.name: b for b in (Rules, TfidfClassifier)}
