from audit_lora.baselines import Rules, TfidfClassifier
from audit_lora.generate import make_split
from audit_lora.metrics import score
from audit_lora.schema import Parsed
from audit_lora.text import sentences


def run(system, examples):
    return score(examples, [Parsed(system.predict(e), True) for e in examples])


def test_sentences_keep_legal_forms_whole():
    text = "I worked at Foo Sp. z o.o. in May. It was good.\n\nI thank Bar S.A. for it."
    assert sentences(text) == [
        "I worked at Foo Sp. z o.o. in May.",
        "It was good.",
        "I thank Bar S.A. for it.",
    ]


def test_every_gold_quote_is_one_sentence():
    for example in make_split("train", 300, 5):
        assert {f.quote for f in example.findings} <= set(sentences(example.report))


def test_rules_are_a_serious_baseline_on_the_data_they_were_written_for():
    assert run(Rules(), make_split("train", 300, 5))["f1"] > 0.85


def test_wording_alone_does_not_solve_the_task():
    system = TfidfClassifier()
    system.fit(make_split("train", 600, 5))
    assert run(system, make_split("train", 200, 6))["f1"] < 0.7
