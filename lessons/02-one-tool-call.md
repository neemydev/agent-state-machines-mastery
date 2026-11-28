# 02 — One tool call

**Section:** 2 of 15 · **Project:** vanilla_agent · **Date:** 2026-11-27

**Provider:** OpenAI, model `gpt-6-luna`, Responses API.

## In one sentence
You give the model a list of tools it may use. Instead of answering, it can reply with a request:
"please run `look_up_tea` with `{"tea": "oolong"}`". **Your code runs the function**, sends the result back,
and the model then writes the answer.

## Why it matters
Without tools, the model can only use what it learned in training. It does not know your shop's
prices or stock. If you ask "How much is your oolong?", it either says "I can't check that" or,
worse, **makes up a price**.

A tool lets the model ask your code for real data. This is the first time the model **decides
to do something** instead of only talking. That decision is the start of an agent.

**The model never runs anything.** It only writes a request. Your code chooses to run it.
That is also the safety point: nothing happens unless your code does it.

## How it works

### The tool has two parts

| Part | Who reads it | Example |
|---|---|---|
| **The function** | Your Python code runs it. | `def look_up_tea(tea): ...` |
| **The tool description** (a JSON schema) | The model reads it, to decide when and how to ask. | name `look_up_tea`, "Get the price and stock of one tea", one argument `tea` |

The model never sees your Python code. It only sees the description.
So **the description decides whether the model uses the tool well.**

### One tool call = two model calls

You ask: "How much is your oolong?"

```text
history (input)                                     model replies with

CALL 1
  [0] user: "How much is your oolong?"        →     function_call
                                                      name="look_up_tea"
                                                      arguments='{"tea": "oolong"}'   ← a JSON STRING
                                                      call_id="call_abc"              ← a label for this request
                                                    (no text answer yet)

YOUR CODE (no model involved)
  - add the reply's output items to the history
  - json.loads(arguments) → {"tea": "oolong"}
  - run look_up_tea("oolong") → '{"price": 12.0, "in_stock": 0}'
  - add a function_call_output item with the SAME call_id

CALL 2
  [0] user: "How much is your oolong?"
  [1] function_call  look_up_tea {"tea": "oolong"}   call_id="call_abc"
  [2] function_call_output  call_id="call_abc"  output='{"price": 12.0, "in_stock": 0}'
                                              →     message: "Our oolong is £12.00, but it is
                                                     out of stock right now."
```

Four things to notice:

1. **How do you know the model wants a tool?** Look for an item with `type == "function_call"`
   in `response.output`. There is no separate "stop reason". `status` is still `"completed"`.
2. **`arguments` is a JSON string, not a dict.** You must turn it into a dict with `json.loads(...)`.
3. **`call_id` links the request to its result.** Your `function_call_output` item must carry the same `call_id`.
4. **You must add the model's `function_call` item to the history before the result.**
   Otherwise the model gets a result for a request it cannot see.
   OpenAI's guide also says reasoning items that come with tool calls "must also be passed back".
   This is why section 1 appended **all** of `response.output`.

### The result is a string

The `output` you send back "should typically be a string" (OpenAI guide). The format is up to you.
We use JSON text, for example `'{"price": 12.0, "in_stock": 0}'`, because it is clear for the model to read.

### Strict mode

With `"strict": True`, the API makes sure the model's `arguments` always match your schema.
OpenAI recommends always turning it on. It needs two things in the schema:

- `"additionalProperties": False`
- every property listed in `"required"`

### Small facts worth knowing
- **The model may ask for several tools in one reply.** OpenAI says to assume there can be several.
  So we loop over all output items, not only the first.
- **`tool_choice`** controls whether the model may use tools. The default is `"auto"`: the model decides.
- **Tool descriptions cost money.** They are sent on every call and billed as input tokens.
- **Use an `enum`** when an argument has a fixed set of values, such as `["green", "black", "oolong"]`.
  Then the model cannot ask for a tea that does not exist.

## In code

One question, one tool call. About 40 lines. The code has not been run yet. We build and test it through the spec.

```python
import json

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()

# --- 1. The real function. Only OUR code runs it. -----------------------------
TEAS = {
    "green":  {"price": 8.50,  "in_stock": 12},
    "black":  {"price": 6.00,  "in_stock": 30},
    "oolong": {"price": 12.00, "in_stock": 0},
}

def look_up_tea(tea):
    return json.dumps(TEAS[tea])          # the result goes back as a string

# --- 2. The description. The model reads THIS, never the function. -----------
tools = [{
    "type": "function",
    "name": "look_up_tea",
    "description": "Get the price (in GBP) and stock of one tea sold by Leaf & Kettle.",
    "parameters": {
        "type": "object",
        "properties": {"tea": {"type": "string", "enum": ["green", "black", "oolong"]}},
        "required": ["tea"],
        "additionalProperties": False,
    },
    "strict": True,
}]

history = [{"role": "user", "content": "How much is your oolong?"}]

# --- 3. Call 1: the model may ask for a tool. ---------------------------------
response = client.responses.create(model="gpt-6-luna", tools=tools, input=history)
history += response.output                # keep the function_call (and any reasoning)

# --- 4. Run every tool the model asked for. -----------------------------------
for item in response.output:
    if item.type == "function_call":
        args = json.loads(item.arguments)          # '{"tea": "oolong"}' → {"tea": "oolong"}
        result = look_up_tea(args["tea"])
        history.append({
            "type": "function_call_output",
            "call_id": item.call_id,               # the SAME label as the request
            "output": result,
        })

# --- 5. Call 2: the model reads the result and answers. -----------------------
response = client.responses.create(model="gpt-6-luna", tools=tools, input=history)
print(response.output_text)
```

Read it as five steps. Steps 3 and 5 are the same `create(...)` call you know from section 1.
The only new parts are `tools=`, step 4, and the `function_call_output` item.

## Where this code is weak (on purpose)

- **Call 2 might ask for another tool.** For example: "How much is oolong, and is green in stock?"
  The model may ask for green only after it has seen the oolong result. Our code does not check.
  It prints `output_text`, which would then be empty. **We make exactly one round of tool calls.**
- **If the model needs no tool** (for example, "Hi!"), call 1 already holds the answer.
  Step 4 does nothing, and call 2 is a wasted call.

Both problems have the same fix: keep calling the model **until it stops asking for tools**.
That `while` loop is section 3, and it turns this code into an agent.

## Connects to
- **Section 1 (one model call):** the same call, the same history list.
  Now you see why we append **all** output items: the `function_call` item must go back.
- **Section 3 (the agent loop):** steps 3-5 go inside a `while` loop. The model decides when to stop.
- **Section 6 (state machine):** a `step` field decides **which tools** the model gets in each step.
  For example, the "file a complaint" tool only after the customer gave an order number.

## Try it yourself
No code. On paper or in a text file.

Call 1 for "Is green tea in stock, and how much is black?" returns these two items:

```text
function_call  name="look_up_tea"  arguments='{"tea": "green"}'  call_id="call_1"
function_call  name="look_up_tea"  arguments='{"tea": "black"}'  call_id="call_2"
```

1. Write the full `history` list for call 2 (user message, both calls, both results).
   Use the `TEAS` data above for the results.
2. What goes wrong if you swap the two `call_id` values in your results?

## Check yourself
1. Who runs `look_up_tea`: the model or your code?
2. What type is `item.arguments`, and what must you do before you can use it?
3. Why must the `function_call` item go into the history before the `function_call_output`?
4. Call 2 replies with another `function_call` instead of text. What does our code print, and why?

<details><summary>Answers</summary>

1. Your code. The model only writes a request (`function_call`). It cannot run anything.
2. A JSON **string**, such as `'{"tea": "oolong"}'`. Turn it into a dict with `json.loads(...)`.
3. The model sees only the history. A result with no matching request makes no sense to it.
   The `call_id` in the result must point to a request that is in the history.
4. Nothing useful, probably an empty line. `output_text` only holds message text, and there is none.
   Our code makes one round of tool calls and never checks again. Section 3's loop fixes this.

</details>

## Sources
- [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling):
  the tool shape, `function_call` / `function_call_output`, `call_id`, strict mode,
  "assume there are several" calls, passing reasoning items back, the result as a string.
- The installed SDK's types (`openai` 3.57.0): `ResponseFunctionToolCall` has `name`, `arguments` (`str`),
  `call_id`, `type="function_call"`. `FunctionCallOutput` has `type="function_call_output"`, `call_id`, `output`.
