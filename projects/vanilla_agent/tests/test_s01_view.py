"""The "show me everything" view: what comes back from a call, and the history."""
from vanilla_agent.s01_view import format_history, format_reply


def test_reply_shows_every_output_item(make_response):
    reply = make_response("Yes, we sell two oolongs.")
    text = format_reply(reply)

    reasoning, message = reply.output
    assert "reasoning" in text and reasoning.id in text
    assert "(hidden)" in text  # the reasoning text is not returned by the API
    assert "message" in text and message.id in text
    assert "role=assistant" in text
    assert "Yes, we sell two oolongs." in text


def test_completed_reply_has_no_warning(make_response):
    text = format_reply(make_response("Hi"))

    assert "status: completed" in text
    assert "WARNING" not in text


def test_cut_off_reply_shows_a_clear_warning(make_response):
    reply = make_response("Our green teas are", status="incomplete", reason="max_output_tokens")
    text = format_reply(reply)

    assert "WARNING" in text
    assert "incomplete" in text
    assert "max_output_tokens" in text


def test_reply_shows_usage_numbers(make_response):
    reply = make_response("Hi", input_tokens=58, output_tokens=91, reasoning_tokens=40)
    text = format_reply(reply)

    for part in ("input=58", "output=91", "reasoning=40", "total=149"):
        assert part in text


def test_history_shows_one_line_per_entry(make_response):
    reply = make_response("Hi Priya!")
    history = [{"role": "user", "content": "Hi, I'm Priya."}, *reply.output]

    lines = format_history(history).splitlines()

    assert "history (3 entries)" in lines[0]
    assert len(lines) == 1 + 3  # a header, then one line per entry
    assert "user" in lines[1] and "Hi, I'm Priya." in lines[1]
    assert "reasoning" in lines[2] and "(hidden)" in lines[2]
    assert "assistant" in lines[3] and "Hi Priya!" in lines[3]


def test_long_text_is_shortened(make_response):
    history = [{"role": "user", "content": "a" * 200}]

    text = format_history(history)

    assert "a" * 81 not in text
    assert "..." in text
