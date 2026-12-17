"""Shape 3, conditional: classify, then pick_flow sends the message to ONE flow.

No model and no network: these tests are free and give the same result every time.
"""
import io
import sys

import pytest

from langgraph_agent.workflows.s07_conditional import build_graph, classify, main, pick_flow, run_in_ticks

COMPLAINT_REPLY = "Sorry! Let's file a complaint."
SALES_REPLY = "Happy to help you choose a tea."


@pytest.mark.parametrize("message", ["My parcel arrived broken", "It came LATE", "I want a refund"])
def test_complaints_go_to_the_complaint_flow(message):
    result = build_graph().invoke({"message": message})

    assert result["kind"] == "complaint"
    assert result["reply"] == COMPLAINT_REPLY


@pytest.mark.parametrize("message", ["Which tea is good at night?", "Do you sell oolong?"])
def test_questions_go_to_the_sales_flow(message):
    result = build_graph().invoke({"message": message})

    assert result["kind"] == "question"
    assert result["reply"] == SALES_REPLY


def test_classify_is_a_node_it_returns_an_update():
    assert classify({"message": "wrong tea in my box"}) == {"kind": "complaint"}


def test_pick_flow_is_a_routing_function_it_returns_a_node_name():
    assert pick_flow({"kind": "complaint"}) == "complaint_flow"
    assert pick_flow({"kind": "question"}) == "sales_flow"


def test_only_one_flow_runs():
    ticks = run_in_ticks(build_graph(), {"message": "My parcel arrived broken"})

    everything_that_ran = [node for ran, _ in ticks for node in ran]
    assert everything_that_ran == ["classify", "complaint_flow"]  # sales_flow never ran


def test_the_picture_shows_conditional_edges_as_dotted_arrows():
    picture = build_graph().get_graph().draw_mermaid()

    assert "classify -.-> complaint_flow" in picture
    assert "classify -.-> sales_flow" in picture


def test_demo_prints_both_runs_and_the_picture(capsys):
    main()

    out = capsys.readouterr().out
    assert COMPLAINT_REPLY in out
    assert SALES_REPLY in out
    assert "classify -.-> complaint_flow" in out


def test_demo_does_not_crash_a_cp1252_screen(monkeypatch):
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)

    main()

    screen.flush()
    assert SALES_REPLY in raw.getvalue().decode("utf-8")
