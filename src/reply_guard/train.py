"""The training loop: which tokens are learned, in what order, and how fast."""

from __future__ import annotations

import json
import math
import random
import time
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim

from reply_guard.lora import LoraConfig, add_lora, count_parameters, save_adapter
from reply_guard.prompt import messages
from reply_guard.schema import Example, dump_findings


@dataclass(frozen=True)
class TrainConfig:
    epochs: int = 1
    batch_size: int = 4
    learning_rate: float = 2e-4
    warmup_share: float = 0.05
    weight_decay: float = 0.01
    max_grad_norm: float = 1.0
    evaluations: int = 8  # validation runs, spread evenly over training
    seed: int = 7


@dataclass(frozen=True)
class Tokens:
    ids: list[int]
    answer_start: int  # ids before this position are the prompt


def encode(tokenizer, example: Example) -> Tokens:
    prompt = tokenizer.apply_chat_template(messages(example), add_generation_prompt=True)
    answer = tokenizer.encode(dump_findings(example.findings), add_special_tokens=False)
    # Without the end token the model would learn the answer but not when to stop.
    return Tokens([*prompt, *answer, tokenizer.eos_token_id], len(prompt))


def make_batches(rows: list[Tokens], size: int, rng: random.Random | None) -> list[list[Tokens]]:
    """Group similar lengths to waste little padding, then shuffle the groups.

    Without the shuffle, training would run from short replies to long ones.
    """
    rows = list(rows)
    if rng:
        rng.shuffle(rows)  # so that equal lengths meet different neighbours every epoch
    rows.sort(key=lambda r: len(r.ids))
    batches = [rows[i : i + size] for i in range(0, len(rows), size)]
    if rng:
        rng.shuffle(batches)
    return batches


def pad(batch: list[Tokens]) -> tuple[mx.array, mx.array]:
    """Token ids and a mask that is 1 where the *next* token is part of the answer."""
    width = max(len(r.ids) for r in batch)
    ids = mx.array([r.ids + [0] * (width - len(r.ids)) for r in batch])
    mask = mx.array(
        [[int(r.answer_start <= i + 1 < len(r.ids)) for i in range(width - 1)] for r in batch]
    )
    return ids, mask


def loss_fn(model: nn.Module, ids: mx.array, mask: mx.array) -> tuple[mx.array, mx.array]:
    """Mean cross-entropy over answer tokens.

    A language model predicts every next token, including those of the prompt. Learning to
    predict order records is not the task, so only answer positions count. They are picked out
    *before* the projection to the 151,936-word vocabulary: about 5 % of all positions, which
    saves several gigabytes.
    """
    keep = mx.array([i for i, wanted in enumerate(mask.reshape(-1).tolist()) if wanted])
    hidden = model.model(ids[:, :-1])
    hidden = hidden.reshape(-1, hidden.shape[-1])[keep]
    head = getattr(model, "lm_head", None)
    # Small Qwen models have no separate output layer; they reuse the embedding matrix.
    logits = head(hidden) if head else model.model.embed_tokens.as_linear(hidden)
    losses = nn.losses.cross_entropy(logits.astype(mx.float32), ids[:, 1:].reshape(-1)[keep])
    return losses.mean(), mask.sum()


def recompute_blocks(model: nn.Module) -> None:
    """Gradient checkpointing: forget activations inside a block, recompute them when needed.

    Backpropagation needs the intermediate values of every layer. Keeping them all took 8 GB
    here and recomputing them takes 4 GB, for about a quarter more time per step.
    """
    for block in model.layers:
        original = type(block)

        def call(self, *args, _forward=original.__call__, **kwargs):
            def forward(parameters, *args, **kwargs):
                self.update(parameters)
                return _forward(self, *args, **kwargs)

            return mx.checkpoint(forward)(self.trainable_parameters(), *args, **kwargs)

        # A subclass for this instance only, so other models keep their normal behaviour.
        block.__class__ = type(original.__name__, (original,), {"__call__": call})


def learning_rate(step: int, total: int, peak: float, warmup_share: float) -> float:
    """Rise linearly, then fall along a cosine to zero.

    The rise protects the first steps, when the optimizer has no estimate of typical
    gradients yet. The fall lets the weights settle.
    """
    warmup = max(1, round(total * warmup_share))
    if step < warmup:
        return peak * (step + 1) / warmup
    progress = (step - warmup) / max(1, total - warmup)
    return peak * 0.5 * (1 + math.cos(math.pi * progress))


def validation_loss(model: nn.Module, batches: list[list[Tokens]]) -> float:
    model.eval()  # switches dropout off
    total = count = 0.0
    for batch in batches:
        loss, tokens = loss_fn(model, *pad(batch))
        mx.eval(loss, tokens)
        total += loss.item() * tokens.item()
        count += tokens.item()
    model.train()
    return total / count


def train(
    model: nn.Module,
    train_rows: list[Tokens],
    valid_rows: list[Tokens],
    lora: LoraConfig,
    config: TrainConfig,
    out: Path,
) -> Iterator[dict]:
    """Train and keep the adapter with the lowest validation loss. Yields log entries."""
    mx.random.seed(config.seed)
    rng = random.Random(config.seed)
    add_lora(model, lora)
    recompute_blocks(model)
    trainable, total = count_parameters(model)
    yield {"trainable": trainable, "total": total, **asdict(config), "lora": asdict(lora)}

    batches = [
        batch
        for _ in range(config.epochs)
        for batch in make_batches(train_rows, config.batch_size, rng)
    ]
    valid_batches = make_batches(valid_rows, config.batch_size * 2, None)
    marks = {round(len(batches) * i / config.evaluations) for i in range(1, config.evaluations + 1)}
    optimizer = optim.AdamW(learning_rate=0.0, weight_decay=config.weight_decay)
    step_fn = nn.value_and_grad(model, loss_fn)

    model.train()
    best, recent, began = math.inf, [], time.perf_counter()
    for step, batch in enumerate(batches, 1):
        optimizer.learning_rate = learning_rate(
            step - 1, len(batches), config.learning_rate, config.warmup_share
        )
        (loss, _), grads = step_fn(model, *pad(batch))
        # One odd batch must not throw the weights far away.
        grads, _ = optim.clip_grad_norm(grads, config.max_grad_norm)
        optimizer.update(model, grads)
        mx.eval(model.trainable_parameters(), optimizer.state, loss)
        recent.append(loss.item())

        if step in marks:
            valid = validation_loss(model, valid_batches)
            if valid < best:
                best = valid
                save_adapter(model, lora, out)
            yield {
                "step": step,
                "steps": len(batches),
                "train_loss": round(sum(recent) / len(recent), 5),
                "valid_loss": round(valid, 5),
                "saved": valid == best,
                "minutes": round((time.perf_counter() - began) / 60, 1),
                "peak_gb": round(mx.get_peak_memory() / 1e9, 1),
            }
            recent = []


def run(
    train_examples: list[Example], valid_examples: list[Example], lora, config, out: Path, log: Path
) -> None:
    from mlx_lm import load

    from reply_guard.local import base_path

    model, tokenizer = load(base_path())
    rows = [encode(tokenizer, e) for e in train_examples]
    valid = [encode(tokenizer, e) for e in valid_examples]
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as file:
        for entry in train(model, rows, valid, lora, config, out):
            file.write(json.dumps(entry) + "\n")
            file.flush()
            print(entry, flush=True)
