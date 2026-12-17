"""Shape 1, sequential: find_price → add_postage → write_receipt.

No model and no network: these tests are free and give the same result every time.
"""
import io
import sys

import pytest

from langgraph_agent.workflows.s07_sequential import build_graph, find_price, main, run_in_ticks


def test_200g_green_tea_costs_9_plus_3_postage():
    result = build_graph().invoke({"tea": "green", "grams": 200})

    assert result["price"] == pytest.approx(9.00)
    assert result["total"] == pytest.approx(12.00)  # under £20, so £3 postage
    assert result["receipt"] == "200g green tea: £12.00"


def test_exactly_20_pounds_gets_free_postage():
    # The edge: 400 g earl grey = £20.00. "Free from £20" includes £20 itself.
    result = build_graph().invoke({"tea": "earl grey", "grams": 400})

    assert result["total"] == pytest.approx(20.00)


def test_500g_oolong_gets_free_postage():
    result = build_graph().invoke({"tea": "oolong", "grams": 500})

    assert result["total"] == pytest.approx(30.00)
    assert result["receipt"] == "500g oolong tea: £30.00"


def test_a_node_returns_only_what_it_changed():
    # A node does not return the whole state. Only the new key. LangGraph merges it in.
    assert find_price({"tea": "green", "grams": 200}) == {"price": pytest.approx(9.00)}


def test_the_steps_run_one_per_tick_in_order():
    ticks = run_in_ticks(build_graph(), {"tea": "green", "grams": 200})

    assert [ran for ran, _ in ticks] == [["find_price"], ["add_postage"], ["write_receipt"]]


def test_the_state_grows_one_key_per_tick():
    ticks = run_in_ticks(build_graph(), {"tea": "green", "grams": 200})

    assert "price" in ticks[0][1] and "total" not in ticks[0][1]
    assert "total" in ticks[1][1] and "receipt" not in ticks[1][1]
    assert ticks[2][1]["receipt"] == "200g green tea: £12.00"


def test_demo_prints_the_result_and_the_picture(capsys):
    main()

    out = capsys.readouterr().out
    assert "200g green tea: £12.00" in out
    assert "find_price --> add_postage" in out  # a line of the Mermaid picture


def test_demo_does_not_crash_a_cp1252_screen(monkeypatch):
    # Windows trap: piped output uses cp1252, which has no "→". main() must switch the screen to UTF-8.
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)

    main()

    screen.flush()
    assert "£12.00" in raw.getvalue().decode("utf-8")
