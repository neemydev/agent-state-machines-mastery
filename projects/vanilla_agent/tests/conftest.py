"""Shared test helpers: a fake OpenAI client and real SDK Response objects.

Why a fake client?
- Tests cost $0 and give the same result every time.
- The fake RECORDS every request, so a test can check exactly what was sent
  to the model. That is how we prove the history is sent on every call.

Why build real `Response` objects (not plain dicts)?
- `Response.model_validate(...)` is the SDK's own type check. If our fake data
  has a wrong shape, it fails here, so the fake cannot drift away from the real API.

The helpers are pytest fixtures (not imports), so they work from any test file.
"""
import itertools
import json

import httpx2
import openai
import pytest
from openai.types.responses import Response

_ids = itertools.count(1)


def _make_response(
    text: str = "Hello from Leaf & Kettle!",
    *,
    status: str = "completed",
    reason: str | None = None,
    input_tokens: int = 58,
    output_tokens: int = 91,
    reasoning_tokens: int = 40,
) -> Response:
    """Build a real SDK Response: one reasoning item, then one assistant message."""
    n = next(_ids)
    return Response.model_validate(
        {
            "id": f"resp_{n}",
            "object": "response",
            "created_at": 0,
            "model": "gpt-6-luna",
            "parallel_tool_calls": True,
            "tool_choice": "auto",
            "tools": [],
            "status": status,
            "incomplete_details": {"reason": reason} if reason else None,
            "output": [
                {"type": "reasoning", "id": f"rs_{n}", "summary": []},
                {
                    "type": "message",
                    "id": f"msg_{n}",
                    "role": "assistant",
                    "status": "completed",
                    "content": [{"type": "output_text", "text": text, "annotations": []}],
                },
            ],
            "usage": {
                "input_tokens": input_tokens,
                "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
                "output_tokens": output_tokens,
                "output_tokens_details": {"reasoning_tokens": reasoning_tokens},
                "total_tokens": input_tokens + output_tokens,
            },
        }
    )


def _make_tool_calls(*calls: tuple[str, dict, str], text: str | None = None) -> Response:
    """Build a real SDK Response where the model asks for tools instead of answering.

    Each call is (name, arguments, call_id), for example ("look_up_tea", {"tea": "oolong"}, "call_1").
    With `text`, the reply ALSO holds a short message, like "Let me check..." before the tool requests.
    """
    n = next(_ids)
    output = [{"type": "reasoning", "id": f"rs_{n}", "summary": []}]
    if text is not None:
        output.append(
            {
                "type": "message",
                "id": f"msg_{n}",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": text, "annotations": []}],
            }
        )
    for i, (name, arguments, call_id) in enumerate(calls):
        output.append(
            {
                "type": "function_call",
                "id": f"fc_{n}_{i}",
                "call_id": call_id,
                "name": name,
                "arguments": json.dumps(arguments),  # the API sends arguments as a JSON STRING
                "status": "completed",
            }
        )
    return Response.model_validate(
        {
            "id": f"resp_{n}",
            "object": "response",
            "created_at": 0,
            "model": "gpt-6-luna",
            "parallel_tool_calls": True,
            "tool_choice": "auto",
            "tools": [],
            "status": "completed",
            "output": output,
        }
    )


class _FakeResponses:
    """Stands in for `client.responses`. Same `create(**kwargs)` shape as the real one."""

    def __init__(self, replies):
        self._replies = list(replies)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        # Save a COPY of the request. The caller keeps changing its history list
        # after this call, and we want to remember what was sent at this moment.
        snapshot = dict(kwargs)
        snapshot["input"] = list(kwargs["input"])
        self.calls.append(snapshot)

        reply = self._replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply  # this "call" fails, like a real network or API error
        return reply


class FakeClient:
    """A fake `OpenAI()` client. Give it the replies (or errors) to return, in order."""

    def __init__(self, replies):
        self.responses = _FakeResponses(replies)

    @property
    def calls(self) -> list[dict]:
        """Every request sent so far, oldest first."""
        return self.responses.calls


_REQUEST = httpx2.Request("POST", "https://api.openai.com/v1/responses")


def _connection_error() -> openai.APIConnectionError:
    """The error the SDK raises when it cannot reach OpenAI (for example, no internet)."""
    return openai.APIConnectionError(request=_REQUEST)


def _auth_error(message: str) -> openai.AuthenticationError:
    """The error the SDK raises for HTTP 401 (a wrong or revoked API key)."""
    return openai.AuthenticationError(
        message, response=httpx2.Response(401, request=_REQUEST), body=None
    )


@pytest.fixture
def make_response():
    return _make_response


@pytest.fixture
def make_tool_calls():
    return _make_tool_calls


@pytest.fixture
def fake_client():
    return FakeClient


@pytest.fixture
def connection_error():
    return _connection_error


@pytest.fixture
def auth_error():
    return _auth_error
