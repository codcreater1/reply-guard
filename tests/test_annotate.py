import json

import pytest

from reply_guard.annotate import annotate, cohen_kappa, load_annotations, read_labels
from reply_guard.schema import Example


def test_reading_labels():
    assert read_labels("", 3) == {}
    assert read_labels("1 item, 3 DATE", 3) == {1: "item", 3: "date"}


@pytest.mark.parametrize("text", ["4 date", "0 date", "date", "1", "1 mood"])
def test_typing_mistakes_are_explained(text):
    with pytest.raises(ValueError, match=text.split()[0]):
        read_labels(text, 3)


def test_stopping_and_continuing(order, tmp_path):
    examples = [Example(f"e{i}", order, "?", "One. Two.") for i in range(3)]
    path = tmp_path / "x" / "ada.jsonl"
    annotate(examples, path, _answers("9 date", "2 date", "q"), _quiet)
    assert len(load_annotations(path)) == 1
    annotate(examples, path, _answers("", ""), _quiet)
    labels = load_annotations(path)
    assert set(labels) == {"e0", "e1", "e2"}
    assert sorted(labels.values()) == [["none", "date"], ["none", "none"], ["none", "none"]]
    assert all(json.loads(x)["labels"] for x in path.read_text().splitlines())


def _answers(*texts):
    queue = iter(texts)
    return lambda _: next(queue)


def _quiet(_):
    pass


def test_kappa():
    assert cohen_kappa(["a", "b", "a"], ["a", "b", "a"]) == 1
    # 6 of 10 agree; 0.5 * 0.7 + 0.5 * 0.3 = 0.5 is expected by chance.
    first = ["a"] * 5 + ["b"] * 5
    second = ["a"] * 4 + ["b"] + ["a"] * 3 + ["b"] * 2
    assert cohen_kappa(first, second) == pytest.approx((0.6 - 0.5) / (1 - 0.5))
    # Someone who never finds anything agrees often, but not beyond chance.
    assert cohen_kappa(["n"] * 9 + ["d"], ["n"] * 10) == 0
