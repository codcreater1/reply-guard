import math
import random

import mlx.core as mx
import mlx.nn as nn
import pytest
from mlx.utils import tree_flatten
from test_lora import CONFIG, TinyModel, close

from reply_guard.generate import make_split
from reply_guard.lora import add_lora
from reply_guard.schema import parse_findings
from reply_guard.train import (
    Tokens,
    TrainConfig,
    encode,
    learning_rate,
    loss_fn,
    make_batches,
    pad,
    recompute_blocks,
    train,
)


class CharTokenizer:
    """One token per character, enough to check what is learned."""

    eos_token_id = 0

    def apply_chat_template(self, chat, add_generation_prompt):
        return self.encode("".join(f"<{m['role']}>{m['content']}" for m in chat) + "<assistant>")

    def encode(self, text, add_special_tokens=False):
        return [ord(c) for c in text]


def test_the_learned_part_is_the_answer_and_the_end_token():
    for example in make_split("train", 20, 1):
        row = encode(CharTokenizer(), example)
        assert row.ids[-1] == CharTokenizer.eos_token_id
        answer = "".join(map(chr, row.ids[row.answer_start : -1]))
        assert parse_findings(answer).findings == example.findings


def test_mask_covers_answer_tokens_and_no_padding():
    ids, mask = pad([Tokens([5, 6, 7, 8], 2), Tokens([5, 9], 1)])
    assert ids.tolist() == [[5, 6, 7, 8], [5, 9, 0, 0]]
    # Position i predicts token i + 1.
    assert mask.tolist() == [[0, 1, 1], [1, 0, 0]]


def test_loss_is_the_mean_over_answer_tokens():
    model = TinyModel()
    ids, mask = pad([Tokens([5, 6, 7, 8], 2), Tokens([5, 9], 1)])
    loss, count = loss_fn(model, ids, mask)
    logp = nn.log_softmax(model(ids[:, :-1]))
    by_hand = -(logp[0, 1, 7] + logp[0, 2, 8] + logp[1, 0, 9]) / 3
    assert count.item() == 3
    assert loss.item() == pytest.approx(by_hand.item(), rel=1e-5)


def test_recomputing_blocks_gives_the_same_gradients():
    ids, mask = pad([Tokens([5, 6, 7, 8], 2), Tokens([5, 9], 1)])
    model = add_lora(TinyModel(), CONFIG)
    model.layers[1].mlp.up.lora_b = mx.ones((2, 8))
    step = nn.value_and_grad(model, loss_fn)
    (loss, _), grads = step(model, ids, mask)
    recompute_blocks(model)
    (again, _), regrads = step(model, ids, mask)
    assert close(loss, again)
    for (name, a), (_, b) in zip(tree_flatten(grads), tree_flatten(regrads), strict=True):
        assert close(a, b), name


def test_batches_hold_every_row_once():
    rows = [Tokens(list(range(n)), 1) for n in range(2, 25)]
    batches = make_batches(rows, 4, random.Random(0))
    assert sorted(len(r.ids) for b in batches for r in b) == [len(r.ids) for r in rows]
    assert [len(b[0].ids) for b in batches] != sorted(len(b[0].ids) for b in batches)


def test_learning_rate_rises_then_falls():
    rates = [learning_rate(s, 100, 1e-3, 0.1) for s in range(100)]
    assert rates[0] == pytest.approx(1e-4) and max(rates) == pytest.approx(1e-3)
    assert rates.index(max(rates)) in (9, 10)
    assert rates[10:] == sorted(rates[10:], reverse=True) and rates[-1] < 1e-6
    assert not any(math.isnan(r) for r in rates)


def test_training_learns_and_leaves_the_base_alone(tmp_path):
    rng = random.Random(0)
    # After 1 comes 2, after 3 comes 4: a rule that can be learned.
    rows = [Tokens([a, a + 1], 1) for a in rng.choices([1, 3], k=400)]
    mx.random.seed(0)
    model = TinyModel()
    frozen = mx.array(model.layers[1].mlp.up.weight)
    config = TrainConfig(learning_rate=0.05, weight_decay=0.0, evaluations=4)
    _, *log = train(model, rows, rows[:20], CONFIG, config, tmp_path)
    assert [e["step"] for e in log] == [25, 50, 75, 100]
    assert log[-1]["valid_loss"] < 0.5 * log[0]["train_loss"]
    assert mx.array_equal(model.layers[1].mlp.up.base.weight, frozen)
    assert (tmp_path / "adapter.safetensors").exists()
    assert len(tree_flatten(model.trainable_parameters())) == 4
