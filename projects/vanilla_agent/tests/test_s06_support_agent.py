"""The support agent: a hub step (browsing) with two workflows, leads and complaints.

New since test_s06_lead_agent.py: look tools in every step, go_back, email OR phone, complaints with tickets,
and the B check against the step the model saw AND the step now (the loophole fix, Finding 5).
"""
import io
import json
import os
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values
from openai import OpenAI

from vanilla_agent import s06_support_agent
from vanilla_agent.s06_support_agent import (
    ALWAYS_TOOLS,
    LIMIT_MESSAGE,
    MOVES,
    START,
    STEP_PROMPTS,
    STEP_TOOLS,
    TOOL_FUNCTIONS,
    TOOLS,
    file_complaint,
    main,
    run_agent,
    save_lead,
    tools_for,
)

GOOD_LEAD = {"name": "Sam Test", "email": "sam@example.com", "phone": "", "quantity": "20 kg green"}
GOOD_COMPLAINT = {"order_number": "LK-1042", "problem": "arrived broken"}


@pytest.fixture(autouse=True)
def leads_file(tmp_path, monkeypatch):
    """Every test saves leads to a temporary file, never to the real data/leads.jsonl."""
    path = tmp_path / "leads.jsonl"
    monkeypatch.setattr(s06_support_agent, "LEADS_FILE", path)
    return path


@pytest.fixture(autouse=True)
def complaints_file(tmp_path, monkeypatch):
    """The same for complaints: a temporary file, never data/complaints.jsonl."""
    path = tmp_path / "complaints.jsonl"
    monkeypatch.setattr(s06_support_agent, "COMPLAINTS_FILE", path)
    return path


def saved_lines(path: Path) -> list[dict]:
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


# --- The loophole (Finding 5): B checks the step the model saw AND the step now ------------


def test_two_save_leads_in_one_reply_save_only_one_lead(fake_client, make_tool_calls, make_response, leads_file):
    """The first save_lead moves the step to browsing. The second is judged by the step NOW, so it is blocked."""
    twice = make_tool_calls(("save_lead", GOOD_LEAD, "call_1"), ("save_lead", GOOD_LEAD, "call_2"))
    client = fake_client([twice, make_response("Thanks, Sam!")])
    state = new_state(step="collecting_lead")

    run_agent(client, state)

    assert len(saved_lines(leads_file)) == 1
    assert tool_results(client.calls[1])[1] == '{"error": "save_lead is not allowed in step browsing"}'
    assert state["step"] == "browsing"


def test_a_tool_the_model_did_not_see_is_blocked(fake_client, make_tool_calls, make_response):
    """go_back moves to browsing. start_complaint in the SAME reply was not in the step the model saw."""
    both = make_tool_calls(("go_back", {"reason": "complaint"}, "call_1"), ("start_complaint", {"about": "broken"}, "call_2"))
    client = fake_client([both, make_response("What happened?")])
    state = new_state(step="collecting_lead")

    run_agent(client, state)

    assert tool_results(client.calls[1]) == [
        '{"ok": true}',
        '{"error": "start_complaint is not allowed in step collecting_lead"}',
    ]
    assert state["step"] == "browsing"


# --- STEP A: look tools in every step, action tools only in their own step -----------------


@pytest.mark.parametrize(
    ("step", "expected"),
    [
        ("browsing", ["list_teas", "look_up_tea", "start_lead", "start_complaint"]),
        ("collecting_lead", ["list_teas", "look_up_tea", "save_lead", "go_back"]),
        ("collecting_complaint", ["list_teas", "look_up_tea", "file_complaint", "go_back"]),
    ],
)
def test_each_step_sends_its_tools_and_its_prompt(step, expected, fake_client, make_response):
    client = fake_client([make_response("Hello!")])

    run_agent(client, new_state(step=step))

    assert tools_sent(client.calls[0]) == expected
    assert sorted(tools_for(step)) == sorted(expected)
    assert STEP_PROMPTS[step] in client.calls[0]["instructions"]


def test_the_look_tools_are_in_every_step():
    assert ALWAYS_TOOLS == ["list_teas", "look_up_tea"]
    for step in STEP_TOOLS:
        assert set(ALWAYS_TOOLS) <= set(tools_for(step))


def test_a_new_chat_starts_in_browsing():
    assert START == "browsing"


# --- The complaint workflow -----------------------------------------------------------------


def test_start_complaint_moves_to_collecting_complaint(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("start_complaint", {"about": "broken"}, "call_1")), make_response("Order number?")])
    state = new_state(question="My order arrived broken")

    run_agent(client, state)

    assert state["step"] == "collecting_complaint"


def test_a_good_complaint_gets_a_ticket_and_goes_back_to_browsing(
    fake_client, make_tool_calls, make_response, complaints_file
):
    client = fake_client([make_tool_calls(("file_complaint", GOOD_COMPLAINT, "call_1")), make_response("Sorry! T-0001.")])
    state = new_state(step="collecting_complaint")

    run_agent(client, state)

    result = json.loads(tool_results(client.calls[1])[0])
    assert result["ticket"] == "T-0001"
    assert "T-0001" in result["tell_customer"]  # the tool result tells the model what to say
    assert saved_lines(complaints_file) == [{"ticket": "T-0001", "order_number": "LK-1042", "problem": "arrived broken"}]
    assert state["step"] == "browsing"


def test_the_next_complaint_gets_the_next_ticket(complaints_file):
    first = json.loads(file_complaint(**GOOD_COMPLAINT))
    second = json.loads(file_complaint(order_number="LK-2001", problem="wrong tea"))

    assert (first["ticket"], second["ticket"]) == ("T-0001", "T-0002")
    assert [line["ticket"] for line in saved_lines(complaints_file)] == ["T-0001", "T-0002"]


@pytest.mark.parametrize("order_number", ["1042", "LK-12", "LK-12345", "LK-10a2", "XX-1042", ""])
def test_a_badly_formed_order_number_is_refused(order_number, complaints_file):
    result = file_complaint(order_number=order_number, problem="arrived broken")

    assert result == '{"error": "That order number looks wrong. It looks like LK-1001. Ask the customer again."}'
    assert saved_lines(complaints_file) == []


def test_a_lowercase_order_number_is_accepted_and_tidied(complaints_file):
    file_complaint(order_number="  lk-1042 ", problem="arrived broken")

    assert saved_lines(complaints_file)[0]["order_number"] == "LK-1042"


def test_an_empty_problem_is_refused(complaints_file):
    result = file_complaint(order_number="LK-1042", problem="   ")

    assert result == '{"error": "Missing: problem. Ask the customer what went wrong."}'
    assert saved_lines(complaints_file) == []


def test_a_refused_complaint_does_not_move_the_step(fake_client, make_tool_calls, make_response, complaints_file):
    bad = {"order_number": "1042", "problem": "arrived broken"}
    client = fake_client([make_tool_calls(("file_complaint", bad, "call_1")), make_response("Could you check it?")])
    state = new_state(step="collecting_complaint")

    run_agent(client, state)

    assert saved_lines(complaints_file) == []
    assert state["step"] == "collecting_complaint"


# --- The lead workflow: email OR phone (Finding 3) -------------------------------------------


@pytest.mark.parametrize(
    ("email", "phone"),
    [("sam@example.com", ""), ("", "07700 900123"), ("sam@example.com", "+44 7700 900123")],
)
def test_a_lead_needs_an_email_or_a_phone(email, phone, leads_file):
    result = json.loads(save_lead(name="Sam Test", email=email, phone=phone, quantity="20 kg green"))

    assert result["saved"] is True
    assert saved_lines(leads_file) == [{"name": "Sam Test", "email": email, "phone": phone, "quantity": "20 kg green"}]


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"email": "", "phone": " "}, "Missing: an email or a phone number. Ask the customer for one of them."),
        ({"name": ""}, "Missing: name. Ask the customer for it."),
        ({"quantity": "  "}, "Missing: quantity. Ask the customer for it."),
        ({"email": "sam.at.example"}, "That email looks wrong. Ask the customer again."),
        ({"email": "", "phone": "abc"}, "That phone number looks wrong. Ask the customer again."),
        ({"email": "", "phone": "12345"}, "That phone number looks wrong. Ask the customer again."),
    ],
)
def test_a_bad_lead_is_refused(changes, error, leads_file):
    result = save_lead(**{**GOOD_LEAD, **changes})

    assert result == json.dumps({"error": error})
    assert saved_lines(leads_file) == []


def test_a_saved_lead_goes_back_to_browsing_and_says_what_to_tell(
    fake_client, make_tool_calls, make_response, leads_file
):
    client = fake_client([make_tool_calls(("save_lead", GOOD_LEAD, "call_1")), make_response("Thanks, Sam!")])
    state = new_state(step="collecting_lead")

    run_agent(client, state)

    result = json.loads(tool_results(client.calls[1])[0])
    assert result["saved"] is True and result["tell_customer"]
    assert len(saved_lines(leads_file)) == 1
    assert state["step"] == "browsing"


# --- go_back and the hub (Findings 1 and 4) --------------------------------------------------


@pytest.mark.parametrize("step", ["collecting_lead", "collecting_complaint"])
def test_go_back_returns_to_the_hub(step, fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("go_back", {"reason": "never mind"}, "call_1")), make_response("No problem!")])
    state = new_state(step=step, question="Never mind")

    run_agent(client, state)

    assert state["step"] == "browsing"


def test_go_back_is_blocked_in_the_hub(fake_client, make_tool_calls, make_response):
    client = fake_client([make_tool_calls(("go_back", {"reason": "?"}, "call_1")), make_response("Hi!")])
    state = new_state()

    run_agent(client, state)

    assert tool_results(client.calls[1]) == ['{"error": "go_back is not allowed in step browsing"}']
    assert state["step"] == "browsing"


def test_switching_workflows_in_one_message(fake_client, make_tool_calls, make_response):
    """Round 1 go_back, round 2 start_complaint, round 3 the answer. All inside ONE customer message."""
    client = fake_client(
        [
            make_tool_calls(("go_back", {"reason": "wants to complain"}, "call_1")),
            make_tool_calls(("start_complaint", {"about": "broken order"}, "call_2")),
            make_response("Sorry! What is your order number?"),
        ]
    )
    state = new_state(step="collecting_lead", question="Never mind, my last order arrived broken")

    answer, rounds = run_agent(client, state)

    assert rounds == 3
    assert state["step"] == "collecting_complaint"
    assert tools_sent(client.calls[1]) == ["list_teas", "look_up_tea", "start_lead", "start_complaint"]


def test_after_a_lead_a_complaint_can_start(fake_client, make_tool_calls, make_response, leads_file):
    client = fake_client(
        [
            make_tool_calls(("save_lead", GOOD_LEAD, "call_1")),
            make_tool_calls(("start_complaint", {"about": "old order"}, "call_2")),
            make_response("Sure. What is the order number?"),
        ]
    )
    state = new_state(step="collecting_lead")

    run_agent(client, state)

    assert len(saved_lines(leads_file)) == 1
    assert state["step"] == "collecting_complaint"


# --- The chat ---------------------------------------------------------------------------------


def test_the_step_carries_across_messages(fake_client, make_tool_calls, make_response):
    client = fake_client(
        [
            make_tool_calls(("start_complaint", {"about": "broken"}, "call_1")),
            make_response("Sorry! What is your order number?"),
            make_response("And what went wrong?"),
        ]
    )

    main(input_fn=fake_input("My order arrived broken", "LK-1042", "/quit"), client=client)

    assert tools_sent(client.calls[2]) == ["list_teas", "look_up_tea", "file_complaint", "go_back"]


def test_the_round_limit_still_works_and_keeps_the_step(fake_client, make_tool_calls):
    replies = [make_tool_calls(("start_complaint", {"about": "broken"}, "call_0"))]
    replies += [make_tool_calls(("look_up_tea", {"tea": "green"}, f"call_{n}")) for n in range(1, 5)]
    client = fake_client(replies)
    state = new_state(question="Loop")

    answer, rounds = run_agent(client, state)

    assert (answer, rounds) == (LIMIT_MESSAGE, 5)
    assert state["step"] == "collecting_complaint"


# --- The tables: no drift, no dead ends -------------------------------------------------------


def test_the_tables_agree():
    schema_names = {tool["name"] for tool in TOOLS}
    assert set(STEP_PROMPTS) == set(STEP_TOOLS)  # every step has a prompt and a tool list
    for step in STEP_TOOLS:
        for name in tools_for(step):
            assert name in schema_names and name in TOOL_FUNCTIONS
    for (step, tool), next_step in MOVES.items():
        assert tool in STEP_TOOLS[step], f"{tool} moves {step} but is not allowed there"
        assert next_step in STEP_TOOLS


def test_every_step_can_be_reached_from_the_start():
    reached = {START}
    for _ in STEP_TOOLS:
        reached |= {next_step for (step, _tool), next_step in MOVES.items() if step in reached}
    assert reached == set(STEP_TOOLS)


def test_the_start_can_be_reached_from_every_step():
    """Rule 5, no dead ends: the same search, run backwards from the hub."""
    can_reach_start = {START}
    for _ in STEP_TOOLS:
        can_reach_start |= {step for (step, _tool), next_step in MOVES.items() if next_step in can_reach_start}
    assert can_reach_start == set(STEP_TOOLS)


# --- Windows -----------------------------------------------------------------------------------


def test_the_step_arrow_does_not_crash_a_cp1252_screen(monkeypatch, fake_client, make_tool_calls, make_response):
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)
    client = fake_client([make_tool_calls(("start_lead", {"interest": "bulk"}, "call_1")), make_response("Name?")])

    main(input_fn=fake_input("Bulk please", "/quit"), client=client)

    screen.flush()
    assert "step: browsing → collecting_lead" in raw.getvalue().decode("utf-8")


# --- Real API ------------------------------------------------------------------------------------

API_KEY = os.environ.get("OPENAI_API_KEY") or dotenv_values().get("OPENAI_API_KEY")
needs_key = pytest.mark.skipif(not API_KEY, reason="OPENAI_API_KEY is not set (in the environment or .env)")


@needs_key
def test_real_api_files_a_complaint_from_one_message(complaints_file):
    client = OpenAI(api_key=API_KEY)
    state = new_state(question="My order LK-1042 arrived broken, the box was crushed")

    run_agent(client, state)

    [complaint] = saved_lines(complaints_file)
    assert (complaint["ticket"], complaint["order_number"]) == ("T-0001", "LK-1042")
    assert state["step"] == "browsing"


@needs_key
def test_real_api_never_mind_goes_back_to_browsing(leads_file):
    client = OpenAI(api_key=API_KEY)
    state = {"step": START, "history": []}

    state["history"].append({"role": "user", "content": "I want to buy tea in bulk"})
    run_agent(client, state)
    assert state["step"] == "collecting_lead"

    state["history"].append({"role": "user", "content": "Never mind, I don't want to buy anything"})
    run_agent(client, state)
    assert state["step"] == "browsing"  # Finding 1: "never mind" is now an event
    assert saved_lines(leads_file) == []
