"""Draw a training log as an SVG: uv run python scripts/plot_training.py lora-r16"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

WIDTH, HEIGHT = 720, 360
LEFT, RIGHT, TOP, BOTTOM = 56, 584, 76, 308
TICK = 0.04
TRAIN, VALID = "#257de0", "#f47230"
INK, MUTED, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"


def draw(rows: list[dict]) -> str:
    steps = rows[-1]["steps"]
    ticks = math.ceil(max(max(r["train_loss"], r["valid_loss"]) for r in rows) / TICK)
    top = ticks * TICK
    best = min(rows, key=lambda r: r["valid_loss"])

    def x(step: float) -> float:
        return round(LEFT + (RIGHT - LEFT) * step / steps, 1)

    def y(loss: float) -> float:
        return round(BOTTOM - (BOTTOM - TOP) * loss / top, 1)

    def text(px: float, py: float, words: str, color: str = MUTED, **extra: str) -> str:
        attributes = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in extra.items())
        return f'<text x="{px}" y="{py}" fill="{color}"{attributes}>{words}</text>'

    title = "Validation loss stops improving while training loss keeps falling"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="{title}" font-family="system-ui, sans-serif" font-size="13">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{SURFACE}"/>',
        text(LEFT, 28, title, INK, font_size="16", font_weight="600"),
        text(LEFT, 50, "Loss per answer token. Validation uses sentence patterns not in training."),
    ]
    for i in range(ticks + 1):
        loss = TICK * i
        parts.append(
            f'<line x1="{LEFT}" x2="{RIGHT}" y1="{y(loss)}" y2="{y(loss)}" stroke="{GRID}"/>'
        )
        parts.append(text(LEFT - 8, y(loss) + 4, f"{loss:.2f}", text_anchor="end"))
    for i in range(5):
        step = steps * i // 4
        parts.append(text(x(step), BOTTOM + 20, f"{step:,}", text_anchor="middle"))
    parts.append(text((LEFT + RIGHT) / 2, BOTTOM + 40, "Training step", text_anchor="middle"))
    parts.append(
        f'<line x1="{x(best["step"])}" x2="{x(best["step"])}" y1="{TOP}" y2="{BOTTOM}" '
        f'stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="6 4"/>'
    )
    parts.append(text(x(best["step"]) + 8, TOP + 12, f"Adapter kept: step {best['step']}", INK))
    for key, name, color in (
        ("train_loss", "Training", TRAIN),
        ("valid_loss", "Validation", VALID),
    ):
        points = " ".join(f"{x(r['step'])},{y(r[key])}" for r in rows)
        parts.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )
        last = rows[-1]
        for r in {best["step"]: best, last["step"]: last}.values():
            parts.append(
                f'<circle cx="{x(r["step"])}" cy="{y(r[key])}" r="5" fill="{color}" '
                f'stroke="{SURFACE}" stroke-width="2"/>'
            )
        parts.append(text(RIGHT + 12, y(last[key]) + 4, f"{name} {last[key]:.3f}", INK))
    return "\n".join([*parts, "</svg>"]) + "\n"


if __name__ == "__main__":
    name = sys.argv[1]
    log = Path(f"results/training/{name}.jsonl").read_text(encoding="utf-8").splitlines()
    out = Path(f"docs/training-{name}.svg")
    out.write_text(draw([r for r in map(json.loads, log) if "step" in r]), encoding="utf-8")
    print(out)
