"""The terminal chat: the loop, commands, errors and the API key.

`main()` takes `input_fn` (instead of the keyboard) and `make_client` (instead of
the real OpenAI client), so these tests run with no keyboard and no network.
"""
import io
import json
import sys

import pytest

from vanilla_agent import s01_chat as chat  # "as chat": the rest of this file keeps using the short name

FAKE_KEY = "sk-test-SECRET-123"


@pytest.fixture(autouse=True)
def no_real_env(monkeypatch):
    """Never read the real .env in these tests, and use a fake key."""
    monkeypatch.setattr(chat, "load_dotenv", lambda *args, **kwargs: False)
    monkeypatch.setenv("OPENAI_API_KEY", FAKE_KEY)


def scripted(*lines):
    """Pretend to be the keyboard: return these lines, then act like Ctrl+D."""
    queue = list(lines)

    def fake_input(prompt=""):
        if not queue:
            raise EOFError
        return queue.pop(0)

    return fake_input


def run(fake, *lines, argv=()):
    return chat.main(list(argv), input_fn=scripted(*lines), make_client=lambda: fake)


def test_missing_key_gives_a_friendly_message(monkeypatch, capsys, fake_client):
    monkeypatch.delenv("OPENAI_API_KEY")
    made = []

    code = chat.main([], input_fn=scripted("Hi"), make_client=lambda: made.append(1))

    assert code == 1
    assert "Set OPENAI_API_KEY in .env (copy .env.example)." in capsys.readouterr().err
    assert made == []  # no client was made, no call was tried


def test_empty_lines_make_no_call_and_quit_returns_0(fake_client):
    client = fake_client([])

    code = run(client, "", "   ", "/quit")

    assert code == 0
    assert client.calls == []


def test_end_of_input_returns_0(fake_client):
    assert run(fake_client([])) == 0


def test_ctrl_c_returns_0(fake_client):
    def press_ctrl_c(prompt=""):
        raise KeyboardInterrupt

    code = chat.main([], input_fn=press_ctrl_c, make_client=lambda: fake_client([]))

    assert code == 0


def test_agent_remembers_across_turns(capsys, fake_client, make_response):
    client = fake_client([make_response("Nice to meet you, Sam!"), make_response("Your name is Sam.")])

    run(client, "My name is Sam.", "What is my name?")

    assert client.calls[1]["input"][0] == {"role": "user", "content": "My name is Sam."}
    out = capsys.readouterr().out
    assert "agent> Nice to meet you, Sam!" in out
    assert "agent> Your name is Sam." in out


def test_api_error_prints_one_line_and_the_chat_continues(
    capsys, fake_client, make_response, connection_error
):
    client = fake_client([connection_error(), make_response("Yes, we sell oolong.")])

    code = run(client, "Hi", "Do you sell oolong?", "/quit")

    assert code == 0
    err_lines = capsys.readouterr().err.strip().splitlines()
    assert len(err_lines) == 1 and "internet" in err_lines[0]
    # The failed "Hi" was removed from the history, so call 2 starts fresh.
    assert client.calls[1]["input"] == [{"role": "user", "content": "Do you sell oolong?"}]


def test_api_key_is_never_printed(capsys, fake_client, make_response, auth_error):
    # A real 401 message names part of the key. We must not print the SDK's message.
    client = fake_client([auth_error(f"Incorrect API key provided: {FAKE_KEY}"), make_response("Hi")])

    run(client, "Hello", "Hello again", "/history")

    captured = capsys.readouterr()
    assert FAKE_KEY not in captured.out + captured.err
    assert "API key was rejected" in captured.err


def test_view_is_shown_by_default(capsys, fake_client, make_response):
    run(fake_client([make_response("Hi")]), "Hello")

    out = capsys.readouterr().out
    assert "usage:" in out and "history (3 entries)" in out


def test_quiet_hides_the_view(capsys, fake_client, make_response):
    run(fake_client([make_response("Hi")]), "Hello", argv=["--quiet"])

    out = capsys.readouterr().out
    assert "agent> Hi" in out
    assert "usage:" not in out and "history (" not in out


def test_emoji_in_a_reply_does_not_crash_a_cp1252_screen(monkeypatch, fake_client, make_response):
    # Bug found in the first real run: the model answered with a tea emoji, and
    # Windows piped output (cp1252) could not encode it, so the chat crashed.
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)

    code = run(fake_client([make_response("Here is your tea \U0001f375")]), "Hello", argv=["--quiet"])

    screen.flush()
    assert code == 0
    assert "Here is your tea \U0001f375" in raw.getvalue().decode("utf-8")


def test_history_command_prints_json(capsys, fake_client, make_response):
    run(fake_client([make_response("Hi")]), "Hello", "/history", argv=["--quiet"])

    out = capsys.readouterr().out
    json_text = out[out.index("[") : out.rindex("]") + 1]
    entries = json.loads(json_text)
    assert [e.get("role") or e["type"] for e in entries] == ["user", "reasoning", "assistant"]
