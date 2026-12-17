# Spec: workflow shapes

**Status:** Approved  <!-- Draft → Approved -->
**Date:** 2026-12-15
**Built from:** [intent.md](intent.md) (Approved)

> Stage 2 — DESIGN. What the code must do and how it should behave.

## The big picture (diagram)

```text
projects/langgraph_agent/                      NEW project (a package in the uv workspace)
├── pyproject.toml                             depends on: langgraph
├── src/langgraph_agent/
│   ├── __init__.py
│   └── workflows/                             section 7.1: one file per shape
│       ├── __init__.py
│       ├── s07_sequential.py    START → find_price → add_postage → write_receipt → END
│       ├── s07_parallel.py      START → (check_stock | check_price | check_delivery) → summarise → END
│       ├── s07_conditional.py   START → classify ─pick_flow─→ complaint_flow | sales_flow → END
│       ├── s07_loop.py          START → steep ─taste─→ steep (again) | serve → END
│       └── s07_send.py          START ─hand_out─→ price_item × N → add_up → END
└── tests/workflows/
    └── test_s07_sequential.py ... test_s07_send.py   (one test file per shape)
```

**Every shape file has the same parts, in the same order**, so you can read any one of them the same way:

```text
PRICE_PER_100G            the tea prices (copied into each file on purpose)
class ...State            the state shape (a TypedDict)
node functions            each returns ONLY what changed
routing function          only in conditional, loop and send: returns the next node's name (or Sends)
build_graph()             builder → add_node → add_edge → compile()   ← the wiring, the heart of the file
run_in_ticks(graph, ...)  runs the graph and returns what happened, tick by tick (for the demo and the tests)
main()                    the demo: prints each tick, the result, the Mermaid picture, and the trap(s)
```

## Sample run

This shows the planned behaviour. It will be replaced by a real run after the build.

```text
$ uv run python -m langgraph_agent.workflows.s07_parallel
Leaf & Kettle: parallel shape (check stock, price and delivery at the same time)

input: {'tea': 'green'}
tick 1: check_delivery, check_price, check_stock ran
        state: {'tea': 'green', 'in_stock': True, 'price': 4.5, 'delivery_days': 2}
tick 2: summarise ran
        state: {..., 'summary': 'green: in stock, £4.50/100g, 2 days'}
result: green: in stock, £4.50/100g, 2 days

graph (Mermaid):
graph TD;
	__start__ --> check_stock;
	...

Trap 1: two parallel steps write 'notes', no reducer
  → InvalidUpdateError: At key 'notes': Can receive only one value per step. ...
  with a reducer → notes: ['price ok', 'stock ok']
Trap 2: branches of different lengths
  separate edges → confirm_order ran 2 times
  list edge      → confirm_order ran 1 time
```

Note **tick 1**: three steps ran in the **same** tick. That is what "parallel" means.

```text
$ uv run python -m langgraph_agent.workflows.s07_loop
Leaf & Kettle: loop shape (steep, taste, steep again until strong enough)

input: {'minutes': 0, 'target': 3}
tick 1: steep ran      state: {'minutes': 1, ...}
tick 2: steep ran      state: {'minutes': 2, ...}
tick 3: steep ran      state: {'minutes': 3, ...}
tick 4: serve ran      state: {..., 'log': ['steeped 1 min', 'steeped 2 min', 'steeped 3 min', 'served']}
result: served after 3 minutes
...
Trap 3: target 100 minutes, recursion_limit 10
  → GraphRecursionError: Recursion limit of 10 reached without hitting a stop condition. ...
```

## States and transitions

Each shape is a small state machine. The "states" are the nodes. The edges are the moves.

| Shape       | From         | Edge                                 | To                                   |
| ----------- | ------------ | ------------------------------------ | ------------------------------------ |
| Sequential  | START        | normal                               | find_price                           |
|             | find_price   | normal                               | add_postage                          |
|             | add_postage  | normal                               | write_receipt                        |
|             | write_receipt| normal                               | END                                  |
| Parallel    | START        | normal × 3 (same tick)               | check_stock, check_price, check_delivery |
|             | all 3 checks | list edge (waits for all 3)          | summarise                            |
|             | summarise    | normal                               | END                                  |
| Conditional | START        | normal                               | classify                             |
|             | classify     | conditional (`pick_flow`)            | complaint_flow **or** sales_flow     |
|             | each flow    | normal                               | END                                  |
| Loop        | START        | normal                               | steep                                |
|             | steep        | conditional (`taste`)                | steep (**back**) **or** serve        |
|             | serve        | normal                               | END                                  |
| Send        | START        | conditional (`hand_out`) → `Send`s   | price_item, once per tea             |
|             | price_item   | normal                               | add_up                               |
|             | add_up       | normal                               | END                                  |

## Must do

### Part 0: the new project

- [ ] `projects/langgraph_agent/` is a new uv package named `langgraph-agent`, with the code in `src/langgraph_agent/`.
- [ ] Its only new library is `langgraph` (version 1.3.3 or newer). No OpenAI, no `.env`: there is no model here.
- [ ] The root `pyproject.toml` lists it in `members`, `dependencies` and `[tool.uv.sources]`, so `uv run pytest`
      at the root tests **both** projects.
- [ ] `CLAUDE.md` gets one short line about the new project's layout (the `workflows` folder and the run command).

### Rules for every shape file

- [ ] The file reads top to bottom in the order shown in "The big picture". About 60-100 lines.
- [ ] Nodes **return only what changed** (a small dict). They never change the state they were given.
- [ ] `build_graph()` returns a **compiled** graph. Tests and the demo both use it.
- [ ] `run_in_ticks(graph, input, ...)` runs the graph and returns a list of ticks. Each tick says **which nodes ran**
      and **the state after the tick**. (It uses `graph.stream(..., stream_mode=["updates", "values"])`: we checked
      that a `values` chunk comes at the end of each tick.)
- [ ] `main()` prints: a title line, the input, each tick, the result, the Mermaid picture, then the trap(s) for that shape.
- [ ] `main()` calls `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`, so `£` and `→` do not crash the
      Windows cp1252 screen.
- [ ] Run each with `uv run python -m langgraph_agent.workflows.s07_<shape>`.
- [ ] Tea prices per 100 g: green £4.50, oolong £6.00, earl grey £5.00. Copied into each file.

### Shape 1: sequential (`s07_sequential.py`)

- [ ] State: `tea`, `grams`, `price`, `total`, `receipt`.
- [ ] `find_price`: price = price per 100 g × grams / 100.
- [ ] `add_postage`: + £3.00, or free when the price is **£20.00 or more**.
- [ ] `write_receipt`: `"200g green tea: £12.00"`.
- [ ] Demo input: 200 g of green tea.

### Shape 2: parallel (`s07_parallel.py`)

- [ ] State: `tea`, `in_stock`, `price`, `delivery_days`, `summary`. Each check writes **its own** key, so no reducer is needed.
- [ ] `check_stock` (oolong is out of stock, the rest are in stock), `check_price`, `check_delivery` (always 2 days).
- [ ] The three checks run from `START` in the same tick. `summarise` waits for all three (a list edge).
- [ ] Summary: `"green: in stock, £4.50/100g, 2 days"`.
- [ ] **Trap 1 builder:** `build_notes_graph(with_reducer)`: `check_stock` and `check_price` both write to `notes`.
      Without a reducer it raises `InvalidUpdateError`. With `Annotated[list, operator.add]` it keeps both notes.
- [ ] **Trap 2 builder:** `build_join_graph(wait_for_all)`: a short branch (`check_price`) and a long one
      (`find_warehouse` → `book_courier`) both lead to `confirm_order`. Each node adds its name to a `log` list.
      With separate edges, `confirm_order` runs **twice**. With a list edge, it runs **once**.

### Shape 3: conditional (`s07_conditional.py`)

- [ ] State: `message`, `kind`, `reply`.
- [ ] `classify` (a node): `kind` is `"complaint"` if the message has one of the words `broken`, `late`, `refund`,
      `wrong` (any case), else `"question"`.
- [ ] `pick_flow` (a routing function): returns `"complaint_flow"` or `"sales_flow"`. It changes nothing.
- [ ] `complaint_flow` replies `"Sorry! Let's file a complaint."`. `sales_flow` replies `"Happy to help you choose a tea."`.
- [ ] Demo: two messages, `"My parcel arrived broken"` and `"Which tea is good at night?"`, one run each.

### Shape 4: loop (`s07_loop.py`)

- [ ] State: `minutes`, `target`, `log` (a list with a reducer, so each lap adds a line).
- [ ] `steep` adds 1 minute and the line `"steeped N min"`. `serve` adds `"served"`.
- [ ] `taste` (a routing function): `"serve"` when `minutes >= target`, else `"steep"` (back again).
- [ ] `RECURSION_LIMIT = 10` is passed on every run. We never rely on the default (10,007).
- [ ] **Trap 3:** target 100 with the limit of 10 raises `GraphRecursionError`.

### Shape 5: Send (`s07_send.py`)

- [ ] State: `basket` (a list of teas), `lines` (a list with a reducer), `total`.
- [ ] `hand_out` (a routing function): one `Send("price_item", {"tea": ...})` per tea in the basket.
- [ ] `price_item` gets **only** `{"tea": ...}`, and adds one line `(tea, price per 100 g)`.
- [ ] `add_up`: `total` = the sum of the line prices.
- [ ] Demo: basket `["green", "oolong", "earl grey"]` → total £15.50.
- [ ] An **empty basket** gives total £0.00, not a crash or a missing total.

### Tests (pytest, $0, the same result every time)

**Sequential**
- [ ] 200 g green → price £9.00, total £12.00, receipt `"200g green tea: £12.00"`.
- [ ] Postage edge: 400 g earl grey = exactly £20.00 → free (total £20.00). 500 g oolong = £30.00 → free.
- [ ] Each node returns only its own key (call `find_price` alone and check the dict it returns).
- [ ] The run takes 3 ticks, one node each, in order.

**Parallel**
- [ ] Tick 1 ran exactly `{check_stock, check_price, check_delivery}`. Tick 2 ran `summarise`.
- [ ] Green → `"green: in stock, ..."`. Oolong → `"oolong: out of stock, ..."`.
- [ ] Trap 1: no reducer → `InvalidUpdateError`. With a reducer → both notes are kept (any order).
- [ ] Trap 2: separate edges → `confirm_order` 2 times. List edge → 1 time.

**Conditional**
- [ ] Complaint words → `complaint_flow` (`"My parcel arrived broken"`, `"It came LATE"`, `"I want a refund"`).
- [ ] Other messages → `sales_flow` (`"Which tea is good at night?"`, `"Do you sell oolong?"`).
- [ ] `pick_flow` alone, given `{"kind": "complaint"}`, returns `"complaint_flow"`.
- [ ] Only one flow runs: the other flow's node never appears in any tick.
- [ ] The Mermaid picture shows the conditional edges as dotted arrows (`classify -.-> complaint_flow`).

**Loop**
- [ ] Target 3 → log `['steeped 1 min', 'steeped 2 min', 'steeped 3 min', 'served']`, 4 ticks.
- [ ] Target 1 → one `steep`, then `serve`.
- [ ] Trap 3: target 100 → `GraphRecursionError`.

**Send**
- [ ] 3 teas → 3 lines, total £15.50. The lines are checked **as a set**: the order of parallel results is not promised.
- [ ] 1 tea → 1 line. Empty basket → total £0.00.
- [ ] `price_item` alone, given `{"tea": "oolong"}`, returns one line.

**Every demo**
- [ ] `main()` runs, and its output has the result line and the Mermaid picture.
- [ ] `main()` does not crash on a fake cp1252 screen (the same test style as `test_s05_order_machine.py`).

**The whole repo**
- [ ] `uv run pytest` at the root: all old `vanilla_agent` tests still pass, plus the new ones.

## Nice to have

- [ ] Save each Mermaid picture as a `.md` file in the spec folder, so GitHub shows the five graphs as pictures.

## Not in this version (out of scope)

- **A model.** No `gpt-6-luna`, no API key. Section 7.2 puts the model in a node.
- **`Command`.** A node that updates the state **and** picks the next node. Section 9.
- **A checkpointer, threads, `interrupt()`.** Sections 13-14.
- **Typing input into the demos.** The inputs are fixed. You change them in the code to try things.
- **Unknown teas.** All inputs are known teas. A wrong tea name would raise a `KeyError`.
- **`defer=True`.** A second way to make a join wait. The list edge is enough for now.

## Parts we will use

| Part | Choice | Why |
|---|---|---|
| Model provider | none | No model in this spec. |
| Library | LangGraph (`langgraph` ≥ 1.3.3) | The lesson topic. Only the Graph API (not the Functional API). |
| Tools | none | Tools come with the model, in 7.2. |
| State | a `TypedDict` per shape. `Annotated[list, operator.add]` where steps add to a list | The smallest state that shows each shape. Reducers only where a shape needs one. |
| Watching it run | `graph.stream(..., stream_mode=["updates", "values"])` | Shows which nodes ran in each tick. We checked the chunk order in a scratch run. |
| Picture | `graph.get_graph().draw_mermaid()` | Plain text, no internet and no extra library. |
| Tests | pytest, plain functions, `pytest.raises` for the traps, `pytest.approx` for money | Free and the same result every time. |

## What the docs say

- [Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents): the named patterns
  (prompt chaining, parallelization, routing, orchestrator-worker, evaluator-optimizer). Our shapes are their building blocks.
- [Build sequences, branches, and loops](https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow):
  "nodes b and c are executed concurrently in the same superstep"; updates from a parallel superstep "may not be
  ordered consistently"; a list edge `add_edge(["b_2", "c"], "d")` "runs d once, after all of the listed nodes have
  completed"; separate edges with branches of different lengths make d run "more than once".
- [Graph API: recursion limit](https://docs.langchain.com/oss/python/langgraph/graph-api#recursion-limit): the limit
  counts super-steps; `GraphRecursionError` past it; default 10,007 since 1.1.4; pass `recursion_limit` as a
  top-level config key (not under `configurable`).
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api): use `Send` "when you must run
  the same node once per item ... and the item count is only known at runtime".
- [Common errors](https://docs.langchain.com/oss/python/common-errors): `INVALID_CONCURRENT_GRAPH_UPDATE` is the
  error code for Trap 1.
- Skill `langgraph-fundamentals`: nodes return partial updates; `Send` "requires a reducer on the results field";
  "provide a conditional path to END to avoid infinite loops".

## Concerns

1. **Off-by-one in the recursion limit.** In a scratch run, a loop with 4 node runs failed at `recursion_limit=4` and
   finished at 5. So we keep a roomy limit (10) and do **not** write a test that depends on the exact edge.
2. **The order of parallel results is not promised** (the docs say so). Tests compare parallel results as sets,
   never as an ordered list. The demo output order may also change between runs. That is fine.
3. **The empty basket.** With no teas, `hand_out` makes no `Send`s, so `price_item` and `add_up` might never run and
   `total` would be missing. The plan must check this in a scratch run and pick the simplest fix (for example,
   `hand_out` routes straight to `add_up` when the basket is empty).
4. **Copied code.** The prices and the `run_in_ticks` helper (about 10 lines) are copied into all five files.
   That is on purpose, as the intent asks: each file stands alone and reads top to bottom. It is the same choice we
   made in `vanilla_agent`.
5. **Two projects, one test run.** The new tests live in `tests/workflows/`. Pytest finds test files by name across the
   whole repo, so every test file name must be unique. `test_s07_*.py` names are new, so this is fine.
6. **Mermaid output can change** between LangGraph versions (colours, spacing). Tests only look for the edge lines,
   like `classify -.-> complaint_flow`, not the whole text.
