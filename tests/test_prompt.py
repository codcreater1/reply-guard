from reply_guard.generate import make_split
from reply_guard.prompt import messages, user_message
from reply_guard.schema import Example

EXAMPLES = make_split("train", 30, 2)


def test_the_question_does_not_contain_the_answer():
    e = next(e for e in EXAMPLES if e.findings)
    assert user_message(e) == user_message(Example(e.id, e.order, e.question, e.reply))


def test_shots_come_before_the_question():
    chat = messages(EXAMPLES[0], EXAMPLES[1:3])
    assert [m["role"] for m in chat] == ["system"] + ["user", "assistant"] * 2 + ["user"]
    assert chat[-1]["content"] == user_message(EXAMPLES[0])
