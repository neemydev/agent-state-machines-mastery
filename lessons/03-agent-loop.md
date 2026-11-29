# 03 — The agent loop

**Section:** 3 of 15 · **Project:** vanilla_agent · **Date:** 2026-11-28

**Provider:** OpenAI, model `gpt-6-luna`, Responses API.

## In one sentence
Put section 2's "call the model → run the tools" inside a `while` loop, and stop only when
the model replies **without asking for a tool**. That loop is an agent.

## Why it matters
Section 2's code always makes exactly two model calls. That breaks in two ways:

| Question | What section 2 does | What goes wrong |
|---|---|---|
| "Hi!" | Call 1 already answers. Call 2 runs anyway. | A wasted, paid call. |
| "What's your cheapest tea that is in stock?" | The model may need to **see** one result before it knows what to ask next. Call 2 asks for another tool. | Our code never runs it. `output_text` is empty. |

The fix for both: **let the model decide how many rounds it needs.**
Your code keeps going until the model says "I'm done" by writing a normal answer.

This is the difference between a chat with tools and an agent:

- **Section 2:** your code decides the steps (always: call, tools, call).
- **Section 3:** the model decides the steps. Your code only runs the loop.

## How it works

### The loop, as a picture

```text
            ┌────────────────────────────────────────┐
            ▼                                        │
   ┌─────────────────┐                               │
   │  call the model │  (send the whole history)     │
   └────────┬────────┘                               │
            │ history += response.output             │
            ▼                                        │
   any function_call items?                          │
       │            │                                │
      no           yes                               │
       │            ▼                                │
       │    ┌───────────────────┐                    │
       │    │ run every tool,   │                    │
       │    │ add each result   │────────────────────┘
       │    └───────────────────┘
       ▼
   return response.output_text   ← the final answer
```

**The stop rule is "no tool requests", not "there is some text".**
A reply can hold a short text and a tool request together, for example "Let me check..." plus a `function_call`.
That is not the end. The loop must run the tool and go again.

### A real example that needs three rounds

To make the model need more than one round, we change the tools from section 2:

- **`list_teas()`**: returns the names of the teas we sell. It has no arguments.
- **`look_up_tea(tea)`**: the same as section 2, but **without the `enum`**.
  Now the model cannot read the tea names from the tool schema. It must call `list_teas` first.

The question is: "What's your cheapest tea that is in stock?"

| Round | Model call input (new items only) | Model replies with | Our code does |
|---|---|---|---|
| 1 | user question | `function_call list_teas {}` | runs `list_teas()` → `'["green", "black", "oolong"]'` |
| 2 | + the call, + its result | 3 × `function_call look_up_tea` (green, black, oolong) | runs all three, adds three results |
| 3 | + 3 calls, + 3 results | a message: "Black tea, £6.00. We have 30 in stock." | no tool requests → **stop**, return the text |

Three model calls. Section 2's code would have stopped after round 2's requests and returned an empty answer.

The real model may choose a different path. For example, it may ask for only some teas.
That is fine. The loop does not care how many rounds there are. **The model decides.**

### Many tools: pick the function by name

Section 2 had one tool, so the code called `look_up_tea` directly.
With two tools, the code must look at `item.name` and pick the right function.
The simplest way is a dict from name to function:

```python
TOOL_FUNCTIONS = {"list_teas": list_teas, "look_up_tea": look_up_tea}

function = TOOL_FUNCTIONS[item.name]          # "look_up_tea" → the look_up_tea function
result = function(**json.loads(item.arguments))
```

`**` turns the dict `{"tea": "black"}` into the call `look_up_tea(tea="black")`.
For `list_teas`, the arguments are `{}`, so it becomes `list_teas()`.

## In code

The whole agent. Compare it with section 2: the same pieces, but steps 3-5 are now inside `while True`.
This code has not been run yet. We build and test it through the spec.

```python
import json

from openai import OpenAI

from vanilla_agent.config import MODEL

INSTRUCTIONS = (
    "You are the support agent for Leaf & Kettle, a small made-up tea shop. "
    "Use the tools for tea names, prices and stock. Never guess them. Keep answers short."
)

# 1. The real functions.
TEAS = {
    "green": {"price": 8.50, "in_stock": 12},
    "black": {"price": 6.00, "in_stock": 30},
    "oolong": {"price": 12.00, "in_stock": 0},
}

def list_teas() -> str:
    return json.dumps(list(TEAS))            # '["green", "black", "oolong"]'

def look_up_tea(tea: str) -> str:
    return json.dumps(TEAS[tea])

TOOL_FUNCTIONS = {"list_teas": list_teas, "look_up_tea": look_up_tea}

# 2. The tool schemas (what the model reads).
TOOLS = [
    {
        "type": "function",
        "name": "list_teas",
        "description": "List the names of all teas sold by Leaf & Kettle.",
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        "strict": True,
    },
    {
        "type": "function",
        "name": "look_up_tea",
        "description": "Get the price (in GBP) and stock of one tea. Use a name from list_teas.",
        "parameters": {
            "type": "object",
            "properties": {"tea": {"type": "string"}},
            "required": ["tea"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]

def run_agent(client, question: str) -> str:
    history = [{"role": "user", "content": question}]

    while True:
        # 3. Call the model with everything so far.
        response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=history)
        history += response.output

        # 4. No tool requests? Then this is the final answer. Stop.
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text

        # 5. Run every tool the model asked for, then go round again.
        for call in calls:
            function = TOOL_FUNCTIONS[call.name]
            result = function(**json.loads(call.arguments))
            history.append({"type": "function_call_output", "call_id": call.call_id, "output": result})
```

Line by line, the new parts:

- **`while True:`** repeats steps 3-5 until a `return` ends it.
- **`calls = [...]`** collects only the tool requests from the reply.
- **`if not calls: return ...`** is the stop rule. It is the **only** way out of the loop.
- **`TOOL_FUNCTIONS[call.name]`** picks the function by its name.

Everything else is the same as section 2.

## Where this code is weak (on purpose)

This loop is a real agent, but it trusts the model and the tools completely:

- **It can loop forever.** If the model keeps asking for tools, `while True` never ends, and every round costs money.
- **A bad tool name or a bad argument crashes it.** Without the `enum`, the model could ask for
  `look_up_tea("jasmine")`. Then `TEAS["jasmine"]` raises `KeyError`, and the whole agent stops.
- **The history grows every round.** Each call sends all of it again, so each round costs more input tokens.

All three are **section 4: where the loop hurts**. There we add a step limit, and we turn tool errors
into a message the model can read and recover from.

## Connects to
- **Section 2 (one tool call):** the same call, the same `function_call` / `function_call_output` items.
  Only the `while` loop and the stop rule are new.
- **Section 4:** what breaks in this loop, and the guards it needs.
- **Section 5-6 (state machines):** the loop already has two states: "waiting for the model" and "running tools".
  The `if not calls` check is a transition. Section 6 adds a `step` field that changes the tools each round.
- **Section 7 (LangGraph):** this exact loop becomes a graph. The model call is a node, running tools is a node,
  and `if not calls` becomes a conditional edge.
- **Section 10 (`create_agent`):** LangChain builds this loop for you in one line.
  You will know exactly what it does, because you wrote it here.

## Try it yourself
No code. On paper or in a text file.

1. With the code above, how many model calls does each question make? Write what the model asks for in each round.
   - "Hi!"
   - "How much is green tea?"
   - "What's your cheapest tea that is in stock?"
2. Now add back the `enum` `["green", "black", "oolong"]` to `look_up_tea`. Which question needs fewer rounds now, and why?

Then build it: `/new-spec vanilla_agent agent loop`.

## Check yourself
1. What is the stop rule of the loop, in one line?
2. A reply holds a message "Let me check that..." and one `function_call`. Should the loop stop? Why?
3. Why do we need `TOOL_FUNCTIONS` now, when section 2 did not?
4. Name one way this loop can run forever, or crash.

<details><summary>Answers</summary>

1. Stop when the model's reply has **no** `function_call` items. Then return its text.
2. No. The model asked for a tool, so it is not done. Run the tool, add the result, and call the model again.
3. With two tools, the code must pick the function from `call.name`. With one tool, there was only one choice.
4. Forever: the model keeps asking for tools, and there is no step limit.
   Crash: the model asks for a tea that does not exist, and `TEAS[tea]` raises `KeyError`. Section 4 fixes both.

</details>

## Sources
- [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling):
  the `function_call` / `function_call_output` flow, and "assume there are several" calls per reply.
- Our own runs in spec `vanilla_agent/002-one-tool-call`: the real model asked for two tools in one reply,
  and it answered "Which teas do you sell?" from the `enum` with no tool call.
