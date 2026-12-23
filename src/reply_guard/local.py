"""Run the base or tuned model on Apple silicon with MLX."""

from __future__ import annotations

import time
from pathlib import Path

from reply_guard.prompt import messages
from reply_guard.schema import Example
from reply_guard.store import Answer

BASE_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
BASE_REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"


def base_path() -> str:
    from huggingface_hub import snapshot_download

    return snapshot_download(BASE_MODEL, revision=BASE_REVISION)


def answer_all(
    examples: list[Example],
    adapter: Path | None = None,
    shots: list[Example] | None = None,
    batch_size: int = 16,
) -> list[Answer]:
    """Greedy decoding. ``seconds`` is batch time divided by batch size, not latency."""
    from mlx_lm import batch_generate, load

    from reply_guard.lora import load_adapter

    model, tokenizer = load(base_path())
    if adapter:
        load_adapter(model, adapter)
    prompts = [
        tokenizer.apply_chat_template(messages(e, shots), add_generation_prompt=True)
        for e in examples
    ]
    # Similar lengths together, so little of a batch is padding.
    order = sorted(range(len(examples)), key=lambda i: len(prompts[i]))
    answers: dict[int, Answer] = {}
    for at in range(0, len(order), batch_size):
        batch = order[at : at + batch_size]
        began = time.perf_counter()
        texts = batch_generate(model, tokenizer, [prompts[i] for i in batch], max_tokens=300).texts
        each = round((time.perf_counter() - began) / len(batch), 3)
        for i, text in zip(batch, texts, strict=True):
            answers[i] = Answer(examples[i].id, text, each)
    return [answers[i] for i in range(len(examples))]
