import mlx.core as mx
import mlx.nn as nn
import pytest
from mlx.utils import tree_flatten

from reply_guard.lora import (
    LoraConfig,
    LoRALinear,
    add_lora,
    count_parameters,
    load_adapter,
    save_adapter,
)

CONFIG = LoraConfig(rank=2, alpha=4.0, dropout=0.0, last_layers=1, targets=("mlp.up", "mlp.down"))


class Mlp(nn.Module):
    def __init__(self):
        super().__init__()
        self.up, self.down = nn.Linear(6, 8), nn.Linear(8, 6)

    def __call__(self, x):
        return self.down(nn.relu(self.up(x)))


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.mlp = Mlp()

    def __call__(self, x):
        return x + self.mlp(x)


class Body(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed_tokens = nn.Embedding(20, 6)
        self.layers = [Block(), Block()]

    def __call__(self, ids):
        x = self.embed_tokens(ids)
        for layer in self.layers:
            x = layer(x)
        return x


class TinyModel(nn.Module):
    """Two blocks, laid out like the real model."""

    def __init__(self):
        super().__init__()
        self.model = Body()
        self.lm_head = nn.Linear(6, 20)

    @property
    def layers(self):
        return self.model.layers

    def __call__(self, ids):
        return self.lm_head(self.model(ids))


def close(a, b, tolerance=1e-5):
    return mx.abs(a - b).max().item() < tolerance


@pytest.fixture
def x():
    return mx.random.normal((4, 6), key=mx.random.key(1))


def test_a_new_layer_changes_nothing(x):
    base = nn.Linear(6, 5)
    layer = LoRALinear(base, rank=2, alpha=4.0)
    assert close(layer(x), base(x), 1e-12)


def test_the_update_is_scale_times_a_times_b(x):
    base = nn.Linear(6, 5)
    layer = LoRALinear(base, rank=2, alpha=6.0)
    layer.lora_b = mx.random.normal((2, 5))
    assert close(layer(x) - base(x), 3.0 * (x @ layer.lora_a @ layer.lora_b))


def test_merging_gives_the_same_layer(x):
    base = nn.Linear(6, 5)
    layer = LoRALinear(base, rank=2, alpha=4.0)
    layer.lora_b = mx.random.normal((2, 5))
    assert close(layer(x), x @ layer.merged_weight().T + base.bias)


def test_it_agrees_with_the_library(x):
    library = pytest.importorskip("mlx_lm.tuner.lora")
    base = nn.Linear(6, 5)
    ours = LoRALinear(base, rank=2, alpha=4.0)
    ours.lora_b = mx.random.normal((2, 5))
    theirs = library.LoRALinear.from_base(base, r=2, scale=2.0)
    theirs.lora_a, theirs.lora_b = ours.lora_a, ours.lora_b
    assert close(ours(x), theirs(x))


def test_the_first_step_moves_b_only(x):
    """Why B may start at zero, and why A may not."""
    layer = LoRALinear(nn.Linear(6, 5), rank=2, alpha=4.0)
    layer.base.freeze()
    grads = nn.value_and_grad(layer, lambda m: (m(x) ** 2).sum())(layer)[1]
    assert mx.abs(grads["lora_b"]).max().item() > 0
    assert mx.abs(grads["lora_a"]).max().item() == 0


def test_only_the_chosen_layers_train():
    model = add_lora(TinyModel(), CONFIG)
    names = {name for name, _ in tree_flatten(model.trainable_parameters())}
    assert names == {f"model.layers.1.mlp.{m}.lora_{p}" for m in ("up", "down") for p in "ab"}
    assert count_parameters(model)[0] == 2 * (6 * 2 + 2 * 8)


def test_an_adapter_survives_saving(tmp_path):
    ids = mx.array([[1, 2, 3]])
    model = TinyModel()
    original = dict(tree_flatten(model.parameters()))
    add_lora(model, CONFIG)
    model.layers[1].mlp.up.lora_b = mx.ones((2, 8))
    save_adapter(model, CONFIG, tmp_path)

    fresh = TinyModel()
    fresh.load_weights(list(original.items()))
    before = fresh(ids)
    load_adapter(fresh, tmp_path)
    assert close(fresh(ids), model(ids)) and not close(fresh(ids), before)


def test_an_adapter_for_another_model_is_refused(tmp_path):
    save_adapter(add_lora(TinyModel(), CONFIG), CONFIG, tmp_path)
    weights = mx.load(str(tmp_path / "adapter.safetensors"))
    weights.pop("model.layers.1.mlp.up.lora_a")
    mx.save_safetensors(str(tmp_path / "adapter.safetensors"), weights)
    with pytest.raises(ValueError, match="does not fit"):
        load_adapter(TinyModel(), tmp_path)
