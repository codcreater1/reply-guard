import urllib.error
from email.message import Message

import pytest

from reply_guard.generate import make_split
from reply_guard.hosted import Endpoint, ask

EXAMPLE = make_split("valid", 1, 1)[0]
ENDPOINT = Endpoint("https://example.test/v1", "k", "m")
REPLY = {"choices": [{"message": {"content": '{"contradictions": []}'}}]}


def failing(code, times, retry_after=None):
    calls = []

    def post(endpoint, body):
        calls.append(body)
        if len(calls) <= times:
            headers = Message()
            if retry_after:
                headers["Retry-After"] = retry_after
            raise urllib.error.HTTPError(endpoint.url, code, "", headers, None)
        return REPLY

    return post, calls


def test_rate_limits_are_waited_out():
    waits = []
    post, calls = failing(429, 2, retry_after="7")
    answer = ask(ENDPOINT, EXAMPLE, post, waits.append)
    assert answer.id == EXAMPLE.id and waits == [7.0, 7.0] and len(calls) == 3


def test_a_bad_key_is_not_retried():
    post, calls = failing(401, 9)
    with pytest.raises(urllib.error.HTTPError):
        ask(ENDPOINT, EXAMPLE, post, lambda _: None)
    assert len(calls) == 1


def test_a_spent_daily_quota_is_not_waited_out():
    post, calls = failing(429, 9, retry_after="864")
    with pytest.raises(urllib.error.HTTPError):
        ask(ENDPOINT, EXAMPLE, post, lambda _: None)
    assert len(calls) == 1


def test_it_gives_up_eventually():
    post, calls = failing(503, 99)
    with pytest.raises(urllib.error.HTTPError):
        ask(ENDPOINT, EXAMPLE, post, lambda _: None, attempts=3)
    assert len(calls) == 3


def test_missing_settings_are_named(monkeypatch):
    for name in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit, match="LLM_API_KEY"):
        Endpoint.from_env()
