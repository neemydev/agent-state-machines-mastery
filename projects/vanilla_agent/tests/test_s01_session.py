"""History rules: what ChatSession sends to the model, and what it keeps.

The model remembers nothing. ChatSession.history is the agent's whole memory.
"""
import openai
import pytest

from vanilla_agent.s01_session import ChatSession

INSTRUCTIONS = "You are the support agent for a test tea shop."


def make_session(client) -> ChatSession:
    return ChatSession(
        client,
        instructions=INSTRUCTIONS,
        model="gpt-6-luna",
        effort="low",
        max_output_tokens=4000,
    )


def test_first_request_sends_settings_and_the_user_message(fake_client, make_response):
    reply = make_response("Hello!")
    client = fake_client([reply])
    session = make_session(client)

    result = session.send("Hi")

    assert result is reply
    assert client.calls == [
        {
            "model": "gpt-6-luna",
            "instructions": INSTRUCTIONS,
            "input": [{"role": "user", "content": "Hi"}],
            "max_output_tokens": 4000,
            "reasoning": {"effort": "low"},
        }
    ]


def test_second_call_sends_the_whole_history_in_order(fake_client, make_response):
    first = make_response("Nice to meet you, Sam!")
    client = fake_client([first, make_response("Your name is Sam.")])
    session = make_session(client)

    session.send("My name is Sam.")
    session.send("What is my name?")

    # Call 2 = turn-1 user message + ALL turn-1 output items + the new user message.
    assert client.calls[1]["input"] == [
        {"role": "user", "content": "My name is Sam."},
        *first.output,  # the reasoning item AND the message item
        {"role": "user", "content": "What is my name?"},
    ]


def test_history_after_two_turns_has_six_entries(fake_client, make_response):
    client = fake_client([make_response("A"), make_response("B")])
    session = make_session(client)

    session.send("one")
    session.send("two")

    kinds = [e["role"] if isinstance(e, dict) else e.type for e in session.history]
    assert kinds == ["user", "reasoning", "message", "user", "reasoning", "message"]


def test_instructions_are_sent_every_call_but_never_stored(fake_client, make_response):
    client = fake_client([make_response("A"), make_response("B")])
    session = make_session(client)

    session.send("one")
    session.send("two")

    assert [call["instructions"] for call in client.calls] == [INSTRUCTIONS, INSTRUCTIONS]
    assert INSTRUCTIONS not in str(session.history)


def test_failed_call_leaves_history_unchanged(fake_client, make_response, connection_error):
    client = fake_client([make_response("Hi!"), connection_error()])
    session = make_session(client)
    session.send("Hello")
    before = list(session.history)

    with pytest.raises(openai.APIConnectionError):
        session.send("Are you there?")

    # The failed user message was removed again. Otherwise the next call would
    # send two user messages in a row, with no answer between them.
    assert session.history == before
