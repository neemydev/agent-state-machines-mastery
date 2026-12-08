"""Loop guards: a round limit, and tool errors sent back to the model instead of crashing."""
import json
import os

import pytest
from dotenv import dotenv_values
from openai import OpenAI

from vanilla_agent.s04_guarded_agent import (
    LIMIT_MESSAGE,
    MAX_ROUNDS,
    TOOL_FUNCTIONS,
    TOOLS,
    look_up_tea,
    main,
    run_agent,
)


def fake_input(*lines):
    """Stands in for input(): returns the given lines one by one, like a user typing."""
    answers = iter(lines)
    return lambda prompt: next(answers)


def tool_results(request: dict) -> list[str]:
    """The `output` of every function_call_output item in one request."""
    return [
        item["output"]
        for item in request["input"]
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    ]


def always_asks_for_a_tool(make_tool_calls, count: int) -> list:
    """`count` replies that each ask for a tool, like a model that never stops."""
    return [make_tool_calls(("list_teas", {}, f"call_{n}")) for n in range(count)]


# --- Guard 1: the round limit -------------------------------------------------


def test_round_limit_stops_after_max_rounds(fake_client, make_tool_calls):
    client = fake_client(always_asks_for_a_tool(make_tool_calls, MAX_ROUNDS))
    history = [{"role": "user", "content": "Loop forever"}]

    answer, rounds = run_agent(client, history)

    assert MAX_ROUNDS == 5
    assert len(client.calls) == 5  # no 6th call (the fake would fail: it has no 6th reply)
    assert (answer, rounds) == (LIMIT_MESSAGE, 5)
    assert history[-1] == {"role": "assistant", "content": LIMIT_MESSAGE}


def test_answer_before_the_limit(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("list_teas", {}, "call_1")), make_response("We sell three teas.")])

    answer, rounds = run_agent(client, [{"role": "user", "content": "Which teas?"}])

    assert (answer, rounds) == ("We sell three teas.", 2)


def test_chat_continues_after_the_limit(fake_client, make_tool_calls, make_response, capsys):
    stuck = always_asks_for_a_tool(make_tool_calls, MAX_ROUNDS)
    client = fake_client([*stuck, make_response("Hello again!")])

    main(input_fn=fake_input("Loop forever", "Hi", "/quit"), client=client)

    question_2 = client.calls[5]["input"]
    assert question_2[0] == {"role": "user", "content": "Loop forever"}  # question 1 is still remembered
    assert question_2[-2:] == [
        {"role": "assistant", "content": LIMIT_MESSAGE},
        {"role": "user", "content": "Hi"},
    ]
    screen = capsys.readouterr().out
    assert "answer (5 rounds, limit reached):" in screen
    assert "answer (1 rounds): Hello again!" in screen


# --- Guard 2: tool errors become results ---------------------------------------


def test_unknown_tea_returns_a_helpful_error():
    result = json.loads(look_up_tea("jasmine"))  # no KeyError

    assert "jasmine" in result["error"]
    assert "list_teas" in result["error"]  # tells the model what to do next


def test_made_up_tool_is_caught(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("look_up_coffee", {"coffee": "latte"}, "call_1")), make_response("No coffee.")])

    answer, rounds = run_agent(client, [{"role": "user", "content": "Coffee?"}])

    assert tool_results(client.calls[1]) == ['{"error": "look_up_coffee failed: KeyError"}']
    assert (answer, rounds) == ("No coffee.", 2)  # the loop went on


def test_wrong_arguments_are_caught(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("look_up_tea", {"name": "green"}, "call_1")), make_response("Done.")])

    run_agent(client, [{"role": "user", "content": "Green?"}])

    assert tool_results(client.calls[1]) == ['{"error": "look_up_tea failed: TypeError"}']


def test_broken_delivery_tool_is_caught_with_a_safe_message(fake_client, make_tool_calls, make_response):
    client = fake_client(
        [make_tool_calls(("check_delivery", {"postcode": "LS1"}, "call_1")), make_response("Can't check now.")]
    )

    run_agent(client, [{"role": "user", "content": "Deliver to LS1?"}])

    [result] = tool_results(client.calls[1])
    assert result == '{"error": "check_delivery failed: ConnectionError"}'
    assert "delivery service is down" not in result  # the raw error message never reaches the model


def test_tool_names_match_the_functions():
    """Weak spot 3: a tool added in one place but not the other fails here."""
    assert {tool["name"] for tool in TOOLS} == set(TOOL_FUNCTIONS)


# --- Real API ------------------------------------------------------------------

API_KEY = os.environ.get("OPENAI_API_KEY") or dotenv_values().get("OPENAI_API_KEY")


@pytest.mark.skipif(not API_KEY, reason="OPENAI_API_KEY is not set (in the environment or .env)")
def test_real_api_survives_the_broken_delivery_tool():
    history = [{"role": "user", "content": "Can you deliver to LS1?"}]

    answer, rounds = run_agent(OpenAI(api_key=API_KEY), history)  # must not crash

    outputs = [item["output"] for item in history if isinstance(item, dict) and item.get("type") == "function_call_output"]
    assert any('"error"' in output for output in outputs)
    assert answer.strip()
