"""Shape 4, loop: steep, taste, steep again until strong enough, then serve. Plus Trap 3.

No model and no network: these tests are free and give the same result every time.
"""
import io
import sys

import pytest
from langgraph.errors import GraphRecursionError

from langgraph_agent.workflows.s07_loop import RECURSION_LIMIT, build_graph, main, run_in_ticks, taste

CONFIG = {"recursion_limit": RECURSION_LIMIT}


def test_target_3_steeps_three_times_then_serves():
    result = build_graph().invoke({"minutes": 0, "target": 3, "log": []}, CONFIG)

    assert result["minutes"] == 3
    assert result["log"] == ["steeped 1 min", "steeped 2 min", "steeped 3 min", "served"]


def test_target_3_takes_4_ticks():
    ticks = run_in_ticks(build_graph(), {"minutes": 0, "target": 3, "log": []}, CONFIG)

    assert [ran for ran, _ in ticks] == [["steep"], ["steep"], ["steep"], ["serve"]]


def test_target_1_steeps_once_then_serves():
    result = build_graph().invoke({"minutes": 0, "target": 1, "log": []}, CONFIG)

    assert result["log"] == ["steeped 1 min", "served"]


def test_taste_points_back_to_steep_until_strong_enough():
    assert taste({"minutes": 2, "target": 3}) == "steep"  # go BACK
    assert taste({"minutes": 3, "target": 3}) == "serve"


def test_we_set_our_own_small_limit():
    # The default is 10,007 ticks. For an agent that pays for every model call, far too many.
    assert RECURSION_LIMIT == 10


def test_trap_3_a_loop_that_never_gets_there_hits_the_limit():
    with pytest.raises(GraphRecursionError):
        build_graph().invoke({"minutes": 0, "target": 100, "log": []}, CONFIG)


def test_demo_prints_the_result_the_picture_and_the_trap(capsys):
    main()

    out = capsys.readouterr().out
    assert "served after 3 minutes" in out
    assert "steep -.-> steep" in out  # the dotted arrow that points BACK
    assert "GraphRecursionError" in out


def test_demo_does_not_crash_a_cp1252_screen(monkeypatch):
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)

    main()

    screen.flush()
    assert "served after 3 minutes" in raw.getvalue().decode("utf-8")
