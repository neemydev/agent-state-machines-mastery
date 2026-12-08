# 04 — Where the loop hurts

**Section:** 4 of 15 · **Project:** vanilla_agent · **Date:** 2026-11-28

**Provider:** OpenAI, model `gpt-6-luna`, Responses API.

## In one sentence
The spec 003 agent trusts the model and the tools completely. A real agent needs **guards**: a limit on rounds,
and tool errors turned into messages the model can read. Every guard is more code you write by hand,
and that is why agent frameworks exist.

## Why it matters
Your agent in [s03_agent_loop.py](../projects/vanilla_agent/src/vanilla_agent/s03_agent_loop.py) has four weak spots:

| Weak spot | What happens | How bad |
|---|---|---|
| **1. No round limit** | `while True` runs until the model stops asking for tools. If it never stops, the loop never ends. | Every round is a paid model call. A stuck agent costs money until you kill it. |
| **2. A tool error crashes the agent** | `look_up_tea("jasmine")` raises `KeyError`. The error goes up through `run_agent` and `main`. | The chat stops, and **the whole history is lost**. The user sees a Python traceback. |
| **3. Every tool is three edits** | A new tool needs a function, a line in `TOOL_FUNCTIONS`, and a hand-written JSON schema. | The schema can drift from the function. Rename `tea` to `name` in the function only, and every call fails. |
| **4. The history keeps growing** | Each round adds items. Each call sends all of them. | In spec 002's debug run, input tokens went 119 → 225 in one round trip. Long chats get slow and expensive. |

In spec 003 you saw the model behave well: for "jasmine", it called `list_teas` first and never crashed.
**That was the model being careful, not your code being safe.** A real agent must stay safe when the model makes a mistake.

## How it works

### Guard 1: a round limit

Swap `while True` for a `for` loop with a maximum. You learned the difference just before this lesson:

- `while True` means "repeat until something inside says stop". It has no end of its own.
- `for rounds in range(1, MAX_ROUNDS + 1)` means "repeat at most `MAX_ROUNDS` times". It **always** ends.

The `return` inside still works: if the model answers in round 2, the function returns in round 2.
If the loop runs out, the code after the loop runs, and you return a polite message instead of looping forever.

```text
MAX_ROUNDS = 5

round 1 → tools → round 2 → tools → ... → round 5 → tools → loop ends
                                                              │
                                     return "Sorry, I could not finish that."
```

### Guard 2: errors become results

The model cannot fix what it cannot see. So instead of crashing, send the error **back to the model as the tool result**.
It is still a normal `function_call_output` with the same `call_id`. Only the text says "error".

There are two kinds of error, and each gets its own guard:

| Kind | Example | Where to handle it | What the model gets |
|---|---|---|---|
| **Expected** (the input is wrong) | `look_up_tea("jasmine")` | **Inside the tool.** Check first, return a clear message. | `{"error": "We do not sell jasmine. Call list_teas for the names."}` |
| **Unexpected** (a bug, a bad tool name) | the model asks for `look_up_coffee`; a typo in your code | **In the loop**, around every tool run. A safety net. | `{"error": "look_up_coffee failed: KeyError"}` |

The expected-error message tells the model **what to do next**. Then the model can recover by itself:

```text
round 1   model asks:  look_up_tea {"tea": "jasmine"}
          tool result: {"error": "We do not sell jasmine. Call list_teas for the names."}
round 2   model asks:  list_teas {}
          tool result: ["green", "black", "oolong"]
round 3   answer: Sorry, we don't sell jasmine. We have green, black and oolong tea.
```

No crash, and the history survives. This flow is an illustration. The real model may answer in round 2 without `list_teas`.

**Do not send raw error text to the model by default.** An error message can hold internal details, like file paths or
database names. LangChain's docs give the same advice: name the error type, and choose what you show.

### Weak spots 3 and 4: we only look at them

We fix guards 1 and 2 by hand in the spec. For 3 and 4, it is enough to **feel the pain** for now:

- **More tools:** in the try-it task, you add a third tool. Count the edits.
- **Growing history:** fixing it means cutting or summarizing old items. Doing that safely is hard.
  For example, you must never cut a `function_call` and keep its `function_call_output`.
  Frameworks have this ready-made, so we will use theirs later.

## In code

The spec 003 loop with both guards. **Only the marked lines are new.**
This code has not been run yet. We build and test it through the spec.

```python
MAX_ROUNDS = 5                                                         # NEW


def look_up_tea(tea: str) -> str:
    if tea not in TEAS:                                                # NEW: expected error
        return json.dumps({"error": f"We do not sell {tea}. Call list_teas for the names."})
    return json.dumps(TEAS[tea])


def run_tool(call) -> str:                                             # NEW: the safety net
    try:
        function = TOOL_FUNCTIONS[call.name]
        return function(**json.loads(call.arguments))
    except Exception as error:
        return json.dumps({"error": f"{call.name} failed: {type(error).__name__}"})


def run_agent(client, history):
    for rounds in range(1, MAX_ROUNDS + 1):                            # CHANGED: was "while True"
        print(f"--- round {rounds} ---")
        response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=history)
        history += response.output

        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text, rounds

        for call in calls:
            result = run_tool(call)                                    # CHANGED: was 2 lines
            print(f"model asks:  {call.name} {call.arguments}")
            print(f"tool result: {result}")
            history.append({"type": "function_call_output", "call_id": call.call_id, "output": result})

    return "Sorry, I could not finish that. Please try a simpler question.", MAX_ROUNDS   # NEW
```

The new parts, line by line:

- **`for rounds in range(1, MAX_ROUNDS + 1)`** counts 1, 2, 3, 4, 5, then stops. It replaces both `while True`
  and the manual `rounds += 1`.
- **`if tea not in TEAS`** checks before the lookup, so `KeyError` never happens for a wrong tea name.
- **`try: ... except Exception as error:`** catches **any** error while running a tool. That includes a tool name
  the model made up, bad arguments, or a bug in your tool. The agent keeps going.
- **`type(error).__name__`** gives just the error's name, like `"KeyError"`, not its full message.
- **The last `return`** runs only when all 5 rounds were used up without an answer.

## What frameworks give you instead

Each guard you just wrote by hand has a ready-made version. This table is the reason Parts C and D exist:

| Problem | By hand (this section) | LangGraph / LangChain |
|---|---|---|
| Endless loop | `for rounds in range(MAX_ROUNDS)` | LangGraph's `recursion_limit`. LangChain's `ModelCallLimitMiddleware(run_limit=...)` and `ToolCallLimitMiddleware`. |
| Tool error crashes the run | `try/except` around each tool | LangChain's `ToolErrorMiddleware`, or your own `@wrap_tool_call` middleware |
| Hand-written JSON schemas | one dict per tool | LangChain's `@tool` builds the schema from the function's type hints and docstring |
| Growing history | (not fixed) | LangChain's `SummarizationMiddleware` |

**One surprise from the docs:** LangGraph's default `recursion_limit` in Python is very high: 10,007 steps since
version 1.1.4. So even with a framework, **you should set your own limit.** The framework gives you the guard;
you still choose its value.

## Connects to
- **Section 3 (the agent loop):** the same loop. `while True` becomes a `for` with a maximum.
- **Section 5-6 (state machines):** a round limit is a simple kind of state, a counter that ends the run.
  Section 6 adds a `step` field that decides which tools the model may use.
- **Section 7 (LangGraph):** `recursion_limit` is the graph version of `MAX_ROUNDS`.
- **Section 11 (middleware):** `@wrap_tool_call` is the framework version of `run_tool`'s `try/except`.

## Try it yourself
No code. On paper or in a text file.

1. With `MAX_ROUNDS = 5`, a model that **always** asks for a tool makes how many model calls? What does the user see?
2. You want a third tool, `place_order(tea, quantity)`. List every place in `s03_agent_loop.py` you must change.
3. The model asks for `look_up_coffee`, which does not exist. Follow the new code: which line catches it,
   and what does the model get back?

Then build it: `/new-spec vanilla_agent loop guards`.

## Check yourself
1. Why can `for rounds in range(...)` not run forever, when `while True` can?
2. Why send a tool error back to the model, instead of only printing it?
3. What is the difference between the check inside `look_up_tea` and the `try/except` in `run_tool`?
4. LangGraph has `recursion_limit`. Why should you still set it yourself?

<details><summary>Answers</summary>

1. `range(1, MAX_ROUNDS + 1)` is a list of 5 numbers. A `for` loop stops when the list runs out.
   `while True` has no end of its own. Only a `return` or `break` inside can stop it.
2. The model can read it and recover: try another name, call `list_teas`, or tell the user. If you only print it,
   the model never knows, and the agent either crashes or answers without the data.
3. The check in `look_up_tea` handles an **expected** problem and gives the model a helpful next step.
   The `try/except` is a **safety net** for anything unexpected, such as a made-up tool name or a bug.
4. Its default in Python is very high (10,007 steps since 1.1.4). A stuck agent could make thousands of paid calls first.

</details>

## Sources
- [LangGraph: recursion limit](https://docs.langchain.com/oss/python/langgraph/graph-api#recursion-limit):
  "The recursion limit caps how many super-steps one run may execute." Default 10,007 since 1.1.4; raises `GraphRecursionError`.
- [LangChain built-in middleware: Tool error](https://docs.langchain.com/oss/python/langchain/middleware/built-in#tool-error):
  turns tool exceptions into error messages the model can see. Advises naming the exception type over the raw message.
- [LangChain tools: error handling](https://docs.langchain.com/oss/python/langchain/tools#error-handling): a `@wrap_tool_call` example.
- [Deep Agents fault tolerance: call limits](https://docs.langchain.com/oss/python/deepagents/fault-tolerance#call-limits):
  `ModelCallLimitMiddleware(run_limit=50)`, `ToolCallLimitMiddleware(run_limit=200)`.
- Our own runs: spec 002's debug run (input tokens 119 → 225), and spec 003's jasmine question (the model was careful).
