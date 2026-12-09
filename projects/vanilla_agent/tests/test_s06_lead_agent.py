"""The lead capture agent: a step picks the tools (A), blocks wrong calls (B), and moves only when a tool worked (C)."""
import io
import json
import os
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values
from openai import OpenAI

from vanilla_agent import s06_lead_agent
from vanilla_agent.s06_lead_agent import (
    LIMIT_MESSAGE,
    MOVES,
    START,
    STEP_PROMPTS,
    STEP_TOOLS,
    TOOL_FUNCTIONS,
    TOOLS,
    main,
    run_agent,
)

GOOD_LEAD = {"name": "Sam Test", "email": "sam@example.com", "quantity": "20 kg green"}


@pytest.fixture(autouse=True)
def leads_file(tmp_path, monkeypatch):
    """Every test saves leads to a temporary file, never to the real data/leads.jsonl."""
    path = tmp_path / "leads.jsonl"
    monkeypatch.setattr(s06_lead_agent, "LEADS_FILE", path)
    return path


def saved_leads(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def new_state(step: str = START, question: str = "Hi") -> dict:
    return {"step": step, "history": [{"role": "user", "content": question}]}


def tools_sent(request: dict) -> list[str]:
    return [tool["name"] for tool in request["tools"]]


def tool_results(request: dict) -> list[str]:
    return [
        item["output"]
        for item in request["input"]
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    ]


def fake_input(*lines):
    answers = iter(lines)
    return lambda prompt: next(answers)


# --- STEP A: the step picks the tools and the prompt -------------------------------


def test_a_new_chat_starts_in_browsing_with_the_browsing_tools(fake_client, make_response):
    client = fake_client([make_response("Hello!")])
    state = new_state()

    run_agent(client, state)

    assert START == "browsing"
    assert tools_sent(client.calls[0]) == ["list_teas", "look_up_tea", "start_lead"]
    assert STEP_PROMPTS["browsing"] in client.calls[0]["instructions"]


def test_normal_chat_does_not_move_the_step(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("list_teas", {}, "call_1")), make_response("Green, black, oolong.")])
    state = new_state(question="What do you sell?")

    run_agent(client, state)

    assert state["step"] == "browsing"


def test_start_lead_moves_the_step_and_the_next_round_gets_new_tools(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("start_lead", {"interest": "bulk tea"}, "call_1")), make_response("Your name?")])
    state = new_state(question="I want to buy teas in bulk")

    run_agent(client, state)

    assert state["step"] == "collecting_lead"
    assert tools_sent(client.calls[1]) == ["look_up_tea", "save_lead"]  # round 2 of the SAME question
    assert STEP_PROMPTS["collecting_lead"] in client.calls[1]["instructions"]


def test_lead_saved_has_no_save_lead():
    assert "save_lead" not in STEP_TOOLS["lead_saved"]  # so a lead is saved once per chat


# --- save_lead and STEP C: move only when the tool worked ------------------------


def test_good_details_save_one_lead_and_move_the_step(fake_client, make_tool_calls, make_response, leads_file):
    client = fake_client([make_tool_calls(("save_lead", GOOD_LEAD, "call_1")), make_response("Thanks, Sam!")])
    state = new_state(step="collecting_lead")

    run_agent(client, state)

    assert saved_leads(leads_file) == [GOOD_LEAD]
    assert state["step"] == "lead_saved"


def test_a_bad_email_saves_nothing_and_the_step_stays(fake_client, make_tool_calls, make_response, leads_file):
    bad = {**GOOD_LEAD, "email": "sam.at.example"}
    client = fake_client([make_tool_calls(("save_lead", bad, "call_1")), make_response("Could you check your email?")])
    state = new_state(step="collecting_lead")

    run_agent(client, state)

    assert tool_results(client.calls[1]) == ['{"error": "That email looks wrong. Ask the customer again."}']
    assert saved_leads(leads_file) == []
    assert state["step"] == "collecting_lead"


def test_an_empty_field_saves_nothing_and_the_step_stays(fake_client, make_tool_calls, make_response, leads_file):
    empty = {**GOOD_LEAD, "quantity": "  "}
    client = fake_client([make_tool_calls(("save_lead", empty, "call_1")), make_response("How much do you need?")])
    state = new_state(step="collecting_lead")

    run_agent(client, state)

    assert tool_results(client.calls[1]) == ['{"error": "Missing: quantity. Ask the customer for it."}']
    assert saved_leads(leads_file) == []
    assert state["step"] == "collecting_lead"


# --- STEP B: the second lock ------------------------------------------------------


def test_save_lead_in_browsing_is_blocked(fake_client, make_tool_calls, make_response, leads_file):
    client = fake_client([make_tool_calls(("save_lead", GOOD_LEAD, "call_1")), make_response("Hi!")])
    state = new_state()

    run_agent(client, state)

    assert tool_results(client.calls[1]) == ['{"error": "save_lead is not allowed in step browsing"}']
    assert saved_leads(leads_file) == []
    assert state["step"] == "browsing"


def test_one_reply_cannot_skip_a_step(fake_client, make_tool_calls, make_response, leads_file):
    """start_lead moves the step, but save_lead in the SAME reply is judged by the step the model saw: browsing."""
    both = make_tool_calls(
        ("start_lead", {"interest": "bulk tea"}, "call_1"),
        ("save_lead", GOOD_LEAD, "call_2"),
    )
    client = fake_client([both, make_response("Your name?")])
    state = new_state(question="Bulk please. I'm Sam Test, sam@example.com, 20 kg green")

    run_agent(client, state)

    assert tool_results(client.calls[1]) == ['{"ok": true}', '{"error": "save_lead is not allowed in step browsing"}']
    assert saved_leads(leads_file) == []
    assert state["step"] == "collecting_lead"


# --- The chat: the step carries across messages -------------------------------------


def test_the_step_carries_across_messages(fake_client, make_tool_calls, make_response):
    client = fake_client(
        [
            make_tool_calls(("start_lead", {"interest": "bulk tea"}, "call_1")),
            make_response("Your name, email and how much?"),
            make_response("And your email?"),
        ]
    )

    main(input_fn=fake_input("I want to buy teas in bulk", "I'm Sam", "/quit"), client=client)

    assert tools_sent(client.calls[2]) == ["look_up_tea", "save_lead"]  # message 2 starts in collecting_lead


def test_the_round_limit_still_works_and_keeps_the_step(fake_client, make_tool_calls):
    replies = [make_tool_calls(("start_lead", {"interest": "bulk"}, "call_0"))]
    replies += [make_tool_calls(("look_up_tea", {"tea": "green"}, f"call_{n}")) for n in range(1, 5)]
    client = fake_client(replies)
    state = new_state(question="Loop")

    answer, rounds = run_agent(client, state)

    assert (answer, rounds) == (LIMIT_MESSAGE, 5)
    assert state["step"] == "collecting_lead"


# --- The tables: no drift -------------------------------------------------------------


def test_the_tables_agree():
    schema_names = {tool["name"] for tool in TOOLS}
    assert set(STEP_PROMPTS) == set(STEP_TOOLS)  # every step has a prompt and a tool list
    for step, tool_names in STEP_TOOLS.items():
        assert tool_names, f"step {step} sends no tools"
        for name in tool_names:
            assert name in schema_names and name in TOOL_FUNCTIONS
    for (step, tool), next_step in MOVES.items():
        assert tool in STEP_TOOLS[step], f"{tool} moves {step} but is not allowed there"
        assert next_step in STEP_TOOLS


def test_every_step_can_be_reached_from_the_start():
    reached = {START}
    for _ in STEP_TOOLS:
        reached |= {next_step for (step, _tool), next_step in MOVES.items() if step in reached}
    assert reached == set(STEP_TOOLS)


# --- Windows and privacy -----------------------------------------------------------------


def test_the_step_arrow_does_not_crash_a_cp1252_screen(monkeypatch, fake_client, make_tool_calls, make_response):
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)
    client = fake_client([make_tool_calls(("start_lead", {"interest": "bulk"}, "call_1")), make_response("Name?")])

    main(input_fn=fake_input("Bulk please", "/quit"), client=client)

    screen.flush()
    assert "step: browsing → collecting_lead" in raw.getvalue().decode("utf-8")


def test_saved_leads_are_kept_out_of_git():
    gitignore = Path(__file__).parents[3] / ".gitignore"
    assert "data/" in gitignore.read_text(encoding="utf-8").splitlines()


# --- Real API ------------------------------------------------------------------------------

API_KEY = os.environ.get("OPENAI_API_KEY") or dotenv_values().get("OPENAI_API_KEY")


@pytest.mark.skipif(not API_KEY, reason="OPENAI_API_KEY is not set (in the environment or .env)")
def test_real_api_captures_a_lead(leads_file):
    client = OpenAI(api_key=API_KEY)
    state = {"step": START, "history": []}

    for message in ["I want to buy teas in bulk", "I'm Sam Test, sam@example.com, 20 kg of green tea"]:
        state["history"].append({"role": "user", "content": message})
        run_agent(client, state)

    assert state["step"] == "lead_saved"
    [lead] = saved_leads(leads_file)
    assert lead["email"] == "sam@example.com"
