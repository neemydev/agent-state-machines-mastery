"""A terminal chat with the Leaf & Kettle tea shop agent.

Run it:   uv run python -m vanilla_agent.s01_chat            (with the "show me everything" view)
          uv run python -m vanilla_agent.s01_chat --quiet    (answers only)

In the chat:  /history = the full history as JSON,  /quit (or Ctrl+C, Ctrl+D) = leave.
"""
import argparse
import json
import os
import sys
from collections.abc import Callable
from typing import Any

import openai
from dotenv import load_dotenv
from openai import OpenAI

from vanilla_agent import config
from vanilla_agent.s01_session import ChatSession
from vanilla_agent.s01_view import format_history, format_reply

MISSING_KEY = "Set OPENAI_API_KEY in .env (copy .env.example)."


def describe_error(error: openai.APIError) -> str:
    """One short line about a failed call.

    We never print the SDK's own message: for a wrong key it contains part of the key.
    Order matters: a timeout is a kind of connection error, so check it first.
    """
    if isinstance(error, openai.AuthenticationError):
        return "the API key was rejected. Check OPENAI_API_KEY in .env."
    if isinstance(error, openai.RateLimitError):
        return "rate limit or quota reached. Wait a moment, or check your OpenAI billing."
    if isinstance(error, openai.APITimeoutError):
        return "OpenAI took too long to answer. Try again."
    if isinstance(error, openai.APIConnectionError):
        return "could not reach OpenAI. Check your internet connection."
    if isinstance(error, openai.APIStatusError):
        return f"OpenAI returned HTTP {error.status_code} ({type(error).__name__})."
    return f"the call failed ({type(error).__name__})."


def history_as_json(history: list[Any]) -> str:
    """The full history as JSON. SDK objects become dicts with `.to_dict()`."""
    entries = [entry if isinstance(entry, dict) else entry.to_dict() for entry in history]
    return json.dumps(entries, indent=2, ensure_ascii=False)


def main(
    argv: list[str] | None = None,
    *,
    input_fn: Callable[[str], str] = input,
    make_client: Callable[[], Any] = OpenAI,
) -> int:
    """Run the chat. Returns the exit code: 0 = normal end, 1 = no API key.

    Tests pass `input_fn` (instead of the keyboard) and `make_client` (a fake client).
    """
    # Models often answer with emoji. On Windows, piped output uses the old cp1252
    # encoding, which has no emoji, and printing one would crash the chat.
    # So we write UTF-8, and replace (not crash on) anything that still cannot be shown.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser =argparse.ArgumentParser(
        prog="vanilla_agent.s01_chat", description=f"Chat with the {config.SHOP_NAME} tea shop agent."
    )
    parser.add_argument(
        "--quiet", action="store_true", help='show only the answers, not the "show me everything" view'
    )
    args = parser.parse_args(argv)

    load_dotenv()  # reads .env (if it exists) into the environment. The key is never printed.
    if not os.environ.get("OPENAI_API_KEY"):
        print(MISSING_KEY, file=sys.stderr)
        return 1

    session = ChatSession(
        make_client(),  # the real OpenAI() client reads OPENAI_API_KEY from the environment
        instructions=config.SHOP_INSTRUCTIONS,
        model=config.MODEL,
        effort=config.REASONING_EFFORT,
        max_output_tokens=config.MAX_OUTPUT_TOKENS,
    )
    print(f"{config.SHOP_NAME} support. Type /history to see the full history, /quit to leave.")

    try:
        while True:
            try:
                text = input_fn("\nyou> ").strip()
            except EOFError:  # Ctrl+D (Ctrl+Z then Enter on Windows), or the input ran out
                print()
                return 0

            if not text:
                continue  # an empty line: no model call
            if text == "/quit":
                return 0
            if text == "/history":
                print(history_as_json(session.history))
                continue

            try:
                response = session.send(text)
            except openai.APIError as error:
                print(f"error: {describe_error(error)}", file=sys.stderr)
                continue  # the history is unchanged, so the chat can go on

            print(f"agent> {response.output_text or '(no text in this reply)'}")
            if not args.quiet:
                print()
                print(format_reply(response))
                print(format_history(session.history))
    except KeyboardInterrupt:  # Ctrl+C, while typing or while waiting for the model
        print()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
