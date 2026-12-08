"""The "show me everything" view: what came back from a call, and the history.

These are pure functions: data in, text out. They never print, so tests can check
the text directly.
"""
from typing import Any

from openai.types.responses import Response

TEXT_LIMIT = 80  # long texts are cut to this many characters, so the screen stays readable


def shorten(text: str, limit: int = TEXT_LIMIT) -> str:
    """Put the text on one line, and cut it to `limit` characters."""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _header(title: str) -> str:
    return f"-- {title} ".ljust(42, "-")


def _message_text(item: Any) -> str:
    """The text of an assistant message item. It can have several parts."""
    parts = []
    for part in item.content:
        if part.type == "output_text":
            parts.append(part.text)
        elif part.type == "refusal":
            parts.append(f"[refusal] {part.refusal}")
    return " ".join(parts)


def _reasoning_text(item: Any) -> str:
    """The API does not return the reasoning itself. Only a summary, if you ask for one."""
    summary = " ".join(s.text for s in (item.summary or []))
    return shorten(summary) if summary else "(hidden)"


def format_reply(response: Response) -> str:
    """Every output item, the status, and the token usage of one reply."""
    lines = [_header("reply"), "output items:"]
    for i, item in enumerate(response.output):
        if item.type == "message":
            lines.append(f"  [{i}] {item.type:<10} id={item.id}  role={item.role}")
            lines.append(f'      text: "{shorten(_message_text(item))}"')
        elif item.type == "reasoning":
            lines.append(f"  [{i}] {item.type:<10} id={item.id}  {_reasoning_text(item)}")
        else:  # other item types, for example function calls from section 2 on
            lines.append(f"  [{i}] {item.type:<10} id={getattr(item, 'id', '?')}")

    lines.append(f"status: {response.status}")
    if response.status != "completed":
        reason = response.incomplete_details.reason if response.incomplete_details else None
        warning = f"WARNING: the reply is {response.status!r} (reason: {reason})."
        if reason == "max_output_tokens":
            warning += " It was cut off: raise MAX_OUTPUT_TOKENS, or ask for a shorter answer."
        lines.append(warning)

    usage = response.usage
    if usage is None:
        lines.append("usage:  (not returned)")
    else:
        lines.append(
            f"usage:  input={usage.input_tokens}  output={usage.output_tokens}"
            f" (reasoning={usage.output_tokens_details.reasoning_tokens})"
            f"  total={usage.total_tokens}"
        )
    return "\n".join(lines)


def _history_line(i: int, entry: Any) -> str:
    if isinstance(entry, dict):  # a message we added ourselves, e.g. {"role": "user", ...}
        return f'  [{i}] {entry.get("role", "?"):<10} "{shorten(str(entry.get("content", "")))}"'
    if entry.type == "message":
        return f'  [{i}] {entry.role:<10} "{shorten(_message_text(entry))}"'
    if entry.type == "reasoning":
        return f"  [{i}] {'reasoning':<10} {_reasoning_text(entry)}"
    return f"  [{i}] {entry.type:<10}"


def format_history(history: list[Any]) -> str:
    """The whole history, one short line per entry, so you can watch it grow."""
    lines = [_header(f"history ({len(history)} entries)")]
    lines += [_history_line(i, entry) for i, entry in enumerate(history)]
    return "\n".join(lines)
