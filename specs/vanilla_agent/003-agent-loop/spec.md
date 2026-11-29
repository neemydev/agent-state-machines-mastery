# Spec: agent loop

**Status:** Approved  <!-- Draft → Approved -->
**Date:** 2026-11-28
**Built from:** [intent.md](intent.md) (Approved)

> Stage 2 — DESIGN. What the agent must do and how it should behave.

## The big picture (diagram)

```text
main()                                   one history list for the WHOLE chat
  │
  ├─ you: "What's your cheapest tea that is in stock?"
  │     history.append(user message)
  │     answer, rounds = run_agent(client, history)
  │                         │
  │                         │  while True:
  │                         │     round += 1, print "--- round N ---"
  │                         │     response = create(model, instructions, tools=TOOLS, input=history)
  │                         │     history += response.output
  │                         │     calls = the function_call items
  │                         │     no calls?  → return (response.output_text, round)     ← the ONLY way out
  │                         │     for each call:
  │                         │        function = TOOL_FUNCTIONS[call.name]
  │                         │        result   = function(**json.loads(call.arguments))
  │                         │        print "model asks" / "tool result"
  │                         │        history.append(function_call_output, same call_id)
  │                         ▼
  │     print "answer (3 rounds): ..."
  │
  ├─ you: "And how much is green?"       ← the same history, so the model remembers
  │     ...
  └─ you: /quit                          ← stop, no model call
```

Everything lives in **one file**: `projects/vanilla_agent/src/vanilla_agent/agent_loop.py`.

## Sample run

Illustration only. The real model may take a different path and use different words.

```text
$ uv run python -m vanilla_agent.agent_loop
Leaf & Kettle agent. Type /quit to leave.
you: What's your cheapest tea that is in stock?
--- round 1 ---
model asks:  list_teas {}
tool result: ["green", "black", "oolong"]
--- round 2 ---
model asks:  look_up_tea {"tea": "green"}
tool result: {"price": 8.5, "in_stock": 12}
model asks:  look_up_tea {"tea": "black"}
tool result: {"price": 6.0, "in_stock": 30}
model asks:  look_up_tea {"tea": "oolong"}
tool result: {"price": 12.0, "in_stock": 0}
--- round 3 ---
answer (3 rounds): Black tea, at £6.00. We have 30 in stock.
you: Hi!
--- round 1 ---
answer (1 rounds): Hello! How can I help with your tea today?
you: /quit
```

## States and transitions
None yet. State machines start in section 5.
(The loop already has two hidden states, "call the model" and "run the tools". Lesson 03 points this out.)

## Must do

**The tools**
- [ ] `list_teas()` returns a JSON string of the tea names: `'["green", "black", "oolong"]'`.
- [ ] `look_up_tea(tea)` returns a JSON string with `price` and `in_stock`, the same catalog as spec 002:
      green £8.50 (12), black £6.00 (30), oolong £12.00 (0).
- [ ] `TOOL_FUNCTIONS` is a dict from tool name to function.
- [ ] `TOOLS` has two strict schemas. `list_teas` has no arguments. `look_up_tea` has one argument `tea`,
      a plain string with **no `enum`**, so the model must call `list_teas` to learn the names.
- [ ] The instructions tell the model to use the tools for names, prices and stock, and never to guess them.

**The loop: `run_agent(client, history) -> (answer, rounds)`**
- [ ] Each round: print `--- round N ---`, call the model with the whole history and `TOOLS`,
      then add **all** of `response.output` to the history.
- [ ] **Stop rule:** if the reply has no `function_call` items, return `(response.output_text, rounds)`.
      A reply with some text **and** a `function_call` is not the end. The loop keeps going.
- [ ] Otherwise, for every `function_call`: pick the function with `TOOL_FUNCTIONS[call.name]`,
      run it with `**json.loads(call.arguments)`, print `model asks:` and `tool result:`,
      and append a `function_call_output` with the same `call_id`.
- [ ] `run_agent` changes the history list it is given (it appends to it). That is how the chat remembers.

**The chat: `main(input_fn=input, client=None)`**
- [ ] Prints a short welcome line, then asks `you: ` in a loop.
- [ ] `/quit` stops the chat with no model call.
- [ ] Each question is appended to **one** history list, kept for the whole chat.
- [ ] Prints `answer (N rounds): <text>`.
- [ ] With no `client` given, it loads `.env` and makes `OpenAI()`. Tests pass a fake client and a fake `input_fn`.
- [ ] Run it with `uv run python -m vanilla_agent.agent_loop`.

**The code stays short and plain:** about 90 lines, readable top to bottom.

**Tests** (fake client, $0, the same result every time)
- [ ] Three rounds: `list_teas` → two `look_up_tea` calls in one reply → a message.
      The model is called 3 times, `rounds == 3`, and call 3's input holds every request and result.
- [ ] No tool needed: the model is called **once**, and `rounds == 1`. (Spec 002 wasted a second call here.)
- [ ] Stop rule: a reply with text **and** a `function_call` does not stop the loop.
- [ ] `TOOLS` is sent on every call.
- [ ] Memory: in a chat with two questions, the second question's first call starts with
      everything from the first question (its rounds and its answer).
- [ ] `/quit` makes no model call.
- [ ] `list_teas()` returns a string that parses to `["green", "black", "oolong"]`.
- [ ] Weak spot, kept on purpose: a request for `look_up_tea {"tea": "jasmine"}` raises `KeyError`.
      This test shows the crash that section 4 fixes.
- [ ] Real API (skipped without `OPENAI_API_KEY`): "What's your cheapest tea that is in stock?"
      gives an answer that mentions black tea, in 2 or more rounds.

## Nice to have
- None. Kept small on purpose.

## Not in this version (out of scope)
- **A step limit.** The loop can run forever. Section 4.
- **Tool errors as messages.** An unknown tea name crashes the chat, and the history is lost. Section 4.
- **API errors** (no internet, wrong key). They crash the chat. Spec 001 handled these; this file stays small.
- `/history` and other commands from spec 001.
- Using the `phase` field (see "What the docs say").
- Streaming and live status messages. Side task, after this section.
- The Windows `£` → `�` issue when output is piped. It looks right in a normal terminal.

## Parts we will use
| Part | Choice | Why |
|---|---|---|
| Model provider | OpenAI `gpt-6-luna`, Responses API | Same as specs 001 and 002. |
| Library | `openai`, `python-dotenv` | "By hand first". |
| Tools | `list_teas()`, `look_up_tea(tea)` on a made-up dict | Two tools, so the model needs more than one round, and the code needs dispatch by name. |
| State | one `history` list, owned by `main()`, passed to `run_agent()` | Memory across questions (spec 001) plus tool rounds (spec 002) in one list. |
| Model in tests | the fake client, plus `make_tool_calls` from spec 002 | Real SDK objects, so the fake cannot drift from the API. |

## What the docs say
- [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling):
  - The tool flow: `input += response.output`, run each `function_call`, append `function_call_output` with the same `call_id`.
  - A reply "may contain zero, one, or multiple calls". So we run all of them each round.
  - Reasoning items that come with tool calls must be passed back. We append all of `response.output`, so they are.
  - Strict mode needs `additionalProperties: false` and every property in `required`.
- **Checked by a real call (2026-11-28):** a strict tool with `"properties": {}` and `"required": []` is accepted.
  The model called `list_teas` with `arguments='{}'`.
- **Installed SDK (`openai` 3.57.0):** an output `message` has an optional field `phase`, either `"commentary"` or
  `"final_answer"`. We do not use it. The stop rule "no `function_call` items" works without it.
- Spec 002's real runs: the model sends parallel tool calls, and it skipped the tool when the `enum` gave it the answer.
  This is why `look_up_tea` has no `enum` here.

## Concerns
1. **The real model may skip `list_teas`** and guess the names "green", "black", "oolong". With no `enum`, it may still
   guess right. Then the run takes 2 rounds, not 3. The real test only asks for 2 or more rounds, so it still passes.
   If the model guesses a wrong name (for example "Green" or "jasmine"), the chat crashes. That crash is on purpose.
2. **One test needs a new fixture shape:** a reply with a message **and** a `function_call`. The plan will add an
   optional `text=` argument to `make_tool_calls` in `conftest.py`. Spec 002's tests are not affected.
3. **Cost:** the real test makes 2-4 model calls, a fraction of a cent. The history grows every round,
   so each call costs more input tokens than the one before.
