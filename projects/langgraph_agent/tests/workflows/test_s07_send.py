"""Shape 5, Send: one price_item worker per tea in the basket, then add_up.

No model and no network: these tests are free and give the same result every time.
"""
import io
import sys

import pytest

from langgraph_agent.workflows.s07_send import build_graph, main, price_item, run_in_ticks


def test_three_teas_make_three_lines_and_a_total():
    result = build_graph().invoke({"basket": ["green", "oolong", "earl grey"]})

    # A set: the order of parallel results is not promised.
    assert set(result["lines"]) == {("green", 4.50), ("oolong", 6.00), ("earl grey", 5.00)}
    assert result["total"] == pytest.approx(15.50)


def test_the_three_workers_run_in_the_same_tick():
    ticks = run_in_ticks(build_graph(), {"basket": ["green", "oolong", "earl grey"]})

    assert ticks[0][0] == ["price_item", "price_item", "price_item"]  # 3 runs of ONE node
    assert ticks[1][0] == ["add_up"]


def test_one_tea_makes_one_line():
    result = build_graph().invoke({"basket": ["oolong"]})

    assert result["lines"] == [("oolong", 6.00)]
    assert result["total"] == pytest.approx(6.00)


def test_an_empty_basket_still_gives_a_total():
    # Without the fix, no Send is made, the graph ends silently, and "total" is missing.
    result = build_graph().invoke({"basket": []})

    assert result["total"] == 0


def test_a_worker_gets_only_its_own_small_input():
    assert price_item({"tea": "oolong"}) == {"lines": [("oolong", 6.00)]}


def test_demo_prints_the_total_and_the_picture(capsys):
    main()

    out = capsys.readouterr().out
    assert "total: £15.50" in out
    assert "price_item --> add_up" in out


def test_demo_does_not_crash_a_cp1252_screen(monkeypatch):
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)

    main()

    screen.flush()
    assert "£15.50" in raw.getvalue().decode("utf-8")
