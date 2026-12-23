from reply_guard.baselines import Rules, TfidfClassifier
from reply_guard.generate import make_split
from reply_guard.metrics import score
from reply_guard.schema import Parsed
from reply_guard.text import sentences


def run(system, examples):
    return score(examples, [Parsed(system.predict(e), True) for e in examples])


def test_sentences_keep_prices_whole():
    assert sentences("Hi! It was €49.90. Is that ok?") == ["Hi!", "It was €49.90.", "Is that ok?"]


def test_rules_are_a_serious_baseline_on_the_data_they_were_written_for():
    result = run(Rules(), make_split("train", 400, 5))
    assert result["f1"] > 0.95, result


def test_wording_alone_does_not_solve_the_task():
    system = TfidfClassifier()
    system.fit(make_split("train", 600, 5))
    assert run(system, make_split("train", 200, 6))["f1"] < 0.6
