"""One tool call: the model asks, our code runs the tool, the model answers."""
import json
import os

import pytest
from dotenv import dotenv_values
from openai import OpenAI

from vanilla_agent.s02_one_tool_call import TOOLS, ask, look_up_tea

QUESTION = {"role": "user", "content": "How much is your oolong?"}


def test_one_tool_call(fake_client, make_tool_calls, make_response):
    call_1 = make_tool_calls(("look_up_tea", {"tea": "oolong"}, "call_1"))
    client = fake_client([call_1, make_response("Oolong is £12.00.")])

    answer = ask(client, "How much is your oolong?")

    assert answer == "Oolong is £12.00."
    # Call 2 sends: the question, the model's request, then OUR result with the SAME call_id.
    assert client.calls[1]["input"] == [
        QUESTION,
        *call_1.output,
        {"type": "function_call_output", "call_id": "call_1", "output": look_up_tea("oolong")},
    ]


def test_two_tool_calls_in_one_reply(fake_client, make_tool_calls, make_response):
    call_1 = make_tool_calls(
        ("look_up_tea", {"tea": "green"}, "call_1"),
        ("look_up_tea", {"tea": "black"}, "call_2"),
    )
    client = fake_client([call_1, make_response("Both answered.")])

    ask(client, "Is green in stock, and how much is black?")

    results = [item for item in client.calls[1]["input"] if isinstance(item, dict) and "call_id" in item]
    assert results == [
        {"type": "function_call_output", "call_id": "call_1", "output": look_up_tea("green")},
        {"type": "function_call_output", "call_id": "call_2", "output": look_up_tea("black")},
    ]


def test_tools_are_sent_on_both_calls(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("look_up_tea", {"tea": "green"}, "call_1")), make_response("Hi")])

    ask(client, "How much is green tea?")

    assert [call["tools"] for call in client.calls] == [TOOLS, TOOLS]


def test_no_tool_needed(fake_client, make_response):
    call_1 = make_response("Hello!")
    client = fake_client([call_1, make_response("Hello there!")])

    answer = ask(client, "Hi")

    assert answer == "Hello there!"
    assert client.calls[1]["input"] == [{"role": "user", "content": "Hi"}, *call_1.output]  # no tool result


def test_look_up_tea_returns_a_json_string():
    result = look_up_tea("green")

    assert isinstance(result, str)
    assert json.loads(result) == {"price": 8.5, "in_stock": 12}


API_KEY = os.environ.get("OPENAI_API_KEY") or dotenv_values().get("OPENAI_API_KEY")


@pytest.mark.skipif(not API_KEY, reason="OPENAI_API_KEY is not set (in the environment or .env)")
def test_real_api_uses_the_tool():
    answer = ask(OpenAI(api_key=API_KEY), "How much is your oolong?")

    assert "12" in answer  # the model can only know the price (£12.00) by calling the tool
