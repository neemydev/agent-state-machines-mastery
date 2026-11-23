# 01 — One model call

**Section:** 1 of 15 · **Project:** vanilla_agent · **Date:** 2026-11-23

**Provider:** OpenAI, model `gpt-6-luna` (GPT-6 Luna), through the **Responses API**.

## In one sentence
You send the model a list of messages, and it sends back one reply.
It remembers nothing between calls, so your code keeps the history and sends all of it every time.

## Why it matters
Every agent in this course is built from this one call. Tools, the loop and the state machine
only change **what you put in the call** and **what you do with the reply**.

If you get this wrong, three things break:

- **The model "forgets".** If you send only the newest user message, the model has no idea what was said before.
- **You read the wrong part of the reply.** The reply is a list of items, not one string.
  Code that reads only the first item may get the model's reasoning item instead of its answer.
- **You miss a cut-off reply.** If the model hits its token limit, the reply stops early.
  Only the reply's `status` tells you this happened.

## Which OpenAI API, and why

OpenAI has two APIs for this call:

| API | Call | Status |
|---|---|---|
| **Responses** | `client.responses.create(...)` | OpenAI recommends it for all new projects. |
| Chat Completions | `client.chat.completions.create(...)` | Older. Still supported. |

**We use Responses.** The main reason: the GPT-6 Luna model page says Chat Completions supports
function calling (tools) with Luna **only** when reasoning is turned off (`reasoning_effort="none"`).
We need tools from section 2 on. With Responses we can use tools and reasoning together.

## How it works

### What goes in

| Part | What it is | Example |
|---|---|---|
| `model` | Which model answers. | `"gpt-6-luna"` |
| `instructions` | Standing instructions for the model. Not part of the chat. | `"You are a support agent for a tea shop."` |
| `input` | The chat so far, oldest first. Each message has a `role` and `content`. | `[{"role": "user", "content": "Do you sell green tea?"}]` |
| `max_output_tokens` | The most the model may write in this reply, **including its hidden reasoning**. A limit, not a target. | `4000` |

The two roles we use in `input`:

- `user` — what the person (or later, your code) says.
- `assistant` — what the model said before.

### What comes out

A `Response` object. The important parts:

```text
Response
├── model:   "gpt-6-luna"
├── output:  [ ...items... ]                ← the reply, as a list
│              1. reasoning item            ← the model's hidden working-out
│              2. message item (role="assistant")
│                   content: [ {type: "output_text", text: "Yes! We have three green teas..."} ]
├── output_text: "Yes! We have three green teas..."   ← SDK helper: all the text joined
├── status:  "completed"                    ← or "incomplete" if it was cut off
└── usage:   input_tokens, output_tokens    ← what you pay for
```

- **`output`** is a list of items. Each item has a `type`.
  GPT-6 Luna is a reasoning model, so a `"reasoning"` item often comes first.
  The answer is in the `"message"` item.
- **`output_text`** is a shortcut from the SDK. It joins all the answer text for you.
  Use it when you only want the text.
- **`status`** says how the reply ended:
  - `"completed"` — it finished normally.
  - `"incomplete"` — it stopped early. `incomplete_details.reason` says why.
    `"max_output_tokens"` means it hit your limit.
- **`usage`** counts tokens (small pieces of text, roughly 3-4 characters each).
  You pay per token. `usage.output_tokens_details.reasoning_tokens` shows how many
  output tokens went on hidden reasoning. You pay for those too.

### Memory: the model has none

The model does not remember your chat. Each call starts from zero.
So "memory" is a Python list that your code grows and sends again.

Here is a two-turn chat. Look at what is sent on call 2:

```text
Call 1 sends:                         Model replies:
  user: "My name is Sam."         →     assistant: "Nice to meet you, Sam!"

Your code appends the reply, then the next user message.

Call 2 sends:                         Model replies:
  user: "My name is Sam."
  assistant: "Nice to meet you, Sam!"
  user: "What is my name?"        →     assistant: "Your name is Sam."
```

If call 2 sent only `"What is my name?"`, the model would answer "I don't know".
Nothing went wrong on the model's side. It was never told.

**One cost to notice:** you resend the whole list every call.
So `usage.input_tokens` grows every turn, even if each new message is short.

**A shortcut we will not use yet:** OpenAI can keep the history for you
(`previous_response_id`). We keep it ourselves on purpose. You need to see the list to understand
the agent loop. The checkpointer in section 13 is the proper way to save history.

## In code

This uses the official OpenAI Python SDK (`openai`). The code is not run yet.
We build it and test it through spec 001.

### One call

```python
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()        # 1. Reads .env and puts OPENAI_API_KEY into the environment.
client = OpenAI()    # 2. The client finds OPENAI_API_KEY in the environment by itself.

response = client.responses.create(   # 3. One model call. This is one HTTP request.
    model="gpt-6-luna",               #    Which model answers.
    instructions="You are a friendly support agent for a made-up tea shop.",
    input=[
        {"role": "user", "content": "Hi! Do you sell green tea?"},
    ],
    max_output_tokens=4000,           #    Limit for this reply, hidden reasoning included.
)

print(response.output_text)           # 4. The answer text, joined by the SDK.

print(response.status)                # 5. "completed" means it finished normally.
print(response.usage.input_tokens, response.usage.output_tokens)   # 6. What this call cost, in tokens.
```

### Two calls, with history

```python
history = [{"role": "user", "content": "My name is Sam."}]

r1 = client.responses.create(model="gpt-6-luna", input=history)

history += r1.output                                        # keep ALL output items, not only the text
history += [{"role": "user", "content": "What is my name?"}]

r2 = client.responses.create(model="gpt-6-luna", input=history)
print(r2.output_text)    # "Your name is Sam."
```

Why append `r1.output` (all the items) and not only `r1.output_text`?
OpenAI's docs say to pass reasoning items back in the next request. They help the model
keep its line of thought. In section 2 the output will also hold tool calls, and those
**must** go back too.

### One thing to know: OpenAI stores responses by default

`store` is `true` unless you set it to `false`. That means OpenAI keeps each response on its side.
This is fine for learning. If you ever set `store=False`, passing reasoning items back needs
one more setting (`include=["reasoning.encrypted_content"]`). We will not need it now.

## Checked in spec 001

All field names in this lesson were confirmed in spec 001, in two ways:

- **From the SDK's own types** (`openai` 3.57.0):
  - `status` is one of `completed`, `failed`, `in_progress`, `cancelled`, `queued`, `incomplete`.
  - `incomplete_details.reason` is one of `max_output_tokens`, `max_messages`, `content_filter`, `steered`.
  - `usage` has `input_tokens`, `output_tokens`, `output_tokens_details.reasoning_tokens` and `total_tokens`.
- **From real calls to `gpt-6-luna`.** A two-turn test chat remembered the name "Sam" through the history list.

What the real run taught us:

- **A reasoning item is not always there.** At effort `low`, for easy questions, the model often
  does not reason at all (`reasoning_tokens = 0`), and `output` holds only the `message` item.
  This is why we read `output_text`, or look for `type == "message"`, and never use a fixed position.
- **Models use emoji.** The first real reply had a tea emoji, and printing it crashed the chat
  on a Windows pipe (old `cp1252` encoding). The chat now writes UTF-8.

## Connects to
- **Before:** nothing. This is layer 0, the base of everything.
- **Next, section 2 (one tool call):** we add a `tools=` list to this same call.
  The model can then return a `"function_call"` item instead of an answer.
- **Section 3 (the agent loop):** we put this call inside a `while` loop.
- **Section 6 (state machine):** a `step` field decides what goes into `instructions` and `tools` for each call.
  The call itself stays the same.

## Try it yourself
No code yet. Do this on paper or in a text file.

1. Write out the full `input` list that is sent on **call 3** of this chat.
   Write the model's replies as simple `{"role": "assistant", "content": "..."}` messages.
   - user: "Hi, I'm Priya."
   - model: "Hi Priya! How can I help?"
   - user: "Do you sell oolong?"
   - model: "Yes, we have two oolongs."
   - user: "What was my name again?"
2. Now remove the model's first reply from your list. Will the model still know the name? Why?

## Check yourself
1. You send "My name is Sam." in one call. In a new call you send only "What is my name?".
   What does the model answer, and why?
2. Why is `response.output[0]` a bad way to get the answer from GPT-6 Luna?
3. Your reply is cut short. Which two fields tell you why, and what values will they have?

<details><summary>Answers</summary>

1. It does not know. The model keeps no memory between calls.
   The second call did not include the first message, so the model never saw the name.
2. `output` is a list of items. For a reasoning model the first item is often a `"reasoning"` item,
   not the answer. Use `response.output_text`, or find the item with `type == "message"`.
3. `status` will be `"incomplete"`, and `incomplete_details.reason` will be `"max_output_tokens"`.
   The model hit your `max_output_tokens` limit. Hidden reasoning counts toward that limit,
   so raise the limit, or lower the reasoning effort.

</details>

## Sources
- [GPT-6 Luna model page](https://developers.openai.com/api/docs/models/gpt-6-luna)
- [Responses vs Chat Completions](https://developers.openai.com/api/docs/guides/responses-vs-chat-completions)
- [Migrate to the Responses API](https://developers.openai.com/api/docs/guides/migrate-to-responses)
- [Responses API reference: create](https://developers.openai.com/api/reference/resources/responses/methods/create)
