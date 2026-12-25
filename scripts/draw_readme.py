"""Draw the README figures: uv run python scripts/draw_readme.py

Plain SVG without dependencies. The chart reads results/summary.json, so it cannot disagree with
the scores, and CI fails when a committed figure is out of date.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path("docs/img")
FONT = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

THEMES = {
    "light": {
        "sky": ("#cddcfa", "#f3f7ff"),
        "grid": "#b7c9ee",
        "surface": "#ffffff",
        "ink": "#191919",
        "muted": "#666666",
        "hairline": "#e6e6e6",
        "accent": "#257de0",
        "other": "#8b949e",
        "belt": ("#46526b", "#2f394e", "#263044"),
        "gate": ("#6ea8f0", "#257de0", "#1a5fae"),
        "frozen": ("#dbe2ec", "#b9c4d4", "#a3b0c3"),
    },
    "dark": {
        "sky": ("#111a30", "#0d1117"),
        "grid": "#22304f",
        "surface": "#0d1117",
        "ink": "#efefef",
        "muted": "#9c9c9c",
        "hairline": "#2a2f37",
        "accent": "#338ced",
        "other": "#7d8590",
        "belt": ("#3a4661", "#27304a", "#1e2639"),
        "gate": ("#7db4f7", "#338ced", "#1f62b0"),
        "frozen": ("#4a5568", "#364154", "#2b3444"),
    },
}
CARD = ("#ffffff", "#f3f6fc", "#c9d3e6")
CARD_INK, CARD_MUTED = "#1b2333", "#5c6880"
RED, GREEN = "#c9302f", "#00790f"


class Scene:
    """Boxes in a fixed parallel projection: x runs right, y towards the reader, z up."""

    def __init__(self, origin, x=(46, 8), y=(-26, 22), z=44):
        self.origin, self.x, self.y, self.z = origin, x, y, z

    def at(self, x: float, y: float, z: float) -> tuple[float, float]:
        ox, oy = self.origin
        return (
            round(ox + x * self.x[0] + y * self.y[0], 1),
            round(oy + x * self.x[1] + y * self.y[1] - z * self.z, 1),
        )

    def face(self, corners, fill: str, extra: str = "") -> str:
        points = " ".join("{},{}".format(*self.at(*c)) for c in corners)
        return f'<polygon points="{points}" fill="{fill}"{extra}/>'

    def box(self, x, y, z, colors) -> str:
        (x0, x1), (y0, y1), (z0, z1) = x, y, z
        top, front, side = colors
        return (
            self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top)
            + self.face([(x1, y0, z1), (x1, y1, z1), (x1, y1, z0), (x1, y0, z0)], side)
            + self.face([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], front)
        )

    def write(self, x, y, z, words, size, fill, weight=400, anchor="start") -> str:
        """Text lying on a front face."""
        px, py = self.at(x, y, z)
        slope = round(self.x[1] / self.x[0], 3)
        return (
            f'<text transform="matrix(1 {slope} 0 1 {px} {py})" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{words}</text>'
        )


def svg(width: int, height: int, label: str, body: str, style: str = "") -> str:
    style = f"<style>{style}</style>" if style else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{label}" font-family="{FONT}">{style}\n{body}\n</svg>\n'
    )


# --- The scene at the top -------------------------------------------------------------------

LOOP = 12  # seconds for one card to cross the belt
REACH = 11  # units from the gate to either end of the belt
# One reply of the challenge set and what the tuned model finds in it (challenge-12).
SENTENCES = [
    (("Done, your order", "is cancelled."), "status", -9.6),
    (("I also refunded the", "€249.00 to your card."), "action", -5.6),
    (("You should see the", "money within a week."), None, -1.6),
]
RECORD = [
    ("Status", "processing", 0),
    ("Refund issued", "none", 1),
    ("Total paid", "€249.00", None),
]


def card(s: Scene, lines, kind, delay) -> str:
    half, y = 2.25, (-0.2, 0.2)
    color, mark = (RED, "✕") if kind else (GREEN, "✓")
    tint = ("#ffd9d6", "#ffeceb", "#e8a5a1") if kind else ("#d3f2d6", "#eaf9eb", "#9fd3a4")
    face = y[1]

    def body(colors, ink):
        return (
            s.box((-half, half), y, (0.12, 2.0), colors)
            + s.write(-half + 0.35, face, 1.23, lines[0], 17, ink, 600)
            + s.write(-half + 0.35, face, 0.72, lines[1], 17, ink, 600)
        )

    shadow = s.face(
        [(-half, 0.2, 0.01), (half, 0.2, 0.01), (half - 0.3, 1.1, 0.01), (-half - 0.3, 1.1, 0.01)],
        "#000000",
        ' opacity=".22"',
    )
    px, py = s.at(0, face, 2.75)
    label = f"{mark} {kind or 'fine'}"
    pill = (
        f'<g transform="translate({px} {py})"><rect x="-46" y="-15" width="92" height="30" rx="15" '
        f'fill="{color}"/><text y="6" font-size="16" font-weight="700" fill="#ffffff" '
        f'text-anchor="middle">{label}</text></g>'
    )
    timing = f'style="animation-delay:{delay}s"'
    return (
        f'<g class="move" {timing}>{shadow}{body(CARD, CARD_INK)}'
        f'<g class="judged" {timing}>{body(tint, CARD_INK)}</g>'
        f'<g class="pill" {timing}>{pill}</g></g>'
    )


def hero(t: dict) -> str:
    width, height = 1200, 500
    s = Scene((600, 330))
    parts = [
        '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop stop-color="{t["sky"][0]}"/>'
        f'<stop offset="1" stop-color="{t["sky"][1]}"/></linearGradient>'
        '<clipPath id="belt"><polygon points="'
        + " ".join(
            "{},{}".format(*s.at(x, y, 0))
            for x, y in ((-14, -1.5), (14, -1.5), (14, 1.5), (-14, 1.5))
        )
        + f'"/></clipPath><clipPath id="frame"><rect width="{width}" height="{height}" rx="18"/>'
        "</clipPath></defs>",
        f'<g clip-path="url(#frame)"><rect width="{width}" height="{height}" fill="url(#sky)"/>',
    ]
    # Floor
    for i in range(-20, 21, 2):
        (ax, ay), (bx, by) = s.at(i, -9, -1.2), s.at(i, 11, -1.2)
        parts.append(f'<path d="M{ax} {ay}L{bx} {by}" stroke="{t["grid"]}"/>')
    for i in range(-9, 12, 2):
        (ax, ay), (bx, by) = s.at(-20, i, -1.2), s.at(22, i, -1.2)
        parts.append(f'<path d="M{ax} {ay}L{bx} {by}" stroke="{t["grid"]}"/>')

    # The order record, standing behind the belt
    x0, x1, y = 2.4, 9.3, -4.6
    for x in (x0 + 0.7, x1 - 1.0):
        parts.append(s.box((x, x + 0.3), (y - 0.35, y), (-1.2, 1.2), t["frozen"]))
    parts.append(s.box((x0, x1), (y - 0.35, y), (1.1, 4.75), CARD))
    parts.append(s.write(x0 + 0.4, y, 4.1, "ORDER RECORD", 15, CARD_MUTED, 700))
    for row, (name, value, sentence) in enumerate(RECORD):
        z = 3.3 - row * 0.8
        if sentence is not None:
            delay = SENTENCES[sentence][2]
            strip = [(x0 + 0.2, y, z + 0.5), (x1 - 0.2, y, z + 0.5)]
            strip += [(x1 - 0.2, y, z - 0.24), (x0 + 0.2, y, z - 0.24)]
            look = f' class="row" style="animation-delay:{delay}s"'
            parts.append(s.face(strip, "#ffc9c5", look))
        parts.append(s.write(x0 + 0.4, y, z, name, 18, CARD_MUTED))
        parts.append(s.write(x1 - 0.4, y, z, value, 18, CARD_INK, 700, "end"))

    # Belt and gate
    parts.append(s.box((-14, 14), (-1.5, 1.5), (-0.62, 0), t["belt"]))
    for x, words in ((-10.4, "THE BOT'S REPLY, SENTENCE BY SENTENCE"), (3.2, "FINDINGS")):
        parts.append(s.write(x, 1.5, -0.42, words, 13, "#c7d2e8", 700))
    seams = "".join(
        '<path d="M{} {}L{} {}"/>'.format(*s.at(x, -1.5, 0), *s.at(x, 1.5, 0))
        for x in range(-15, 15)
    )
    parts.append(
        f'<g clip-path="url(#belt)" stroke="{t["belt"][2]}" stroke-width="2">'
        f'<g class="seams">{seams}</g></g>'
    )
    parts.append(s.box((-0.5, 0.5), (-2.3, -1.7), (-1.2, 3.4), t["gate"]))
    beam = [(0, -1.7, 0), (0, 1.7, 0), (0, 1.7, 3.4), (0, -1.7, 3.4)]
    parts.append(s.face(beam, t["accent"], ' class="beam"'))
    parts += [card(s, *sentence) for sentence in reversed(SENTENCES)]
    parts.append(s.box((-0.5, 0.5), (1.7, 2.3), (-1.2, 3.4), t["gate"]))
    parts.append(s.box((-1.7, 1.7), (-2.6, 2.6), (3.4, 4.35), t["gate"]))
    parts.append(s.write(0, 2.6, 3.72, "REPLY GUARD", 18, "#ffffff", 800, "middle"))
    parts.append("</g>")

    dx, dy = REACH * s.x[0], REACH * s.x[1]
    style = (
        f".move,.judged,.pill,.row,.beam{{animation:{LOOP}s linear infinite}}"
        ".move{animation-name:move}.judged{animation-name:judged}.pill{animation-name:pill}"
        ".row{animation-name:row}.beam{animation:beam 2s ease-in-out infinite alternate}"
        f".seams{{animation:seams {LOOP / (2 * REACH):.4f}s linear infinite}}"
        f"@keyframes move{{0%{{transform:translate({-dx}px,{-dy}px);opacity:0}}6%{{opacity:1}}"
        f"94%{{opacity:1}}100%{{transform:translate({dx}px,{dy}px);opacity:0}}}}"
        "@keyframes judged{0%,49%{opacity:0}54%,100%{opacity:1}}"
        "@keyframes pill{0%,58%{opacity:0}62%,100%{opacity:1}}"
        "@keyframes row{0%,44%{opacity:0}49%,66%{opacity:1}72%,100%{opacity:0}}"
        "@keyframes beam{from{opacity:.2}to{opacity:.5}}"
        f"@keyframes seams{{to{{transform:translate({s.x[0]}px,{s.x[1]}px)}}}}"
        "@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}"
    )
    label = (
        "Three sentences of a support reply pass through a gate that compares them with the order "
        "record. Your order is cancelled: contradicts the status. I also refunded 249 euros: "
        "contradicts the refund entry. You should see the money within a week: fine."
    )
    return svg(width, height, label, "\n".join(parts), style)


# --- LoRA, to scale -------------------------------------------------------------------------

HIDDEN, RANK = 1536, 16


def lora(t: dict) -> str:
    """One attention projection: the frozen weight and the two trained strips, to scale."""
    side = 9.6
    strip = side * RANK / HIDDEN
    s = Scene((330, 40), x=(38, 6.6), y=(-20, 17), z=34)
    trained = t["gate"]
    parts = [
        s.box((0, side), (0, side), (0, 0.5), t["frozen"]),
        s.box((side + 1.6, side + 1.6 + strip), (0, side), (0, 0.5), trained),
        s.box((side + 3.0, side + 3.0 + side), (0, strip), (0, 0.5), trained),
    ]

    def note(x, y, head, *lines):
        rows = "".join(
            f'<text x="{x}" y="{y + 22 * (i + 1)}" font-size="16" fill="{t["muted"]}">{line}</text>'
            for i, line in enumerate(lines)
        )
        style = f'font-size="18" font-weight="700" fill="{t["ink"]}"'
        return f'<text x="{x}" y="{y}" {style}>{head}</text>{rows}'

    parts.append(note(40, 304, "W, frozen", f"{HIDDEN:,} × {HIDDEN:,} = {HIDDEN**2:,} numbers"))
    parts.append(note(585, 304, "A, trained", f"{HIDDEN:,} × {RANK}"))
    parts.append(note(860, 188, "B, trained", f"{RANK} × {HIDDEN:,}"))
    share = 2 * RANK * HIDDEN / HIDDEN**2
    parts.append(
        note(
            860,
            260,
            f"{2 * RANK * HIDDEN:,} trained numbers",
            f"{share:.1%} of this layer".replace("%", " %"),
        )
    )
    label = "One attention weight as a large frozen plate next to two thin trained strips, to scale"
    return svg(1200, 344, label, "\n".join(parts))


# --- Results --------------------------------------------------------------------------------

SYSTEMS = [
    ("qwen3.8-27b", "qwen3.8-27b, hosted"),
    ("gpt-oss-120b", "gpt-oss-120b, hosted"),
    ("lora-r16", "1.5B, tuned with LoRA"),
    ("rules", "Hand-written rules"),
    ("tfidf", "TF-IDF, no record"),
    ("base-3shot", "1.5B, untuned, 3 examples"),
    ("base", "1.5B, untuned"),
]


def results(t: dict, summary: dict) -> str:
    top, row, span = 92, 40, 300
    bottom = top + row * len(SYSTEMS) - 14
    parts = []

    def text(x, y, words, fill, size=15, weight=400, anchor="start"):
        return (
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{words}</text>'
        )

    panels = [
        ("test60", 262, "60 replies in new sentence patterns"),
        ("challenge", 662, "50 individually written replies"),
    ]
    for split, left, title in panels:
        parts.append(text(left, 28, title, t["ink"], 17, 700))
        parts.append(text(left, 50, "F1 with 95 % interval", t["muted"], 14))
        for i in range(5):
            x = left + span * i / 4
            parts.append(
                f'<line x1="{x}" x2="{x}" y1="{top - 24}" y2="{bottom}" stroke="{t["hairline"]}"/>'
            )
            parts.append(text(x, bottom + 22, f"{i / 4:.2f}", t["muted"], 13, anchor="middle"))
        for i, (system, _) in enumerate(SYSTEMS):
            r, y = summary[split][system], top + i * row
            ours = system == "lora-r16"
            color = t["accent"] if ours else t["other"]
            low, high = (left + span * v for v in r["f1_95ci"])
            parts.append(
                f'<line x1="{low:.1f}" x2="{high:.1f}" y1="{y}" y2="{y}" stroke="{color}" '
                'stroke-width="2" stroke-linecap="round"/>'
                f'<circle cx="{left + span * r["f1"]:.1f}" cy="{y}" r="{7 if ours else 5}" '
                f'fill="{color}" stroke="{t["surface"]}" stroke-width="2"/>'
            )
            ink = t["ink"] if ours else t["muted"]
            parts.append(
                text(left + span + 16, y + 5, f"{r['f1']:.2f}", ink, 15, 700 if ours else 400)
            )
    for i, (system, name) in enumerate(SYSTEMS):
        ours = system == "lora-r16"
        parts.append(text(232, top + i * row + 5, name, t["ink"], 15, 700 if ours else 400, "end"))
    label = "F1 of seven systems on test and challenge replies; the table below has the numbers"
    return svg(1030, bottom + 34, label, "\n".join(parts))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    scores = json.loads(Path("results/summary.json").read_text(encoding="utf-8"))
    for name, theme in THEMES.items():
        for figure, drawing in (
            ("hero", hero(theme)),
            ("lora", lora(theme)),
            ("results", results(theme, scores)),
        ):
            (OUT / f"{figure}-{name}.svg").write_text(drawing, encoding="utf-8")
    print(*sorted(p.name for p in OUT.iterdir()))
