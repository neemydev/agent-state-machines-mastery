# 07.2 — `StateGraph` from scratch: our agent loop as a graph

**Section:** 7.2 of 15 · **Project:** `langgraph_agent` · **Date:** 2026-12-17

> In 7.1 every node was a plain function and there was no model.
> Now we put the model back. We rebuild the agent from section 3 (`s03_agent_loop.py`) as a LangGraph graph.
> Same tea shop. Same model (`gpt-6-luna`). Same tools. Only the **shape of the code** changes.

## In one sentence

**The agent loop is a graph with two nodes and one conditional edge:**
a `model` node, a `tools` node, an arrow "if the model asked for a tool, go to `tools`, else stop",
and an arrow from `tools` back to `model`. That arrow back **is** the loop.

## Why it matters

In section 3, one function (`run_agent`) did four jobs at once:

1. call the model,
2. decide "did it ask for a tool?",
3. run the tools,
4. count the rounds and go round again.

All four jobs were mixed inside one `while True`. That is fine for a small agent. It gets hard later:

- In section 6 we added a `step` that changes the tools. The loop got more crowded.
- In section 13 we want to **save** the agent after every step. Where do you put the save in a `while` loop?
- In section 14 we want to **pause** before a risky tool and ask a human. Where do you pause?

In a graph, each job has **its own box**. The "save" goes between boxes. The "pause" goes before a box.
**You cannot attach a checkpointer or an `interrupt()` to a `while` loop. You can attach them to a graph.**
That is the real reason we do this rebuild. The agent gets no smarter in 7.2.
It gets a shape that later sections can plug into.

## How it works

### Step 1. Draw the section 3 agent as a picture

Here is `s03_agent_loop.py`, line by line, next to the graph part that replaces it:

| In `s03_agent_loop.py` (by hand)                     | In the graph                                   |
| ---------------------------------------------------- | ---------------------------------------------- |
| `client.responses.create(...)`                       | the **`model` node**                           |
| `history += response.output`                         | the model node **returns** `{"history": [...]}`, and a **reducer** adds it |
| `calls = [item ... if item.type == "function_call"]` | the model node also saves `calls` in the state |
| `if not calls: return answer`                        | the **conditional edge**: no calls → `END`     |
| `for call in calls: run the tool`                    | the **`tools` node**                           |
| `history.append({"type": "function_call_output", ...})` | the tools node returns `{"history": [...]}` |
| `while True:` (go round again)                       | a plain **edge** from `tools` back to `model`  |
| `MAX_ROUNDS = 5` (section 4)                         | the **`recursion_limit`**                      |

And the picture:

```text
                       ┌──── calls to make? ────→ tools ─┐
START → model ─────────┤                                 │
          ▲            └──── no calls ──→ END            │
          └──────────────────────────────────────────────┘
```

Four boxes: `START`, `model`, `tools`, `END`. Two kinds of arrows: solid (always) and the "calls?" choice.
That is the whole agent.

### Step 2. The state: the one new idea

Look at the by-hand code. In steps 3, 4 and 5, **one variable is shared**: `calls`.
Step 4 makes it. Step 5 uses it.

```python
calls = [item for item in response.output if item.type == "function_call"]   # made here...
...
for call in calls:                                                            # ...used here
```

In a graph, the model node and the tools node are **two separate functions**.
They cannot share a local variable. **The only way two nodes can pass data to each other is the state.**

So we write down what the nodes share:

```python
import operator
from typing import Annotated
from typing_extensions import TypedDict

class AgentState(TypedDict):
    history: Annotated[list, operator.add]   # everything said so far. New items are ADDED.
    calls: list                              # the tool requests the model just made. Replaced each time.
```

Two keys. They behave in **two different ways**. This matters:

| Key       | Rule when a node writes it            | Why                                                          |
| --------- | ------------------------------------- | ------------------------------------------------------------ |
| `history` | **adds** to the old list (a reducer)  | The history only grows. We never throw old items away.       |
| `calls`   | **replaces** the old value (default)  | Only the latest requests matter. Old ones are already done.  |

**A reducer** is the rule for how a new value joins the old one. `operator.add` on two lists is just `+`.
Our old line `history += response.output` was a reducer written by hand.

Before and after one model call:

```text
history before:  [user: "How much is black tea?"]
model node returns:  {"history": [function_call list_teas]}
history after:   [user: "How much is black tea?", function_call list_teas]     ← ADDED, not replaced
```

### Step 3. The model node

```python
def call_model(state: AgentState) -> dict:
    response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=state["history"])
    return {
        "history": list(response.output),                                              # ADD these to the history
        "calls": [item for item in response.output if item.type == "function_call"],   # REPLACE the old calls
    }
```

The node **reads** `state["history"]` and **returns only what changed**. It does not touch the whole state.
(This is the rule from 7.1: "return only the update".)

**A small question:** where does `client` come from? A node only receives the state.
We do not want the client **in** the state (it is not data, it is a tool). So we build the nodes **inside a function**
that receives the client, and the nodes can see it:

```python
def build_graph(client):
    def call_model(state): ...      # can see `client` because it is defined inside build_graph
    def run_tools(state): ...
    ...
    return builder.compile()
```

This is the same trick as `main(input_fn=input, client=None)` from section 1.
A test passes a **fake** client. The real run passes the real one.

### Step 4. The tools node

```python
def run_tools(state: AgentState) -> dict:
    outputs = []
    for call in state["calls"]:
        function = TOOL_FUNCTIONS[call.name]
        result = function(**json.loads(call.arguments))
        outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": result})
    return {"history": outputs, "calls": []}     # ADD the results. Clear the calls: they are done.
```

It is the same code as step 5 of section 3. It moved into its own box.
We clear `calls` at the end. Otherwise the old requests would still sit in the state.

### Step 5. The routing function (the conditional edge)

```python
def route(state: AgentState) -> str:
    return "tools" if state["calls"] else END
```

One line. It is the old `if not calls: return`. Remember from 7.1: a routing function is **not a node**.
It changes nothing. It reads the state and returns the **name of the next box**.

### Step 6. Wire it and compile

```python
builder = StateGraph(AgentState)
builder.add_node("model", call_model)
builder.add_node("tools", run_tools)
builder.add_edge(START, "model")                                # begin at the model
builder.add_conditional_edges("model", route, ["tools", END])   # the choice
builder.add_edge("tools", "model")                              # after tools, ALWAYS back to the model. The loop.
graph = builder.compile()
```

Five lines of wiring. There is no `while` anywhere. Draw it with `print(graph.get_graph().draw_mermaid())`:

```text
__start__ --> model;
model -.-> __end__;      ← dotted = conditional
model -.-> tools;        ← dotted = conditional
tools --> model;         ← solid = always. This arrow is the loop.
```

### Step 7. Run it and watch the state, tick by tick

Question: "How much is black tea?" We ran this graph with a fake model that answers in three rounds.
Each line below is one **tick** (one round of the graph):

```text
tick 1  model  →  history +1 (function_call list_teas)           calls: ['list_teas']
tick 2  tools  →  history +1 (function_call_output)              calls: []
tick 3  model  →  history +1 (function_call look_up_tea)         calls: ['look_up_tea']
tick 4  tools  →  history +1 (function_call_output)              calls: []
tick 5  model  →  history +1 (the final message)                 calls: []   → route says END
```

The history grew `1 → 2 → 3 → 4 → 5 → 6` items.
**Every model call got the full history.** We checked it: the fake model was sent 1, then 3, then 5 items.
That is "the history is the memory" from section 3. It still works. The reducer does the adding for us.

Notice that **one round = two ticks** (a `model` tick and a `tools` tick). Keep that in mind for the next part.

### Step 8. The safety limit: `recursion_limit` is our `MAX_ROUNDS`

In section 4 we added `MAX_ROUNDS = 5`. Here the same job is done by `recursion_limit`.
But it counts **ticks**, not rounds. One round is two ticks. We measured it with a model that **never** stops asking for tools:

| `recursion_limit` | Model calls before it stopped |
| ----------------- | ----------------------------- |
| 9                 | 5                             |
| 10                | 5                             |
| 11                | 6                             |

And the smallest limit that lets a run **finish** with `n` model calls is `2 × n`
(1 call needs 2, 3 calls need 6, 5 calls need 10).

**Rule of thumb:** `recursion_limit = 2 × MAX_ROUNDS`. For 5 rounds, use `10`.

When the limit is hit, LangGraph raises an error:

```text
GraphRecursionError: Recursion limit of 5 reached without hitting a stop condition.
```

**This is different from section 4.** In `s04_guarded_agent.py`, when the rounds ran out, our code **saved a polite reply**
so the chat could go on. In a graph, you get an **exception** (a crash signal). You must `try / except` it **outside** the graph,
in `main`, and print your own polite message. Think about this when we write the spec.

### Step 9. The chat memory: the graph forgets between runs

In section 3, `main` kept one `history` list for the whole chat. A graph run starts **fresh** every time you call `invoke`.
It does not remember the last question. We tested it: a second question to a fresh graph sends 1 item, not 3.

**Fix for now (by hand again):** `main` keeps the history and gives it back.

```python
result = graph.invoke({"history": history + [{"role": "user", "content": question}], "calls": []}, config)
history = result["history"]          # keep it for the next question
```

| Without passing it back | Passing it back                  |
| ----------------------- | -------------------------------- |
| 2nd question: model sees 1 item | 2nd question: model sees 3 items |

This is the same trick as section 3. **In section 13, a checkpointer will do this for us**, by saving the state under a `thread_id`.
Then `main` will not need to carry the history.
(We tried a checkpointer with these OpenAI items in memory and it worked. We will check again properly in section 13.)

### Two traps (we ran both)

**Trap 1. You forget the reducer on `history`.**

```python
class AgentState(TypedDict):
    history: list          # no reducer!
```

Nothing crashes. It is worse: it fails **quietly**. Each node **replaces** the history with only its own small update.
The model was sent `[1, 1, 1]` items on its three calls. It never saw the user's question again.
The model would answer a question it cannot see.

| With `operator.add`          | Without a reducer       |
| ---------------------------- | ----------------------- |
| items sent: `1, 3, 5`        | items sent: `1, 1, 1`   |

**Trap 2. You forget the arrow `tools → model`.**

Again nothing crashes. The graph runs `model`, runs `tools`, and then **stops**. The last item in the history is a tool result.
The model got only **one** call, so it never wrote an answer. The user sees nothing useful.
The loop is a single arrow. If it is missing, there is no loop.

## In code

All of it, in one piece. This is what the spec will build (with the real tools and `INSTRUCTIONS` copied in from section 3):

```python
import json
import operator
from typing import Annotated

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

RECURSION_LIMIT = 10      # 2 x 5 rounds. The old MAX_ROUNDS.


class AgentState(TypedDict):
    history: Annotated[list, operator.add]   # grows. A reducer adds new items.
    calls: list                              # replaced each time. The tool requests of the latest reply.


def build_graph(client):
    def call_model(state: AgentState) -> dict:
        response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=state["history"])
        return {
            "history": list(response.output),
            "calls": [item for item in response.output if item.type == "function_call"],
        }

    def run_tools(state: AgentState) -> dict:
        outputs = []
        for call in state["calls"]:
            result = TOOL_FUNCTIONS[call.name](**json.loads(call.arguments))
            outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": result})
        return {"history": outputs, "calls": []}

    def route(state: AgentState) -> str:
        return "tools" if state["calls"] else END

    builder = StateGraph(AgentState)
    builder.add_node("model", call_model)
    builder.add_node("tools", run_tools)
    builder.add_edge(START, "model")
    builder.add_conditional_edges("model", route, ["tools", END])
    builder.add_edge("tools", "model")
    return builder.compile()
```

Run it:

```python
graph = build_graph(client)
result = graph.invoke(
    {"history": [{"role": "user", "content": "How much is black tea?"}], "calls": []},
    {"recursion_limit": RECURSION_LIMIT},      # a top-level config key, not under "configurable"
)
```

### What the library saved us, and what it did not

| LangGraph did for us                                   | We still wrote ourselves                      |
| ------------------------------------------------------ | --------------------------------------------- |
| The `while` loop                                       | The model call (`client.responses.create`)    |
| Adding to the history (the reducer)                    | Running each tool, and its error handling     |
| The round limit (`recursion_limit`)                    | The tool descriptions the model reads         |
| A picture of the plan (`draw_mermaid`)                 | The chat memory between questions (until section 13) |
| A place for save, pause and resume to plug in (later)  | The polite message when the limit is hit      |

**Two ready-made parts exist, and we do not use them yet.** `MessagesState` (a state with a ready `messages` list)
and `ToolNode` (a ready tools node). They are made for **LangChain's** message objects.
Our history holds **OpenAI's** items, because we call the OpenAI client by hand. We build our own first (the "by hand first" rule),
so you see exactly what they save. `MessagesState` comes in section 8. `create_agent` (section 10) uses them for you.

## Connects to

- **Section 3 (the agent loop):** this is the same agent, rebuilt. The test is simple: ask the same questions, get the same answers.
- **Section 4 (guards):** `MAX_ROUNDS` → `recursion_limit`. The tool error guard (`run_tool` never raises) is **not** part of LangGraph.
  It stays as a `try / except` inside the tools node.
- **Section 7.1 (workflow shapes):** the agent is **Shape 3 (conditional) + Shape 4 (loop)**. You already know both parts.
- **Next, section 8 (state and reducers):** we look closely at reducers and `MessagesState`, and add custom fields
  (the half-collected lead and complaint) to the state. That is Finding 6-7 from lesson 06.
- **Then section 9 (`Command`):** a tool that changes the state. The `step` machine from section 6 comes back.

## Try it yourself

On paper first:

1. **Predict.** The user asks "How much is green tea?". The model calls `look_up_tea` directly and then answers.
   Write the state after each tick. How many ticks? (Hint: model, tools, model.)
2. **Pick the limit.** We want at most 3 model calls. What `recursion_limit` do you set?
   (Hint: `2 × 3`.)
3. **Break it on purpose** (once the spec is built): remove the reducer from `history`. Run it with the fake model.
   Look at `client.calls` (the list of requests the fake keeps). How many items did each call get?

This leads to the next spec: **`/new-spec langgraph_agent stategraph-agent-loop`**.
It builds `s07_agent_graph.py` in `projects/langgraph_agent/`. It uses the same fake model as the vanilla tests
(so no API key is needed), plus one test that calls the real model and is skipped without a key.

## Check yourself

1. Why can the `model` node and the `tools` node not share a local variable like `calls`? What do they use instead?
2. `history` has a reducer and `calls` does not. What does each one do when a node writes to it?
3. Which single line of wiring makes the loop? What happens if you forget it?
4. You want at most 4 model calls. What `recursion_limit` do you set, and why not 4?
5. A user asks a second question in the same chat. Why does the graph not remember the first one, and what do we do about it for now?

<details><summary>Answers</summary>

1. They are two separate functions, so a local variable inside one is invisible to the other.
   They pass data through the **state**. That is why `calls` is a key in `AgentState`.
2. `history` (with `operator.add`) **adds** the new items to the old list. `calls` (no reducer) **replaces** the old value.
3. `builder.add_edge("tools", "model")`. Without it the graph runs `model`, then `tools`, and stops.
   The model never sees the tool result, so it never writes an answer. Nothing crashes, so it is easy to miss.
4. `8` (that is `2 × 4`). One round is two ticks (`model` and `tools`), and `recursion_limit` counts ticks, not rounds.
   A limit of 4 would stop the graph after only 2 model calls.
5. Each `invoke` starts from a fresh state, and nothing saved the old one. For now, `main` keeps the `history` list
   and passes it back in. In section 13 a checkpointer does this for us.

</details>

## Sources

- [Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents): the agent as `llm_call` node, `tool_node`, and a `should_continue` conditional edge with an edge back to the model.
- [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api): state, nodes, edges, reducers, recursion limit.
- [Build sequences, branches, and loops](https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow): conditional edges and loops.
- Checked on 2026-12-17 through the `langchain-docs` MCP server and the `langgraph-fundamentals` skill.
  The graph above was run with LangGraph 1.3.3 and openai 3.57.0 (Python 3.13), using a **fake** model that returns real SDK items.
  The tick trace, the item counts (`1, 3, 5` and `1, 1, 1`), the `recursion_limit` table and both traps are copied from those runs.
  We did **not** call the real model for this lesson.
