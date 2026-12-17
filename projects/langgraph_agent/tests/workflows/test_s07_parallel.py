"""Shape 2, parallel: three checks in the same tick, then summarise. Plus Trap 1 and Trap 2.

No model and no network: these tests are free and give the same result every time.
"""
import io
import sys

import pytest
from langgraph.errors import InvalidUpdateError

from langgraph_agent.workflows.s07_parallel import (
    build_graph,
    build_join_graph,
    build_notes_graph,
    main,
    run_in_ticks,
)


def test_the_three_checks_run_in_the_same_tick():
    ticks = run_in_ticks(build_graph(), {"tea": "green"})

    assert len(ticks) == 2
    assert set(ticks[0][0]) == {"check_stock", "check_price", "check_delivery"}  # ONE tick, three steps
    assert ticks[1][0] == ["summarise"]


def test_summary_for_green_tea():
    result = build_graph().invoke({"tea": "green"})

    assert result["summary"] == "green: in stock, £4.50/100g, 2 days"


def test_oolong_is_out_of_stock():
    result = build_graph().invoke({"tea": "oolong"})

    assert result["summary"] == "oolong: out of stock, £6.00/100g, 2 days"


# --- Trap 1: two parallel steps write the SAME key -----------------------------


def test_trap_1_same_key_without_a_reducer_fails():
    with pytest.raises(InvalidUpdateError, match="Can receive only one value per step"):
        build_notes_graph(with_reducer=False).invoke({"notes": []})


def test_trap_1_same_key_with_a_reducer_keeps_both():
    result = build_notes_graph(with_reducer=True).invoke({"notes": []})

    # Any order: the order of parallel results is not promised.
    assert sorted(result["notes"]) == ["price ok", "stock ok"]


# --- Trap 2: branches of different lengths ---------------------------------------


def test_trap_2_separate_edges_run_the_join_twice():
    result = build_join_graph(wait_for_all=False).invoke({"log": []})

    assert result["log"].count("confirm_order") == 2


def test_trap_2_a_list_edge_runs_the_join_once_after_both_branches():
    result = build_join_graph(wait_for_all=True).invoke({"log": []})

    assert result["log"].count("confirm_order") == 1
    assert result["log"][-1] == "confirm_order"  # it ran last, after the long branch


# --- The demo ---------------------------------------------------------------------


def test_demo_prints_the_result_the_picture_and_the_traps(capsys):
    main()

    out = capsys.readouterr().out
    assert "green: in stock, £4.50/100g, 2 days" in out
    assert "__start__ --> check_stock" in out
    assert "InvalidUpdateError" in out
    assert "confirm_order ran 2 times" in out
    assert "confirm_order ran 1 time" in out


def test_demo_does_not_crash_a_cp1252_screen(monkeypatch):
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)

    main()

    screen.flush()
    assert "£4.50" in raw.getvalue().decode("utf-8")
