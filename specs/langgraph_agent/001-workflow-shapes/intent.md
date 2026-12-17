# Intent: workflow shapes

**Status:** Approved  <!-- Draft → Approved -->
**Author:** neemydev
**Date:** 2026-12-15
**Lesson:** [lessons/07-1-workflows-in-langgraph.md](../../../lessons/07-1-workflows-in-langgraph.md),
and the docs page [Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)

> Stage 1 — PLAN. Written in the user's own words. No technical design here.

## Problem
In lesson 7.0 I got the map of LangGraph. In lesson 7.1 I read about the five workflow shapes, and the examples were
only run in a scratch folder. This project has no LangGraph code yet. There is not even a `langgraph_agent` project.
So nothing proves that I can build each shape myself, and nothing shows the traps happening for real.
Before I put a model inside a graph (section 7.2), I want to build the shapes with plain steps and see them work.

## What I want (the outcome)
A new project folder, `projects/langgraph_agent/`. Inside it, a `workflows` folder holds five small demo files,
one per shape. Each file is a short demo for the Leaf & Kettle tea shop. I can run each one on its own,
and it shows the state after every step, then the graph as a Mermaid picture.

```text
projects/langgraph_agent/
├── src/langgraph_agent/workflows/   s07_sequential.py  s07_parallel.py  s07_conditional.py  s07_loop.py  s07_send.py
└── tests/workflows/                 test_s07_sequential.py  ...  (one test file per shape)
```

| Shape       | Run it                                                       | What I see (example)                                                                   |
| ----------- | ------------------------------------------------------------ | -------------------------------------------------------------------------------------- |
| Sequential  | `uv run python -m langgraph_agent.workflows.s07_sequential`  | 200 g green tea → price £9.00 → total £12.00 → `"200g green tea: £12.00"`             |
| Parallel    | `uv run python -m langgraph_agent.workflows.s07_parallel`    | stock, price and delivery checked at the same time → `"green: in stock, £4.50/100g, 2 days"` |
| Conditional | `uv run python -m langgraph_agent.workflows.s07_conditional` | "My parcel arrived broken" → complaint flow; "Which tea is good at night?" → sales flow |
| Loop        | `uv run python -m langgraph_agent.workflows.s07_loop`        | steeped 1 min, 2 min, 3 min → served                                                   |
| Send        | `uv run python -m langgraph_agent.workflows.s07_send`        | a basket of 3 teas priced in parallel → total £15.50                                   |

Later sections (7.2 and on) can put their files next to the `workflows` folder, so each topic has its own folder.

And tests that prove every shape works, and that the three traps from the lesson really happen:
1. Two parallel steps write to the same key with no reducer → `InvalidUpdateError`. With a reducer → both values kept.
2. Branches of different lengths → the join step runs twice. With a list edge → it runs once.
3. A loop that never reaches its goal → `GraphRecursionError` at the recursion limit.

## What I want to learn
- **Build a graph by hand:** state as a `TypedDict`, nodes that return only what changed, edges, `compile()`, `invoke()`.
- **The five shapes are only wiring:** the same three parts every time, wired in a different way.
- **Node vs routing function:** a node does work and changes the state; a routing function only points to the next node.
- **Reducers, first meeting:** why parallel steps writing the same key need one.
- **The recursion limit:** our old `MAX_ROUNDS`, built in. How many ticks a loop really takes.
- **`Send`:** one worker per item, when the number of items is only known while it runs.
- **See the plan:** print the graph as a Mermaid picture.
- **Set up a new project** in the uv workspace.

## Limits (constraints)
- **No model and no API calls.** Every node is a plain Python function. Cost: $0. The model comes in 7.2.
- **New library:** `langgraph` only, added to the `langgraph_agent` project.
- **Shop:** Leaf & Kettle. Prices per 100 g: green £4.50, oolong £6.00, earl grey £5.00. Postage £3.00, free from £20.
- **One file per shape, in a `workflows` folder**, each short and readable top to bottom: `s07_sequential.py`,
  `s07_parallel.py`, `s07_conditional.py`, `s07_loop.py`, `s07_send.py`. Each has its own test file in `tests/workflows/`.
  The tea prices are copied into each file on purpose, so each file stands alone (no shared module).
- **Must run on macOS and Windows.** The demos print `£` and `→`, so they must not crash on the Windows cp1252 screen.
- **Tests:** pytest, free, the same result every time. `uv run pytest` at the root must still pass for every project.

## Open questions
- None.
