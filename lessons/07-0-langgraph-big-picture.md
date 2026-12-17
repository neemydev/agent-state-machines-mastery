# 07.0 — LangGraph: the big picture

**Section:** 7.0 of 15 (a mini lesson before section 7, no code to build) · **Project:** `langgraph_agent` (not started yet) · **Date:** 2026-12-15

> Read this to get the **map**. Each part below gets its own section later, with code.
> You do not need to remember it all now. Come back to it when a word is new.

## In one sentence

**LangGraph is a library for building an agent as a state machine.** You describe the steps as a graph
(boxes and arrows). LangGraph runs the loop for you, keeps the state, and can **save, pause and resume** it.

You already know the idea. In section 6 you built a state machine around an agent loop by hand.
LangGraph is the same idea, with the hard production parts already built.

## Why it matters

### What our hand-made agent cannot do (yet)

`s06_support_agent.py` works. But look at what it would take to make it ready for real customers:

| A real customer needs...                                | In our hand-made code                      | In LangGraph                                                                      |
| ------------------------------------------------------- | ------------------------------------------ | --------------------------------------------------------------------------------- |
| Close the chat, come back tomorrow, carry on            | The state lives in memory. It is gone.     | **Checkpointer** + `thread_id`                                            |
| A manager approves a refund before it is paid           | We cannot pause the loop and wait.         | **`interrupt()`**, then resume                                            |
| The server crashes in the middle of a run               | Start again from zero.                     | **Durable execution**: resume from the last saved step                      |
| "What happened in that chat on Tuesday?"                | We print lines to the screen.              | **Checkpoints** (every step saved), **time travel**, LangSmith traces |
| Show "Checking stock..." while it works                 | Not built.                                 | **Streaming**                                                               |
| Keep the half-collected lead details safe (Finding 6-7) | Only in the chat history.                  | **Custom state fields**                                                     |
| A tool that moves the step itself                       | Our code checks `MOVES` after each tool. | **`Command`**                                                             |

You **could** build all of this yourself. It is a lot of hard code, and easy to get wrong.
LangGraph is that code, already written and tested.

### Why a Forward Deployed Engineer needs it

A customer's real process is rarely "a model and some tools in a loop". It has **steps**, **branches**,
**approvals**, **long waits**, and it **must not lose work** when something fails. That is a graph with saved state.
LangGraph is built for exactly that: it calls itself a *runtime* for "long-running, stateful agents".
Knowing it well means you can turn a customer's process into a working, reliable agent.

## The family: where LangGraph sits

LangChain (the company) makes four tools. They stack on top of each other:

```text
  Deep Agents   a "harness": a ready-made agent with planning, files, subagents   ← most ready-made
      │ built on
  LangChain     a "framework": models, tools, create_agent, middleware
      │ built on
  LangGraph     a "runtime": graphs, state, saving, pausing, streaming          ← most control
  ─────────────────────────────────────────────────────────────────────
  LangSmith     a platform beside all of them: traces, tests (evaluation), deploy
```

The docs say it directly: **"LangChain 1.0 is built on top of LangGraph."**
When you call LangChain's `create_agent(...)`, it builds a LangGraph graph for you underneath.

### What does "runtime" mean?

A **runtime** is the part that **runs your code for you and looks after it while it runs**.
You write the *what* (the steps). The runtime does the *how*: starts each step, keeps the data, saves progress,
and recovers when something breaks.

**An everyday example.** A recipe only *describes* steps: "chop, then fry, then serve". A **kitchen manager** runs it:
starts each step on time, does two steps at once when possible, writes down "step 2 of 3 done", carries on from
step 2 after a power cut (not from zero), and stops to ask the owner when a decision is needed.
**The graph is the recipe. LangGraph is the kitchen manager.**

**You already wrote a small runtime.** In `s06_support_agent.py`, the tools and step prompts were *your steps*.
The `while` loop, the `state` dict in memory, `MAX_ROUNDS` and the `print` lines were *your runtime*.
It forgot everything when the chat closed, could not pause, and started again after a crash.
LangGraph is a full runtime: it saves after every step, pauses and resumes, survives crashes, and streams progress.

So "a runtime for **long-running, stateful** agents" means: it runs your agent's steps and keeps its data safe,
even when a run lasts minutes or days (long-running) and must keep its data the whole time (stateful).

| Word                | Means                                                              | Example                            |
| ------------------- | ------------------------------------------------------------------ | ---------------------------------- |
| **Runtime**   | Runs your steps and looks after them (saving, pausing, recovering) | LangGraph (also Temporal, Inngest) |
| **Framework** | Ready-made building blocks, so you write less code                 | LangChain                          |
| **Harness**   | A complete agent with tools included; you mostly configure it      | Deep Agents, Claude Agent SDK      |

### So: LangGraph or LangChain?

It is **not** one or the other. They are two layers of the same stack. The question is how much control you need:

| Use...                               | When                                                                         | Example                                                       |
| ------------------------------------ | ---------------------------------------------------------------------------- | ------------------------------------------------------------- |
| **LangChain** `create_agent` | One agent, a fixed set of tools, a simple loop                               | "Answer questions about our teas"                             |
| **LangGraph**                  | You must control the **flow**: steps, branches, approvals, saved state | Our support agent: a hub, workflows, rules on which tool when |
| **Deep Agents**                | A long task that needs planning, files and helpers                           | "Research 20 suppliers and write a report"                    |

**Why we learn LangGraph first, then LangChain (Part D):** `create_agent` hides a graph. If you know the graph,
you know what `create_agent` does, and you can drop down to LangGraph when it is not enough.
Same rule as always: **by hand first** (sections 1-6), then the runtime (7-9), then the shortcut (10-12).

## The map: every main part of LangGraph

One picture first. This is our agent loop from section 3, drawn as a LangGraph graph:

```text
                      ┌──────────── STATE (shared by every box) ─────────────┐
                      │  messages: [...]      step: "browsing"     lead: {...}│
                      └───────────────────────────────────────────────────────┘
                                 ▲ each node reads it, returns an UPDATE

   START ──▶ ┌──────────────┐  model asked for tools?   ┌──────────────┐
             │  model node  │ ─────────── yes ─────────▶│  tools node  │
             └──────────────┘ ◀─────────────────────────└──────────────┘
                    │ no            (normal edge back)
                    ▼
                   END

   Under it all:  CHECKPOINTER  saves the state after every step  (per thread_id)
```

Now the parts, in six groups. Each row says **what it is**, **what it replaces from our code**, and **when we learn it**.

### Group 1: the three building blocks (state, nodes, edges)

The docs sum it up: **"nodes do the work; edges decide what runs next."**

| Part                          | What it is, in plain words                                                                                      | In our hand-made code                                     | Section |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- | ------- |
| **State**               | The shared data every step can read. You describe its shape once (a schema).                                    | The `state` dict: `{"step", "history"}`               | 7, 8    |
| **Node**                | One box = one Python function. It reads the state and **returns an update** (only the parts that change). | "Call the model" and "run the tools" inside `run_agent` | 7       |
| **Edge**                | An arrow: "after this box, run that box".                                                                       | The order of lines inside the loop                        | 7       |
| **Conditional edge**    | An arrow that **picks** where to go, from the state. A small function returns the next node's name.       | `if not calls: return`                                  | 7       |
| **`START` / `END`** | Special names for "where the graph begins" and "where it stops".                                                | Entering `run_agent` / `return`                       | 7       |
| **`StateGraph`**      | The builder. You add nodes and edges to it, then call **`.compile()`** to get a graph you can run.      | Writing the `while` loop yourself                       | 7       |

### Group 2: state in more detail

| Part                          | What it is                                                                                                                              | In our code                                                       | Section |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | ------- |
| **Reducer**             | A rule for **how** an update joins the state: replace the old value, or add to it. Without one, a new value replaces the old one. | `state["history"] += response.output` (we always added by hand) | 8       |
| **`MessagesState`**   | A ready-made state with one `messages` list that **adds** new messages (it has the reducer built in).                           | `history`                                                       | 7, 8    |
| **Custom state fields** | Your own fields next to `messages`: `step`, `lead`, `complaint`...                                                              | `state["step"]`. The lead details had no field (Finding 6).     | 8       |

### Group 3: smarter control flow

| Part                      | What it is                                                                                                                 | In our code                                                        | Section |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ------- |
| **`Command`**     | A node (or a tool) returns **an update AND where to go next**, in one object: `Command(update={...}, goto="...")`. | A tool works, then our code looks up `MOVES` and moves the step. | 9       |
| **`Send`**        | Run the same node many times **in parallel**, each with its own input ("fan out").                                   | Not built.                                                         | later   |
| **Subgraph**        | A whole graph used as one node inside a bigger graph.                                                                      | Lesson 06: "with 20 workflows, group them".                        | later   |
| **Recursion limit** | The most steps one run may take. Past it: `GraphRecursionError`. Default 10,007 (since 1.1.4), so set your own.          | `MAX_ROUNDS = 5`                                                 | 7       |
| **Super-step**      | One "tick" of the graph. Nodes that run in parallel share a tick. The recursion limit counts ticks.                        | One round                                                          | 7       |

### Group 4: running it

| Part                 | What it is                                                                                                                          | In our code                  | Section |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- | ------- |
| **`invoke`** | Run the graph to the end and get the final state.                                                                                   | `run_agent(client, state)` | 7       |
| **`stream`** | Run it and get results **while it works**: each step's update, the model's words as they come, or your own progress messages. | `print(...)` lines         | later   |

### Group 5: memory and saving (persistence)

| Part                             | What it is                                                                                                                                    | In our code                          | Section |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------ | ------- |
| **Checkpointer**           | Saves a snapshot of the state **after every step**. `InMemorySaver` for learning; a database one (for example Postgres) for real use. | Nothing. Close the chat, it is gone. | 13      |
| **Thread** (`thread_id`) | The name of one conversation. Same `thread_id` = carry on where you left off.                                                               | One `main()` run                   | 13      |
| **Durable execution**      | Because every step is saved, a run can **survive a crash** and resume from the last saved step.                                         | Start again                          | 13      |
| **Time travel**            | Go back to an old checkpoint: **replay** it, or **fork** it (change the state and try another path).                              | Not possible                         | 13      |
| **Store**                  | Long-term memory **across** threads: facts about a customer that every chat can use.                                                    | Not built                            | later   |

**Checkpointer vs store, in one line:** the checkpointer remembers **this conversation**; the store remembers **this customer**.

### Group 6: humans in the loop

| Part                      | What it is                                                                                                                            | In our code  | Section |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------ | ------- |
| **`interrupt()`** | Inside a node: **pause** the graph here, save everything, and show a question to a human.                                       | Not possible | 14      |
| **Resume**          | Run the graph again with `Command(resume=answer)`. The answer comes back as the result of `interrupt()`, and the node carries on. | Not possible | 14      |

`interrupt()` **needs a checkpointer and a `thread_id`**. That makes sense: to pause and come back later,
the graph must save its place.

### Around the graph (good to know the names)

| Name                       | What it is                                                                                                                                                         |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **`ToolNode`**     | A ready-made "tools" node: runs the tools the model asked for. It can send tool errors back to the model (like our section 4 guard).                               |
| **`RetryPolicy`**  | Try a node again after a short wait, for errors like "no internet" or "too many requests".                                                                         |
| **Functional API**   | A second way to use LangGraph, with plain functions instead of drawing a graph. The docs say: **prefer the Graph API for new agents.** We use the Graph API. |
| **LangSmith**        | Records every step of every run (a **trace**), so you can see what the agent did and why. Also for tests and deployment.                                     |
| **LangSmith Studio** | A visual app: see your graph drawn, run it, look inside the state at each step.                                                                                    |
| **Agent Server**     | Runs your graph as a web service in production, with saving built in.                                                                                              |

## Workflows: what they are, and how LangGraph builds them

### What is a workflow?

The docs give a short definition:

- **Workflow:** "predetermined code paths", designed to run in a certain order. **You** decide the path.
- **Agent:** "dynamic", it decides its own process and tool use. **The model** decides the path.

So a workflow is a **plan of steps that you draw in advance**. Some steps may call a model (an "agentic" step),
but the order of the steps is yours. Lesson 06 said our step machine is **both**: a workflow between steps, an agent inside a step.

In LangGraph, a workflow is simply **a graph**: each step is a node, and the edges are the plan.
The same three parts (state, nodes, edges) build every workflow. What changes is **how you wire the edges**.

### The 4 basic shapes (and 2 extra ones)

Every workflow, however big, is made from these shapes. Learn them like Lego bricks.

**1. Sequential** (one after another): `add_edge`

```text
START → write_description → check_tone → END
```

Step 2 uses what step 1 wrote. Each step runs only when the one before it is done.

**2. Parallel** (at the same time, then join): several `add_edge` from one node, and one node they all lead to

```text
                ┌→ check_stock ──┐
START → order ──┼→ check_price ──┼→ summary → END
                └→ check_delivery┘
```

The three checks run **in the same tick** (super-step). `summary` waits for all of them.
If they all write to the **same** state field, that field needs a **reducer** (add, not replace), or the last one wins.

**3. Conditional** (pick one branch): `add_conditional_edges` with a small routing function

```text
                    ┌→ complaint_flow → END
START → classify ───┤
                    └→ sales_flow ─────→ END
```

`classify` writes what it found to the state. The routing function reads it and returns the next node's name.

**4. Loop** (go back, until a condition is met): an edge back, plus a conditional edge to `END`

```text
START → draft_reply → review ──good?──yes──→ END
             ▲                    │
             └─────────no─────────┘
```

A loop **must** have a way out (the conditional edge). The **recursion limit** is the safety net if it never stops.

**5. Dynamic fan-out** (as many parallel workers as the data needs): `Send`

```text
START → plan ──Send×N──→ worker, worker, worker ... → combine → END
```

Like "parallel", but you do not know the number of branches until the program runs (for example, one worker per supplier).

**6. Pause for a human**: `interrupt()` inside a node (needs a checkpointer)

```text
START → prepare_refund → [ pause: "Approve £60?" ] → pay_refund → END
```

### The named patterns are made of these shapes

The 6 patterns in the docs (from Anthropic's "Building effective agents") are combinations of the shapes:

| Pattern                       | Made of                                                    | Tea shop example                                    |
| ----------------------------- | ---------------------------------------------------------- | --------------------------------------------------- |
| **Prompt chaining**     | sequential (+ maybe a conditional "gate" that stops early) | Write a product description, then check its tone    |
| **Parallelization**     | parallel                                                   | Check stock, price and delivery at once             |
| **Routing**             | conditional                                                | "Complaint or sales question?" → the right flow    |
| **Orchestrator-worker** | dynamic fan-out (`Send`)                                 | Split "compare 10 suppliers" into 10 workers        |
| **Evaluator-optimizer** | loop                                                       | Draft a reply to an angry customer, review, improve |
| **Agent**               | loop where **the model** picks the next step         | Our support agent                                   |

So "how many types of workflows are there?" has a simple answer: **4 basic shapes** (sequential, parallel,
conditional, loop), **2 extras** (`Send`, `interrupt`), and **many named patterns** built from them.

### What LangGraph does for you in a workflow

You only **describe** the shape (nodes + edges). LangGraph then:

| You describe...               | LangGraph does...                                                                             |
| ----------------------------- | --------------------------------------------------------------------------------------------- |
| Two edges out of one node     | runs both branches **at the same time**, in one super-step                              |
| Several edges into one node   | **waits**, then merges every branch's update into the state (with reducers)             |
| A conditional edge            | calls your routing function and follows the name it returns                                   |
| An edge back (a loop)         | keeps going, and stops with an error at the **recursion limit**                         |
| `compile(checkpointer=...)` | **saves** the state after every step, so a long workflow can survive a crash or a pause |

By hand, each of those is your own code (threads for parallel, a `while` for loops, saving to files...).
In LangGraph, each is **one line of wiring**. We build all of them in **section 7.1**.

## How our support agent will look in LangGraph

| `s06_support_agent.py` (by hand)            | LangGraph                                          | Section |
| --------------------------------------------- | -------------------------------------------------- | ------- |
| `while` loop in `run_agent`               | the compiled graph runs itself                     | 7       |
| "call the model"                              | `model` node                                     | 7       |
| "run each tool"                               | `tools` node (or `ToolNode`)                   | 7       |
| `if not calls: return`                      | conditional edge → `tools` or `END`           | 7       |
| `MAX_ROUNDS = 5`                            | `recursion_limit`                                | 7       |
| `state = {"step", "history"}`               | state schema: `messages` + `step`              | 8       |
| `history +=`                                | the `messages` reducer                           | 8       |
| half-collected lead / complaint (Finding 6-7) | custom state fields                                | 8       |
| `MOVES` + "move only when the tool worked"  | the tool returns `Command(update={"step": ...})` | 9       |
| the state is lost when the chat closes        | checkpointer + `thread_id`                       | 13      |
| "a manager must approve"                      | `interrupt()` + resume                           | 14      |

**Everything you built by hand has a home.** That is the payoff of sections 1-6.

## In code (a taste, not to run yet)

Our agent loop as a graph. Section 7 builds this properly, with tests. Here, just read the shape:

```python
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.checkpoint.memory import InMemorySaver

def call_model(state: MessagesState) -> dict:          # a NODE: reads the state...
    reply = ...                                         #   (call gpt-6-luna with state["messages"])
    return {"messages": [reply]}                        # ...returns an UPDATE. The reducer ADDS it to the list.

def run_tools(state: MessagesState) -> dict:           # another NODE
    results = ...                                       #   (run each tool the last reply asked for)
    return {"messages": results}

def route(state: MessagesState) -> str:                # the CONDITIONAL EDGE's function
    last = state["messages"][-1]
    return "tools" if last.tool_calls else END          # same idea as `if not calls: return`

builder = StateGraph(MessagesState)                     # the builder, with our state shape
builder.add_node("model", call_model)
builder.add_node("tools", run_tools)
builder.add_edge(START, "model")                        # begin at the model
builder.add_conditional_edges("model", route, ["tools", END])
builder.add_edge("tools", "model")                      # after tools, always back to the model
graph = builder.compile(checkpointer=InMemorySaver())   # compile = make it runnable. Saves every step.

graph.invoke(
    {"messages": [{"role": "user", "content": "How much is green tea?"}]},
    {"configurable": {"thread_id": "chat-1"}, "recursion_limit": 10},
)
```

Notice what is **missing**: no `while`, no round counter, no "append to history" by hand. The graph does those.

## The road ahead

| Section       | Topic                                       | The LangGraph parts                                                         |
| ------------- | ------------------------------------------- | --------------------------------------------------------------------------- |
| **7.1** | Workflows in LangGraph                      | the 4 shapes: sequential, parallel, conditional, loop (and `Send`)        |
| **7.2** | `StateGraph` from scratch: our agent loop | state, nodes, edges, conditional edge, compile, invoke, recursion limit     |
| **8**   | State and reducers                          | reducers, `MessagesState`, custom fields (the lead and complaint details) |
| **9**   | `Command`                                 | a tool that changes the state; the step machine comes back                  |
| 10-12         | `create_agent` (LangChain)                | the ready-made graph, middleware, a step machine inside it                  |
| **13**  | Checkpointer and `thread_id`              | saving, threads, durable execution, time travel                             |
| **14**  | Interrupts                                  | pause, ask a human, resume                                                  |
| 15            | Capstone                                    | everything together                                                         |

## Connects to

- **Sections 3-4 (the loop and guards):** the loop becomes nodes + edges. `MAX_ROUNDS` becomes the recursion limit.
- **Sections 5-6 (state machines):** LangGraph **is** a state machine library. Your `step`, `STEP_TOOLS` and `MOVES`
  come back as state fields, routing and `Command`.
- **Lesson 06's findings:** Findings 6-7 (lost details) → custom state fields (section 8). Finding 7 and 9 → section 9.
- **Next: section 7.1**, where we build the workflow shapes in code. Then **7.2**, where we rebuild `run_agent` as a real graph.

## Try it yourself

No code. On paper or in a text file:

1. Draw `s06_support_agent.py` as a LangGraph graph. Which **nodes**? Which **edges**? Which one is a **conditional** edge?
2. Write the **state** fields you would want (hint: more than `messages`).
3. Mark with a star where these would go: a **checkpointer**, an **`interrupt()`** (say, for a refund over £50), and a **`Command`**.

Bring it to section 7.2. It leads to `/new-spec langgraph_agent stategraph-agent-loop`.

## Check yourself

1. Is LangChain an alternative to LangGraph? Explain in one sentence.
2. A node returns `{"step": "collecting_lead"}`. Does the rest of the state disappear?
3. What two things does `interrupt()` need to work, and why?
4. Checkpointer or store: "remember this customer likes oolong, in every future chat"?
5. Which part replaces our `MAX_ROUNDS = 5`, and why should you set it yourself?

<details><summary>Answers</summary>

1. No. LangChain 1.0 is **built on** LangGraph: `create_agent` makes a LangGraph graph for you. LangChain is the
   quick, ready-made layer; LangGraph is the layer underneath where you control the flow.
2. No. A node returns only an **update**. LangGraph merges it into the state. The other fields stay as they were.
3. A **checkpointer** and a **`thread_id`**. To pause and continue later, the graph must save its place (checkpointer),
   and know which conversation to continue (thread).
4. A **store**. It remembers across threads (all chats). A checkpointer only remembers one thread.
5. The **recursion limit** (`GraphRecursionError` when passed). Its default is very high (10,007), so a looping agent
   could burn many model calls before it stops. Set a small one, like we did with `MAX_ROUNDS`.

</details>

## Sources

- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview): "a low-level orchestration framework and runtime for long-running, stateful agents".
- [Runtimes, frameworks, and harnesses](https://docs.langchain.com/oss/python/concepts/products): "LangChain 1.0 is built on top of LangGraph"; when to use each.
- [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api): state, nodes, edges, super-steps, reducers, `Send`, `Command`, recursion limit.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence): checkpointer vs store, `thread_id`.
- [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts): `interrupt()` needs a checkpointer and a thread ID; resume with `Command(resume=...)`.
- [Time travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel): replay and fork.
- [Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents): chaining, routing, parallelization, orchestrator-worker, evaluator-optimizer, agents.
- [Functional API](https://docs.langchain.com/oss/python/langgraph/functional-api): "Prefer the Graph API for building new agents."
- Checked on 2026-12-15 through the `langchain-docs` MCP server and the `ecosystem-primer` and `langgraph-fundamentals` skills.
