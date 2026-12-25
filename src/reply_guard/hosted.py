"""Ask a hosted model through any OpenAI-compatible endpoint.

Reads LLM_BASE_URL, LLM_API_KEY and LLM_MODEL. Only the synthetic and challenge replies in
this repository are ever sent.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from reply_guard.prompt import messages
from reply_guard.schema import Example
from reply_guard.store import Answer

RETRY_STATUS = {429, 500, 502, 503, 504}
# A per-minute limit is worth waiting for. A longer wait means a daily quota is spent.
LONGEST_WAIT = 120


@dataclass(frozen=True)
class Endpoint:
    url: str
    key: str
    model: str

    @classmethod
    def from_env(cls) -> Endpoint:
        names = ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL")
        missing = [n for n in names if not os.environ.get(n)]
        if missing:
            raise SystemExit(f"Set {', '.join(missing)} first; see .env.example.")
        return cls(*(os.environ[n] for n in names))


def _post(endpoint: Endpoint, body: dict) -> dict:
    request = urllib.request.Request(
        endpoint.url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {endpoint.key}",
            "Content-Type": "application/json",
            "User-Agent": "reply-guard",
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def ask(
    endpoint: Endpoint,
    example: Example,
    post: Callable[[Endpoint, dict], dict] = _post,
    sleep: Callable[[float], None] = time.sleep,
    attempts: int = 8,
) -> Answer:
    """One reply, one answer. ``seconds`` covers the successful call only."""
    body = {
        "model": endpoint.model,
        "messages": messages(example),
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    for attempt in range(attempts):
        began = time.perf_counter()
        try:
            reply = post(endpoint, body)
        except urllib.error.HTTPError as error:
            if error.code not in RETRY_STATUS or attempt == attempts - 1:
                raise
            wait = float(error.headers.get("Retry-After") or 2**attempt)
            if wait > LONGEST_WAIT:
                raise
            sleep(wait)
            continue
        text = reply["choices"][0]["message"]["content"] or ""
        return Answer(example.id, text, round(time.perf_counter() - began, 3))
    raise AssertionError("unreachable")
