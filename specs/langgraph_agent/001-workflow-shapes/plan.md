# Plan: workflow shapes (spec langgraph_agent/001)

**Status:** Tested
**Date:** 2026-12-15
**Project:** langgraph_agent
**Built from:** [spec.md](spec.md) (Approved)

## Context

Lesson 7.1 taught the five workflow shapes (sequential, parallel, conditional, loop, `Send`) and three traps.
The examples only ran in a scratch folder. There is no LangGraph code in the repo, and no `langgraph_agent` project.
This plan creates that project and builds one small demo file per shape, in a `workflows` folder, with tests for
every shape and every trap. No model: every node is a plain function, so it costs $0. The model comes in 7.2.

## Files that change

**New project**

| File                                                                   | New or changed | What it does                                                                                                                          |
| ---------------------------------------------------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `projects/langgraph_agent/pyproject.toml`                            | new            | Package `langgraph-agent`. Depends on `langgraph>=1.3.3`. Same build setup as `vanilla_agent`.                                  |
| `projects/langgraph_agent/src/langgraph_agent/__init__.py`           | new            | One-line docstring.                                                                                                                   |
| `projects/langgraph_agent/src/langgraph_agent/workflows/__init__.py` | new            | One-line docstring: "Section 7.1: the five workflow shapes."                                                                          |
| `.../workflows/s07_sequential.py`                                    | new            | find_price → add_postage → write_receipt.                                                                                           |
| `.../workflows/s07_parallel.py`                                      | new            | 3 checks in one tick → summarise. Plus `build_notes_graph(with_reducer)` (Trap 1) and `build_join_graph(wait_for_all)` (Trap 2). |
| `.../workflows/s07_conditional.py`                                   | new            | classify → `pick_flow` → complaint_flow or sales_flow.                                                                            |
| `.../workflows/s07_loop.py`                                          | new            | steep → `taste` → steep again or serve. `RECURSION_LIMIT = 10`. Trap 3.                                                         |
| `.../workflows/s07_send.py`                                          | new            | `hand_out` → `Send` × N → price_item → add_up. Empty basket goes straight to add_up.                                          |
| `projects/langgraph_agent/tests/workflows/test_s07_<shape>.py`       | new (5 files)  | The tests from the spec, one file per shape. No `__init__.py` (same as vanilla tests).                                              |

**Changed**

| File                           | What changes                                                                                                                                                           |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `pyproject.toml` (root)      | Add `"langgraph-agent"` to `dependencies`, `"projects/langgraph_agent"` to `members`, and `langgraph-agent = { workspace = true }` to `[tool.uv.sources]`. |
| `uv.lock`                    | Updated by `uv sync` (not by hand).                                                                                                                                  |
| `CLAUDE.md`                  | "How the code is laid out": one short paragraph for `langgraph_agent` (the `workflows/` folder, the run command, no model).                                        |
| `README.md`                  | The `langgraph_agent` row: `⏳ Planned` → `🟡 Section 7.1`. A small "langgraph_agent, section by section" table with one row (7.1: lesson, spec, the 5 files).  |
| `progress/course-tracker.md` | 7.1: add `· spec langgraph_agent/001-workflow-shapes`. Tick it only after `Tested`.                                                                               |

## The code shape (the same in all 5 files)

```python
"""Section 7.1, shape N: <name>. <one line: what it shows>.

Run it: uv run python -m langgraph_agent.workflows.s07_<shape>
"""
import sys
from typing_extensions import TypedDict          # (+ Annotated, operator, Send where needed)
from langgraph.graph import StateGraph, START, END

PRICE_PER_100G = {"green": 4.50, "oolong": 6.00, "earl grey": 5.00}   # copied on purpose

class OrderState(TypedDict, total=False): ...    # the state shape

def find_price(state: OrderState) -> dict:       # nodes: return ONLY what changed
    ...

def build_graph():                                # the wiring: the heart of the file
    builder = StateGraph(OrderState)
    ...
    return builder.compile()

def run_in_ticks(graph, inputs, config=None) -> list[tuple[list[str], dict]]:
    """Run the graph. Return one (nodes that ran, state after) pair per tick."""
    ticks, ran = [], []
    for mode, chunk in graph.stream(inputs, config, stream_mode=["updates", "values"]):
        if mode == "updates":
            ran.extend(chunk)                     # the node name(s) in this update
        elif ran:                                 # a "values" chunk closes a tick (the first one is just the input)
            ticks.append((sorted(ran), chunk))
            ran = []
    return ticks

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # £ and → on Windows
    # title, input, each tick, result, graph.get_graph().draw_mermaid(), trap(s)

if __name__ == "__main__":
    main()
```

- `sorted(ran)` keeps repeats, so the `Send` tick shows `price_item, price_item, price_item` (3 workers).
- **Empty basket fix** (checked in a read-only scratch run today): with no `Send`s, the graph ends silently and
  `total` is missing (`{'basket': [], 'lines': []}`). So `hand_out` returns `"add_up"` when the basket is empty,
  and the path list is `["price_item", "add_up"]`. Result: `total: 0`.

## Order of work

1. **Project setup.** Write the new `pyproject.toml`, the two `__init__.py`, and update the root `pyproject.toml`.
   Run `uv sync`. Check: `uv run python -c "import langgraph, langgraph_agent"`.
2. **Tests first, all five files.** Write `tests/workflows/test_s07_*.py` from the spec's test list.
   Run them and **show them fail** (the modules do not exist yet: `ModuleNotFoundError`).
3. **Build the shapes, one at a time,** in lesson order. After each file, run only its tests and show them pass:
   sequential → parallel → conditional → loop → send. I explain each file's wiring as we go.
4. **Run each demo** with `uv run python -m langgraph_agent.workflows.s07_<shape>` and read the output together.
5. **Full test run** at the root: old `vanilla_agent` tests + new ones.
6. **Docs:** `CLAUDE.md`, `README.md`, the tracker. Paste the real test output and one real demo run into this plan
   under "After building". Set Status to `Built`.
7. You try the demos. When you are happy, Status → `Tested`. I give you the commit message.

## Risks

| Risk                                                                                         | What we do                                                         |
| -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| Parallel results come in a different order each run (the docs say order is not promised)     | Tests compare parallel results as sets or sorted lists.            |
| Recursion limit is off by one (4 node runs need a limit of 5, from the lesson's scratch run) | Loop uses a roomy limit of 10. No test depends on the exact edge.  |
| Mermaid text changes between LangGraph versions                                              | Tests check only edge lines like `classify -.-> complaint_flow`. |
| Float money (4.5 + 6 + 5)                                                                    | Tests use `pytest.approx`. Receipts use `:.2f`.                |
| A test file name clashes with another project's (pytest finds tests by file name)            | All new names start with `test_s07_`. None exist yet.            |
| `uv sync` changes `uv.lock` a lot (langgraph brings ~35 packages)                        | Expected. The lock file is part of the commit.                     |
| The spec_gate hook blocks code until this plan says `Approved`                             | You change the Status line yourself (Claude cannot).               |

## Proof (how we know it works)

- Commands:
  - one shape: `uv run pytest projects/langgraph_agent/tests/workflows/test_s07_loop.py -v`
  - the new project: `uv run pytest projects/langgraph_agent -v`
  - everything: `uv run pytest` (vanilla tests must still pass; `4 skipped` with no API key is normal)
- Tests (no model at all, $0, the same result every time). About 35 tests:
  - [ ] Sequential: 200 g green → £12.00 receipt; £20.00 exactly → free postage; 500 g oolong → free; `find_price` alone returns only `{"price": ...}`; 3 ticks, one node each, in order.
  - [ ] Parallel: tick 1 ran exactly the 3 checks; oolong is out of stock; Trap 1 (`InvalidUpdateError` without a reducer, both notes with one); Trap 2 (`confirm_order` 2 times vs 1 time).
  - [ ] Conditional: 3 complaint messages (one in capitals) → complaint_flow; 2 questions → sales_flow; `pick_flow` alone; the other flow never runs; dotted Mermaid edges.
  - [ ] Loop: target 3 → 4 log lines, 4 ticks; target 1 → steep then serve; Trap 3 (`GraphRecursionError`).
  - [ ] Send: 3 teas → 3 lines as a set, total £15.50; 1 tea; empty basket → total 0; `price_item` alone.
  - [ ] Every demo: `main()` prints the result and the Mermaid picture; no crash on a fake cp1252 screen (same style as `test_demo_story_arrow_does_not_crash_a_cp1252_screen` in `projects/vanilla_agent/tests/test_s05_order_machine.py`).
- Manual check: run all five demos. In the parallel demo, tick 1 lists three nodes. In the loop demo, Trap 3 prints `GraphRecursionError`.

## After building (filled in at the end)

**Red first.** Before any shape file existed, all five test files failed to load:

```text
$ uv run pytest projects/langgraph_agent
collected 0 items / 5 errors
E   ModuleNotFoundError: No module named 'langgraph_agent.workflows.s07_conditional'
E   ModuleNotFoundError: No module named 'langgraph_agent.workflows.s07_loop'
E   ModuleNotFoundError: No module named 'langgraph_agent.workflows.s07_parallel'
E   ModuleNotFoundError: No module named 'langgraph_agent.workflows.s07_send'
E   ModuleNotFoundError: No module named 'langgraph_agent.workflows.s07_sequential'
```

**Green, the new project** (2026-12-15, LangGraph 1.3.3, Python 3.13):

```text
$ uv run pytest projects/langgraph_agent -v
test_s07_conditional.py::test_complaints_go_to_the_complaint_flow[My parcel arrived broken] PASSED
test_s07_conditional.py::test_complaints_go_to_the_complaint_flow[It came LATE] PASSED
test_s07_conditional.py::test_complaints_go_to_the_complaint_flow[I want a refund] PASSED
test_s07_conditional.py::test_questions_go_to_the_sales_flow[Which tea is good at night?] PASSED
test_s07_conditional.py::test_questions_go_to_the_sales_flow[Do you sell oolong?] PASSED
test_s07_conditional.py::test_classify_is_a_node_it_returns_an_update PASSED
test_s07_conditional.py::test_pick_flow_is_a_routing_function_it_returns_a_node_name PASSED
test_s07_conditional.py::test_only_one_flow_runs PASSED
test_s07_conditional.py::test_the_picture_shows_conditional_edges_as_dotted_arrows PASSED
test_s07_conditional.py::test_demo_prints_both_runs_and_the_picture PASSED
test_s07_conditional.py::test_demo_does_not_crash_a_cp1252_screen PASSED
test_s07_loop.py::test_target_3_steeps_three_times_then_serves PASSED
test_s07_loop.py::test_target_3_takes_4_ticks PASSED
test_s07_loop.py::test_target_1_steeps_once_then_serves PASSED
test_s07_loop.py::test_taste_points_back_to_steep_until_strong_enough PASSED
test_s07_loop.py::test_we_set_our_own_small_limit PASSED
test_s07_loop.py::test_trap_3_a_loop_that_never_gets_there_hits_the_limit PASSED
test_s07_loop.py::test_demo_prints_the_result_the_picture_and_the_trap PASSED
test_s07_loop.py::test_demo_does_not_crash_a_cp1252_screen PASSED
test_s07_parallel.py::test_the_three_checks_run_in_the_same_tick PASSED
test_s07_parallel.py::test_summary_for_green_tea PASSED
test_s07_parallel.py::test_oolong_is_out_of_stock PASSED
test_s07_parallel.py::test_trap_1_same_key_without_a_reducer_fails PASSED
test_s07_parallel.py::test_trap_1_same_key_with_a_reducer_keeps_both PASSED
test_s07_parallel.py::test_trap_2_separate_edges_run_the_join_twice PASSED
test_s07_parallel.py::test_trap_2_a_list_edge_runs_the_join_once_after_both_branches PASSED
test_s07_parallel.py::test_demo_prints_the_result_the_picture_and_the_traps PASSED
test_s07_parallel.py::test_demo_does_not_crash_a_cp1252_screen PASSED
test_s07_send.py::test_three_teas_make_three_lines_and_a_total PASSED
test_s07_send.py::test_the_three_workers_run_in_the_same_tick PASSED
test_s07_send.py::test_one_tea_makes_one_line PASSED
test_s07_send.py::test_an_empty_basket_still_gives_a_total PASSED
test_s07_send.py::test_a_worker_gets_only_its_own_small_input PASSED
test_s07_send.py::test_demo_prints_the_total_and_the_picture PASSED
test_s07_send.py::test_demo_does_not_crash_a_cp1252_screen PASSED
test_s07_sequential.py::test_200g_green_tea_costs_9_plus_3_postage PASSED
test_s07_sequential.py::test_exactly_20_pounds_gets_free_postage PASSED
test_s07_sequential.py::test_500g_oolong_gets_free_postage PASSED
test_s07_sequential.py::test_a_node_returns_only_what_it_changed PASSED
test_s07_sequential.py::test_the_steps_run_one_per_tick_in_order PASSED
test_s07_sequential.py::test_the_state_grows_one_key_per_tick PASSED
test_s07_sequential.py::test_demo_prints_the_result_and_the_picture PASSED
test_s07_sequential.py::test_demo_does_not_crash_a_cp1252_screen PASSED
============================== 43 passed in 0.41s ==============================
```

**Green, the whole repo** (old `vanilla_agent` tests + hook tests + the new ones; the API key was set, so nothing skipped):

```text
$ uv run pytest
============================= 236 passed in 53.38s =============================
```

**A real demo run** (the Mermaid picture is cut short here):

```text
$ uv run python -m langgraph_agent.workflows.s07_sequential
Leaf & Kettle: sequential shape (find the price → add postage → write the receipt)

input: {'tea': 'green', 'grams': 200}
tick 1: find_price ran
        state: {'tea': 'green', 'grams': 200, 'price': 9.0}
tick 2: add_postage ran
        state: {'tea': 'green', 'grams': 200, 'price': 9.0, 'total': 12.0}
tick 3: write_receipt ran
        state: {'tea': 'green', 'grams': 200, 'price': 9.0, 'total': 12.0, 'receipt': '200g green tea: £12.00'}
result: 200g green tea: £12.00
```

**What we changed from the plan, and why:**

- **A `show_ticks` helper (4 lines)** next to `run_in_ticks` in each file. The demo prints the ticks the same way in
  every shape, so it is copied like `run_in_ticks`. Not in the plan's code shape.
- **43 tests, not "about 35".** The conditional tests are parametrized (one line per message), which adds 3.
- **Nice to have (Mermaid `.md` files): not done.** The demos print the picture already. Left for later.
- **`CLAUDE.md` heading** "How the code is laid out (vanilla_agent so far)" → "How the code is laid out", since it now covers two projects.

## Finish (after `Tested`)

```text
git add projects/langgraph_agent pyproject.toml uv.lock CLAUDE.md README.md progress/course-tracker.md specs/langgraph_agent
git commit -m "<the message Claude gives you>"
git push
```
