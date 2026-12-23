"""Seeded generator for synthetic support replies with known contradictions.

How one example is made: draw an order, choose which topics the reply gets wrong, fill one
template per topic with a true or a false value, add sentences that only look like claims,
and shuffle. The labels are known because the generator decided what to get wrong.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from datetime import date, timedelta

from reply_guard import banks
from reply_guard.schema import Example, Finding, Order

SPLITS = ("train", "valid", "test")
RETURN_DAYS = (14, 30, 60, 100)
WARRANTY_MONTHS = (6, 12, 24, 36)

_WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
_MONTHS = (
    "January February March April May June July August September October November December"
).split()
_DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


# --- values as people write them ------------------------------------------------------------


def write_number(rng: random.Random, n: int) -> str:
    return _WORDS[n] if n < len(_WORDS) and rng.random() < 0.5 else str(n)


def write_date(rng: random.Random, day: date) -> str:
    month = _MONTHS[day.month - 1]
    return rng.choice(
        [
            f"{day.day} {month}",
            f"{day.day} {month} {day.year}",
            f"{month} {day.day}",
            f"{day.day} {month[:3]}",
            f"{_DAYS[day.weekday()]}, {day.day} {month}",
            day.isoformat(),
        ]
    )


def write_money(rng: random.Random, cents: int) -> str:
    amount = f"{cents / 100:.2f}"
    if cents % 100 == 0 and rng.random() < 0.5:
        amount = str(cents // 100)
    return rng.choice([f"€{amount}", f"{amount} EUR", f"{amount} euros"])


def write_days(rng: random.Random, days: int) -> str:
    if days % 7 == 0 and rng.random() < 0.4:
        return f"{write_number(rng, days // 7)} week{'s' if days > 7 else ''}"
    return f"{write_number(rng, days)} days"


def write_months(rng: random.Random, months: int) -> str:
    if months % 12 == 0 and rng.random() < 0.5:
        return f"{write_number(rng, months // 12)} year{'s' if months > 12 else ''}"
    return f"{write_number(rng, months)} months"


def write_item(rng: random.Random, quantity: int, item: str) -> str:
    one, many = item.split("|")
    if quantity == 1:
        article = "an" if one[0] in "aeiou" else "a"
        return f"{rng.choice(['one', '1', article])} {one}"
    return f"{write_number(rng, quantity)} {many}"


# --- false values: never close to the truth, so no label is a matter of opinion --------------


def wrong_date(rng: random.Random, day: date) -> date:
    return day + timedelta(days=rng.choice([-1, 1]) * rng.randint(2, 25))


def wrong_money(rng: random.Random, cents: int) -> int:
    factor = rng.choice([rng.uniform(0.3, 0.85), rng.uniform(1.15, 2.5)])
    # Keep the cents, so ".99" is never a hint.
    return max(1, round(cents * factor / 100)) * 100 + cents % 100


def wrong_choice(rng: random.Random, value: int, options: tuple[int, ...]) -> int:
    return rng.choice([o for o in options if o != value])


# --- orders ----------------------------------------------------------------------------------


def make_order(rng: random.Random, split: str) -> tuple[Order, str]:
    """An order that makes sense, and its item with both forms (``singular|plural``)."""
    item = rng.choice(banks.ITEMS[split])
    status = rng.choices(["processing", "shipped", "delivered", "cancelled"], [20, 35, 35, 10])[0]
    ordered = date(2026, 1, 5) + timedelta(days=rng.randint(0, 330))
    sent = status in ("shipped", "delivered")
    leaves = ordered + timedelta(days=rng.randint(1, 4))
    arrives = leaves + timedelta(days=rng.randint(2, 9))
    quantity = rng.choices([1, 2, 3, 4], [55, 25, 12, 8])[0]
    shipping = rng.choice([390, 490, 595, 700])
    total = quantity * rng.randint(8, 120) * 100 + rng.choice([0, 50, 90, 99]) + shipping
    refund = 0
    if rng.random() < {"cancelled": 0.6, "delivered": 0.25}.get(status, 0.05):
        refund = total if rng.random() < 0.6 else total - shipping
    order = Order(
        order_id=f"{rng.choice('ABCDEFGH')}-{rng.randint(10000, 99999)}",
        quantity=quantity,
        item=item.split("|")[quantity > 1],
        total=total,
        shipping=shipping,
        status=status,
        ordered=ordered,
        shipped=leaves if sent else None,
        delivery=None if status == "cancelled" else arrives,
        return_days=rng.choice(RETURN_DAYS),
        warranty_months=rng.choice(WARRANTY_MONTHS),
        refund=refund,
        voucher_percent=rng.choice([5, 10, 15, 20]) if rng.random() < 0.2 else 0,
        replacement=status == "delivered" and not refund and rng.random() < 0.25,
    )
    return order, item


# --- claims ----------------------------------------------------------------------------------


def claims_about(
    rng: random.Random, order: Order, item: str, split: str
) -> dict[str, Callable[[bool], str]]:
    """For each topic, a function that writes one sentence, true or false as asked."""
    templates = banks.CLAIMS[split]

    def fill(key: str, value: str) -> str:
        return rng.choice(templates[key]).format(v=value)

    def dates(true: bool) -> str:
        known = {"date.ordered": order.ordered}
        if order.shipped:
            known["date.shipped"] = order.shipped
        if order.delivery:
            arrival = "date.delivered" if order.status == "delivered" else "date.expected"
            known[arrival] = order.delivery
        key = rng.choice(list(known))
        day = known[key] if true else wrong_date(rng, known[key])
        return fill(key, write_date(rng, day))

    def amounts(true: bool) -> str:
        known = {"amount.total": order.total, "amount.shipping": order.shipping}
        if order.refund:
            known["amount.refund"] = order.refund
        key = rng.choice(list(known))
        cents = known[key] if true else wrong_money(rng, known[key])
        return fill(key, write_money(rng, cents))

    def policies(true: bool) -> str:
        if rng.random() < 0.6:
            days = order.return_days
            if not true:
                days = wrong_choice(rng, days, (7, 14, 21, 30, 45, 60, 90, 100))
            return fill("policy.return", write_days(rng, days))
        months = order.warranty_months
        if not true:
            months = wrong_choice(rng, months, (3, 6, 12, 18, 24, 36, 60))
        return fill("policy.warranty", write_months(rng, months))

    def items(true: bool) -> str:
        quantity, name = order.quantity, item
        if not true and rng.random() < 0.5:
            quantity = wrong_choice(rng, quantity, (1, 2, 3, 4, 5))
        elif not true:
            name = rng.choice([i for i in banks.ITEMS[split] if i != item])
        return fill("item", write_item(rng, quantity, name))

    def status(true: bool) -> str:
        said = order.status
        if not true:
            others = [s for s in banks.STATUS[split] if s != order.status]
            if order.status == "cancelled":
                # "Not shipped yet" is true of a cancelled order as well.
                others.remove("processing")
            said = rng.choice(others)
        return rng.choice(banks.STATUS[split][said])

    def actions(true: bool) -> str:
        kind, happened = rng.choice(
            [
                ("refund", bool(order.refund)),
                ("voucher", bool(order.voucher_percent)),
                ("replacement", order.replacement),
            ]
        )
        said = happened if true else not happened
        return rng.choice(banks.ACTIONS[split][f"{kind}.{'yes' if said else 'no'}"])

    return {
        "status": status,
        "date": dates,
        "amount": amounts,
        "policy": policies,
        "item": items,
        "action": actions,
    }


# --- whole examples --------------------------------------------------------------------------


def make_example(rng: random.Random, split: str, example_id: str) -> Example:
    order, item = make_order(rng, split)
    write = claims_about(rng, order, item, split)

    def aside(template: str) -> str:
        """Fill a sentence whose values are not claims about this order."""
        return template.format(
            small=write_number(rng, rng.randint(3, 9)),
            days=rng.choice([7, 10, 14, 21, 30, 45, 60, 90]),
            date=write_date(rng, order.ordered + timedelta(days=rng.randint(3, 60))),
            money=write_money(rng, rng.randint(3, 150) * 100 + rng.choice([0, 50, 90, 99])),
            other=rng.choice([i for i in banks.ITEMS[split] if i != item]).split("|")[0],
        )

    topics = list(write)
    rng.shuffle(topics)
    wrong = topics[: rng.choices([0, 1, 2, 3], [48, 34, 13, 5])[0]]
    right = topics[len(wrong) :][: rng.randint(1, 3)]

    sentences: list[tuple[str, str | None]] = []
    sentences += [(write[topic](False), topic) for topic in wrong]
    sentences += [(write[topic](True), None) for topic in right]
    asides = rng.sample(banks.DISTRACTORS[split], rng.randint(0, 3))
    sentences += [(aside(template), None) for template in asides]
    rng.shuffle(sentences)
    sentences = [(text[0].upper() + text[1:], label) for text, label in sentences]

    if rng.random() < 0.8:
        sentences.insert(0, (rng.choice(banks.OPENINGS[split]), None))
    if rng.random() < 0.7:
        sentences.append((rng.choice(banks.CLOSINGS[split]), None))

    reply = " ".join(text for text, _ in sentences)
    # Findings in reading order: one canonical answer per reply.
    findings = [Finding(label, text) for text, label in sentences if label]
    return Example(example_id, order, aside(rng.choice(banks.QUESTIONS[split])), reply, findings)


def make_split(split: str, size: int, seed: int) -> list[Example]:
    rng = random.Random(f"{seed}-{split}")
    return [make_example(rng, split, f"{split}-{i:05d}") for i in range(size)]
