"""LoRA, written out (Hu et al., 2021, https://arxiv.org/abs/2106.09685).

Fine-tuning a layer means changing its weight matrix W (d_out x d_in) by some amount D.
LoRA assumes the change needed for one task is simple and writes it as a product of two thin
matrices, D = scale * (A B)^T, where A is d_in x r and B is r x d_out:

    y = W x                   the frozen layer
      + scale * (x A) B       the trained part

For a 1536 x 1536 layer and r = 16 that is 49,152 trained numbers instead of 2,359,296.

Two details carry the method:

* B starts at zero, so at step 0 the model behaves exactly like the original one. A must not be
  zero as well: the gradient of each matrix is multiplied by the other, and with both at zero
  neither would ever move.
* scale = alpha / r keeps the size of the update comparable when r changes, so trying another
  rank does not silently change the effective learning rate too.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten


@dataclass(frozen=True)
class LoraConfig:
    rank: int = 16
    alpha: float = 32.0
    dropout: float = 0.05
    last_layers: int = 16  # later layers carry more of the task; earlier ones stay untouched
    # Attention only, as in the paper. Comparing a reply with a record is mostly a matter of
    # looking at the right place, and adding the MLP layers would quadruple the parameters.
    targets: tuple[str, ...] = (
        "self_attn.q_proj",
        "self_attn.k_proj",
        "self_attn.v_proj",
        "self_attn.o_proj",
    )


class LoRALinear(nn.Module):
    """A frozen linear layer plus a trainable low-rank update."""

    def __init__(self, base: nn.Linear, rank: int, alpha: float, dropout: float = 0.0):
        super().__init__()
        d_out, d_in = base.weight.shape
        self.base = base
        self.scale = alpha / rank
        self.dropout = nn.Dropout(dropout)
        bound = 1 / math.sqrt(d_in)
        self.lora_a = mx.random.uniform(-bound, bound, (d_in, rank))
        self.lora_b = mx.zeros((rank, d_out))

    def __call__(self, x: mx.array) -> mx.array:
        y = self.base(x)
        # A and B are kept in 32 bits: a training step is often too small to change a 16-bit number.
        update = (self.dropout(x.astype(mx.float32)) @ self.lora_a) @ self.lora_b
        return y + (self.scale * update).astype(y.dtype)

    def merged_weight(self) -> mx.array:
        """W + D: one ordinary matrix with the same behaviour and no extra cost at run time."""
        return self.base.weight + self.scale * (self.lora_a @ self.lora_b).T


def add_lora(model: nn.Module, config: LoraConfig) -> nn.Module:
    """Freeze the model and wrap the target layers. Only ``lora_a`` and ``lora_b`` can train."""
    model.freeze()
    for block in model.layers[-config.last_layers :]:
        for target in config.targets:
            parent_name, name = target.split(".")
            parent = getattr(block, parent_name)
            layer = LoRALinear(getattr(parent, name), config.rank, config.alpha, config.dropout)
            layer.base.freeze()
            setattr(parent, name, layer)
    return model


def count_parameters(model: nn.Module) -> tuple[int, int]:
    """(trainable, total)"""
    trainable = sum(v.size for _, v in tree_flatten(model.trainable_parameters()))
    return trainable, sum(v.size for _, v in tree_flatten(model.parameters()))


def save_adapter(model: nn.Module, config: LoraConfig, path: Path) -> None:
    """Only the trained matrices are stored: tens of megabytes instead of gigabytes."""
    path.mkdir(parents=True, exist_ok=True)
    weights = dict(tree_flatten(model.trainable_parameters()))
    mx.save_safetensors(str(path / "adapter.safetensors"), weights)
    (path / "config.json").write_text(json.dumps(asdict(config), indent=2) + "\n")


def load_adapter(model: nn.Module, path: Path) -> nn.Module:
    raw = json.loads((path / "config.json").read_text())
    model = add_lora(model, LoraConfig(**{**raw, "targets": tuple(raw["targets"])}))
    weights = mx.load(str(path / "adapter.safetensors"))
    expected = dict(tree_flatten(model.trainable_parameters()))
    if weights.keys() != expected.keys():
        raise ValueError(f"{path} does not fit this model")
    model.load_weights(list(weights.items()), strict=False)
    model.eval()
    return model
