# 07.1 — Workflows in LangGraph

**Section:** 7.1 of 15 · **Project:** `langgraph_agent` (starts here) · **Date:** 2026-12-15

> Lesson 7.0 showed you the **map**. This lesson builds each workflow shape in **real code**.
> No model yet. Every step is a plain Python function, so it costs nothing to run and the tests always give the same result.
> The model comes in 7.2.

## In one sentence

**Every workflow is built from the same three parts: state, nodes and edges. Only the way you wire the edges changes.**
Wire them in a line and you get **sequential**. Wire them out from one box and back into another and you get **parallel**.
Let a small function pick the next box and you get **conditional**. Point an edge back to an earlier box and you get a **loop**.

## Why it matters

You already built all of these shapes by hand:

| Shape       | By hand (plain Python)                 | Pain                                                          |
| ----------- | -------------------------------------- | ------------------------------------------------------------- |
| Sequential  | one line after another                 | none (this one is easy)                                       |
| Parallel    | threads or `asyncio.gather`          | hard to write, and hard to merge the results safely           |
| Conditional | `if` / `else`                      | the branches hide inside the code, so you cannot see the plan |
| Loop        | `while` + a counter (`MAX_ROUNDS`) | you must remember the counter, or it runs forever             |
| Fan-out     | a `for` loop + `gather`            | the same pains as parallel                                    |

In LangGraph, **each shape is one or two lines of wiring**. The plan is visible (you can print it as a picture).
LangGraph handles running in parallel, merging, and stopping a loop that runs forever.

**Why it matters for agents:** an agent **is** one of these shapes. It is a **loop with a conditional edge**:
"did the model ask for a tool? Yes: run the tool and go back. No: stop." Learn the shapes and 7.2 will feel easy.

## How it works

### First, three words you need

**State.** The shared data that every step can read. You describe its shape once, as a `TypedDict`.
A `TypedDict` is a normal Python dict, written as a class, so each key has a name and a type:

```python
class OrderState(TypedDict, total=False):   # total=False: a key may be missing at the start
    tea: str        # "green"
    grams: int      # 200
    price: float    # filled in later by a step
```

**Node.** One step. A plain function. It **reads** the state and **returns only what changed**, as a small dict.
LangGraph merges that dict into the state for you. The other keys stay as they were.

```python
def find_price(state: OrderState) -> dict:
    return {"price": 9.00}      # only the new key. Not the whole state.
```

**Edge.** An arrow: "after this node, run that node". `START` and `END` are special names for the start and the end.

Then you build the graph in four moves: **make a builder → add nodes → add edges → `compile()`**.
`compile()` checks your wiring and gives you a graph you can run with `.invoke(...)`.

### All examples use the Leaf & Kettle tea shop

Prices per 100 g: green £4.50, oolong £6.00, earl grey £5.00. Postage is £3.00, and free from £20.

---

### Shape 1. Sequential: one step after another

**The job:** an order for 200 g of green tea. Find the price, add postage, write a receipt.

```text
START → find_price → add_postage → write_receipt → END
```

```python
def find_price(state):    return {"price": PRICE_PER_100G[state["tea"]] * state["grams"] / 100}
def add_postage(state):   return {"total": state["price"] + (0 if state["price"] >= 20 else 3.00)}
def write_receipt(state): return {"receipt": f"{state['grams']}g {state['tea']} tea: £{state['total']:.2f}"}

builder = StateGraph(OrderState)                 # 1. a builder, with our state shape
builder.add_node("find_price", find_price)       # 2. the nodes
builder.add_node("add_postage", add_postage)
builder.add_node("write_receipt", write_receipt)
builder.add_edge(START, "find_price")            # 3. the edges, in a line
builder.add_edge("find_price", "add_postage")
builder.add_edge("add_postage", "write_receipt")
builder.add_edge("write_receipt", END)
graph = builder.compile()                        # 4. compile = make it runnable
```

**Watch the state grow, step by step:**

| After...          | The state                                               |
| ----------------- | ------------------------------------------------------- |
| the start         | `{tea: "green", grams: 200}`                          |
| `find_price`    | `... price: 9.0`                                      |
| `add_postage`   | `... total: 12.0` (£9 is under £20, so £3 postage) |
| `write_receipt` | `... receipt: "200g green tea: £12.00"`              |

Each node added **one** key. Nobody deleted anything. That is the "return only what changed" rule at work.

**When to use it:** each step needs the result of the step before it.

---

### Shape 2. Parallel: several steps at the same time, then join

**The job:** before we confirm an order, check stock, price and delivery. The three checks do not need each other,
so there is no reason to wait. Run them **at the same time**.

```text
          ┌→ check_stock ────┐
START ────┼→ check_price ────┼→ summarise → END
          └→ check_delivery ─┘
```

```python
for check in ["check_stock", "check_price", "check_delivery"]:
    builder.add_edge(START, check)          # fan out: three arrows LEAVE start
    builder.add_edge(check, "summarise")    # fan in:  three arrows ENTER summarise
```

That is all. **Several edges out of one node means "run them together".** LangGraph runs the three checks in the
**same tick** (the docs call a tick a *super-step*). `summarise` waits until all three are done.

Result: `"green: in stock, £4.50/100g, 2 days"`.

**Why it worked with no extra code:** each check wrote to **its own key** (`in_stock`, `price`, `delivery_days`).
No two checks wrote to the same key, so there was nothing to merge.

#### Trap 1: two parallel steps write to the SAME key

Say both checks want to add a line to one `notes` list:

```python
class State(TypedDict):
    notes: list                      # no reducer

# check_stock returns {"notes": ["stock ok"]}
# check_price returns {"notes": ["price ok"]}   ← in the same tick
```

LangGraph stops with an error. We ran it, and this is the real message:

```text
InvalidUpdateError: At key 'notes': Can receive only one value per step.
Use an Annotated key to handle multiple values.
```

**Why it stops:** two answers arrived at the same moment. Which one should win? LangGraph will not guess.
It wants **you** to say how to combine them. That rule is called a **reducer**:

```python
import operator
from typing import Annotated

class State(TypedDict):
    notes: Annotated[list, operator.add]   # "a list. When updates arrive, ADD them to the old list."
```

| Before (no reducer)    | After (`operator.add` reducer)    |
| ---------------------- | ----------------------------------- |
| `InvalidUpdateError` | `notes: ["stock ok", "price ok"]` |

`operator.add` on two lists is just `+`: `["stock ok"] + ["price ok"]`. Reducers get a full section (section 8).
For now, remember: **parallel steps + the same key = you need a reducer.**

One more detail. Both checks saw `notes: []` when they started. Neither saw the other's note. That is what "the same
tick" means: they all start from the same state, and their updates are merged **after** they all finish.

#### Trap 2: branches of different lengths

If one branch has 1 step and another has 2, the join node can run **twice**. Once when the short branch finishes,
and again when the long one does. We ran it:

```text
separate edges:   ['long_1', 'short', 'join', 'long_2', 'join']    ← join ran twice
list edge:        ['long_1', 'short', 'long_2', 'join']            ← join ran once
```

The fix is one line. Give `add_edge` a **list** of nodes to wait for:

```python
builder.add_edge(["short", "long_2"], "join")    # run join once, after BOTH are done
```

**When to use parallel:** steps that do not need each other's results. It saves time (three model calls at once
instead of one after another).

---

### Shape 3. Conditional: pick one branch

**The job:** a customer writes in. Is it a complaint or a question? Send it to the right flow.

```text
                   ┌─→ complaint_flow → END
START → classify ──┤
                   └─→ sales_flow ────→ END
```

Two pieces:

1. A **node** that does the work and writes what it found to the state.
2. A **routing function** that reads the state and **returns the name of the next node**. It is not a node.
   It changes nothing. It only points.

```python
def classify(state):                          # a NODE: writes "kind" to the state
    words = ("broken", "late", "refund", "wrong")
    kind = "complaint" if any(w in state["message"].lower() for w in words) else "question"
    return {"kind": kind}

def pick_flow(state) -> str:                  # a ROUTING FUNCTION: returns a node's name
    return "complaint_flow" if state["kind"] == "complaint" else "sales_flow"

builder.add_conditional_edges("classify", pick_flow, ["complaint_flow", "sales_flow"])
```

The third argument, `["complaint_flow", "sales_flow"]`, lists every place the function **may** return.
LangGraph uses it to draw the graph, and to know the possible paths before it runs.

| Message in                    | `kind`      | Reply                             |
| ----------------------------- | ------------- | --------------------------------- |
| "My parcel arrived broken"    | `complaint` | "Sorry! Let's file a complaint."  |
| "Which tea is good at night?" | `question`  | "Happy to help you choose a tea." |

**Why split it into a node + a routing function?** The node **decides** (later, a model will do this).
The routing function only **follows** the decision. This keeps the decision in the **state**, where you can see it,
test it, and save it.

**This is your section 6 hub.** In `s06_support_agent.py`, the hub step sent the customer to the lead flow or the
complaint flow. Same idea. Here the choice is an arrow you can see.

---

### Shape 4. Loop: go back until it is good enough

**The job:** steep the tea one minute at a time. After each minute, taste it. Strong enough? Serve it. If not, steep again.

```text
START → steep ──strong enough?──yes──→ serve → END
          ▲            │
          └─────no─────┘
```

A loop is just a **conditional edge that can point back**:

```python
def steep(state):
    m = state["minutes"] + 1
    return {"minutes": m, "log": [f"steeped {m} min"]}

def taste(state) -> str:                       # routing function
    return "serve" if state["minutes"] >= state["target"] else "steep"   # "steep" = go BACK

builder.add_edge(START, "steep")
builder.add_conditional_edges("steep", taste, ["steep", "serve"])
builder.add_edge("serve", END)
```

Run it with `{minutes: 0, target: 3}`:

```text
log: ['steeped 1 min', 'steeped 2 min', 'steeped 3 min', 'served']
```

#### Trap 3: a loop that never stops

What if the target is 100 minutes? Or a bug means "strong enough" is never true? LangGraph has a safety net:
the **recursion limit**. It is the most ticks one run may take. It is our old `MAX_ROUNDS`.

```python
graph.invoke({"minutes": 0, "target": 100}, {"recursion_limit": 5})
```

```text
GraphRecursionError: Recursion limit of 5 reached without hitting a stop condition.
```

The default limit is very high (10,007 ticks). For an agent that calls a paid model on every lap, that is a lot of money.
**Always set your own.** We will in 7.2.

**When to use a loop:** "try, check, try again". Later this becomes **evaluator-optimizer** (draft a reply, review it,
improve it). And the agent itself is a loop: model → tools → model → ...

---

### Shape 5 (a first look). `Send`: one worker per item

**The job:** a basket has some teas in it. Price each one **in parallel**, then add them up.
But we do not know how many teas until the customer fills the basket. It could be 1 or 30.

Shape 2 cannot do this. There, you drew a fixed number of arrows before running. `Send` makes the arrows **while it runs**:

```text
                     ┌→ price_item("green") ─────┐
START ──hand_out──→──┼→ price_item("oolong") ────┼→ add_up → END
                     └→ price_item("earl grey") ─┘
                       (as many as the basket has)
```

```python
from langgraph.types import Send

def hand_out(state):                                  # a routing function that returns Sends
    return [Send("price_item", {"tea": t}) for t in state["basket"]]

def price_item(state: dict) -> dict:                  # gets ONLY {"tea": ...}, not the whole state
    return {"lines": [(state["tea"], PRICE_PER_100G[state["tea"]])]}

builder.add_conditional_edges(START, hand_out, ["price_item"])
```

`Send("price_item", {"tea": "green"})` means: "run `price_item` once, with **this** small input".
Three teas → three `Send`s → three runs at the same time.

```text
basket: ['green', 'oolong', 'earl grey']
lines:  [('green', 4.5), ('oolong', 6.0), ('earl grey', 5.0)]
total:  15.5
```

All workers write to `lines`, in the same tick. So `lines` **needs a reducer** (Trap 1 again).
Also, the order of parallel results is **not promised**. Do not rely on `lines` being in basket order.

This is the **orchestrator-worker** pattern. You only need a taste now. It comes back later.

---

### See your graph as a picture

Every compiled graph can draw itself. This prints a diagram in **Mermaid** (a text format for diagrams that
GitHub and VS Code can show as a picture):

```python
print(graph.get_graph().draw_mermaid())
```

For the conditional graph, part of the output is:

```text
__start__ --> classify;
classify -.-> complaint_flow;      ← dotted arrow = a conditional edge
classify -.-> sales_flow;
```

This is a real benefit over plain Python: **the plan is data, so you can draw it.** A `while` loop cannot draw itself.

## In code

All five shapes side by side. Notice how little changes between them: only the wiring.

| Shape       | The wiring                                                                       | Needs a reducer?              |
| ----------- | -------------------------------------------------------------------------------- | ----------------------------- |
| Sequential  | `add_edge(A, B)`, `add_edge(B, C)`                                           | no                            |
| Parallel    | `add_edge(A, B)`, `add_edge(A, C)`, then `add_edge([B, C], D)`             | only if B and C share a key   |
| Conditional | `add_conditional_edges(A, route, [B, C])`                                      | no                            |
| Loop        | `add_conditional_edges(A, route, [A, B])` (it can point back to A)             | if A adds to a list each lap  |
| `Send`    | `add_conditional_edges(A, hand_out, [worker])`, `hand_out` returns `Send`s | yes (the workers share a key) |

What every graph has:

```python
builder = StateGraph(MyState)        # the state shape
builder.add_node("name", function)   # each step
builder.add_edge(START, "name")      # where it begins
...                                  # the wiring (the table above)
builder.add_edge("last", END)        # where it stops
graph = builder.compile()            # check + make runnable
graph.invoke({...first state...}, {"recursion_limit": 10})
```

We checked every example in this lesson by running it (LangGraph 1.3.3, Python 3.13).

## Connects to

- **Section 3 (the agent loop):** the agent is Shape 4 plus Shape 3: a loop with a conditional edge. 7.2 builds exactly that.
- **Section 4 (loop guards):** `MAX_ROUNDS` becomes `recursion_limit`. Same job, built in.
- **Section 5 (order state machine):** `placed → paid → shipped` is Shape 1. A rule like "only paid orders ship" is Shape 3.
- **Section 6 (the hub):** the hub that picks the lead flow or the complaint flow is Shape 3.
- **Next, 7.2:** the nodes stop being plain functions. One node calls `gpt-6-luna`, one runs the tools, and a routing
  function decides "tools or stop". Our section 3 agent, as a graph.
- **Section 8:** reducers in full. You met them here through Trap 1.

## Try it yourself

On paper first, then in code once the spec is approved:

1. **Add a step.** In Shape 1, add a `check_discount` node between `find_price` and `add_postage`: 10% off orders of
   500 g or more. Before you run it, predict the receipt for 500 g of oolong.
   *(Hint: £30.00, minus 10% = £27.00. Is postage free?)*
2. **Break it on purpose.** In Shape 2, make `check_stock` and `check_price` both write to `notes` with no reducer.
   Run it and read the error. Then add `Annotated[list, operator.add]` and run it again.
3. **Find the smallest limit.** In Shape 4, set `target` to 3. Count the node runs (3 × `steep` + 1 × `serve` = 4).
   Now find the **smallest** `recursion_limit` that lets it finish. Is it 4?
   *(We tried it: 4 fails and 5 works. LangGraph counts one more tick than the node runs you see.
   Lesson: never set the limit to exactly the number of steps you expect. Leave some room.)*

This leads to the first LangGraph spec: **`/new-spec langgraph_agent workflow-shapes`**. It would build the five shapes
as small graphs in `projects/langgraph_agent/`, with tests for each shape and each trap. It is also where the new
project gets set up (a new package, added to the root `pyproject.toml`).

## Check yourself

1. A node returns `{"total": 12.0}`. What happens to the `tea` and `grams` keys?
2. Three nodes run in parallel and all write to `notes`. What happens with no reducer, and why?
3. What is the difference between a **node** and a **routing function**?
4. Why can Shape 2 (parallel) not price a basket, when `Send` can?
5. Which part replaces our `MAX_ROUNDS`, and why should you set it yourself?

<details><summary>Answers</summary>

1. Nothing. They stay. A node returns only an **update**, and LangGraph merges it into the state.
2. `InvalidUpdateError`. Three values arrive for one key in the same tick, and LangGraph will not guess which one
   wins. A reducer (like `operator.add`) tells it how to combine them.
3. A **node** does work and returns an update to the state. A **routing function** changes nothing. It reads the
   state and returns the **name** of the next node.
4. In Shape 2 you draw a fixed number of arrows before the graph runs. A basket can hold any number of teas, so
   the number of branches is only known while it runs. `Send` creates one branch per item at that moment.
5. The **recursion limit** (`GraphRecursionError` when passed). The default is 10,007 ticks, far too many for an
   agent that pays for every model call. Set a small one, like `MAX_ROUNDS = 5`.

</details>

## Sources

- [Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents): prompt chaining, parallelization, routing, orchestrator-worker, evaluator-optimizer, agents.
- [Build sequences, branches, and loops](https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow): run nodes in parallel, defer node execution and list-form edges, recursion limit.
- [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api): super-steps, reducers, recursion limit default (10,007 since 1.1.4).
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api): sequence, branch, parallel, loop; when to use `Send`.
- Checked on 2026-12-15 through the `langchain-docs` MCP server and the `langgraph-fundamentals` skill.
  Every example was run with LangGraph 1.3.3 on Python 3.13. The error messages are copied from those runs.
