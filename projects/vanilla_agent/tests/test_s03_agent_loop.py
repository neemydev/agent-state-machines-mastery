"""The agent loop: call the model, run its tools, repeat until it stops asking for tools."""
import json
import os

import pytest
from dotenv import dotenv_values
from openai import OpenAI

from vanilla_agent.s03_agent_loop import TOOLS, list_teas, look_up_tea, main, run_agent

QUESTION = {"role": "user", "content": "What's your cheapest tea that is in stock?"}


def tool_result(call_id: str, output: str) -> dict:
    return {"type": "function_call_output", "call_id": call_id, "output": output}


def fake_input(*lines):
    """Stands in for input(): returns the given lines one by one, like a user typing."""
    answers = iter(lines)
    return lambda prompt: next(answers)


def test_three_rounds(fake_client, make_tool_calls, make_response):
    round_1 = make_tool_calls(("list_teas", {}, "call_1"))
    round_2 = make_tool_calls(
        ("look_up_tea", {"tea": "green"}, "call_2"),
        ("look_up_tea", {"tea": "black"}, "call_3"),
    )
    client = fake_client([round_1, round_2, make_response("Black tea, £6.00.")])

    answer, rounds = run_agent(client, [QUESTION])

    assert answer == "Black tea, £6.00."
    assert rounds == 3
    assert len(client.calls) == 3
    # Call 3 sees everything: the question, every request, and every result with its matching call_id.
    assert client.calls[2]["input"] == [
        QUESTION,
        *round_1.output,
        tool_result("call_1", list_teas()),
        *round_2.output,
        tool_result("call_2", look_up_tea("green")),
        tool_result("call_3", look_up_tea("black")),
    ]


def test_no_tool_needed_makes_one_call(fake_client, make_response):
    client = fake_client([make_response("Hello!")])

    answer, rounds = run_agent(client, [{"role": "user", "content": "Hi"}])

    assert answer == "Hello!"
    assert rounds == 1
    assert len(client.calls) == 1  # spec 002 made a wasted second call here


def test_text_with_a_tool_request_does_not_stop_the_loop(fake_client, make_tool_calls, make_response):
    round_1 = make_tool_calls(("list_teas", {}, "call_1"), text="Let me check...")
    client = fake_client([round_1, make_response("We sell green, black and oolong.")])

    answer, rounds = run_agent(client, [{"role": "user", "content": "Which teas do you sell?"}])

    assert answer == "We sell green, black and oolong."  # not "Let me check..."
    assert rounds == 2


def test_tools_are_sent_on_every_call(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("list_teas", {}, "call_1")), make_response("Done.")])

    run_agent(client, [QUESTION])

    assert [call["tools"] for call in client.calls] == [TOOLS, TOOLS]


def test_chat_remembers_earlier_questions(fake_client, make_tool_calls, make_response):
    green_call = make_tool_calls(("look_up_tea", {"tea": "green"}, "call_1"))
    green_answer = make_response("Green tea is £8.50.")
    black_call = make_tool_calls(("look_up_tea", {"tea": "black"}, "call_2"))
    client = fake_client([green_call, green_answer, black_call, make_response("Black tea is £6.00.")])

    main(input_fn=fake_input("How much is green?", "And black?", "/quit"), client=client)

    # The 2nd question's first call starts with EVERYTHING from the 1st question.
    assert client.calls[2]["input"] == [
        {"role": "user", "content": "How much is green?"},
        *green_call.output,
        tool_result("call_1", look_up_tea("green")),
        *green_answer.output,
        {"role": "user", "content": "And black?"},
    ]


def test_quit_makes_no_model_call(fake_client):
    client = fake_client([])

    main(input_fn=fake_input("/quit"), client=client)

    assert client.calls == []


def test_list_teas_returns_a_json_string():
    result = list_teas()

    assert isinstance(result, str)
    assert json.loads(result) == ["green", "black", "oolong"]


def test_unknown_tea_crashes_the_agent(fake_client, make_tool_calls):
    """A weak spot we keep ON PURPOSE. Section 4 turns this crash into a message the model can read."""
    client = fake_client([make_tool_calls(("look_up_tea", {"tea": "jasmine"}, "call_1"))])

    with pytest.raises(KeyError):
        run_agent(client, [{"role": "user", "content": "How much is jasmine tea?"}])


API_KEY = os.environ.get("OPENAI_API_KEY") or dotenv_values().get("OPENAI_API_KEY")


@pytest.mark.skipif(not API_KEY, reason="OPENAI_API_KEY is not set (in the environment or .env)")
def test_real_api_finds_the_cheapest_tea_in_stock():
    answer, rounds = run_agent(OpenAI(api_key=API_KEY), [QUESTION])

    assert "black" in answer.lower()  # black £6.00 is the cheapest, and it is in stock
    assert rounds >= 2  # the model had to use tools first
