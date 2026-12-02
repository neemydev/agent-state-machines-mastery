# Spec: loop guards

**Status:** Approved  <!-- Draft → Approved -->
**Date:** 2026-11-29
**Built from:** [intent.md](intent.md) (Approved)

> Stage 2 — DESIGN. What the agent must do and how it should behave.

## The big picture (diagram)

```text
main()                                    one history for the whole chat (same as spec 003)
  │
  ├─ you: question → history.append(user)
  │     answer, rounds = run_agent(client, history)
  │                         │
  │                         │  for rounds in 1..MAX_ROUNDS (5):         ← GUARD 1 (was: while True)
  │                         │     create(...) → history += response.output
  │                         │     no function_call items? → return (text, rounds)
  │                         │     for each call:
  │                         │        result = run_tool(call)             ← GUARD 2: never raises
  │                         │        history.append(function_call_output)
  │                         │
  │                         │  loop ran out:
  │                         │     history.append(assistant: LIMIT_MESSAGE)
  │                         ▼     return (LIMIT_MESSAGE, MAX_ROUNDS)
  │     print "answer (N rounds): ..."  or  "answer (5 rounds, limit reached): ..."
  └─ you: next question                  ← the chat continues, the history is kept

run_tool(call):
   try:    TOOL_FUNCTIONS[call.name](**json.loads(call.arguments))
   except: '{"error": "<tool name> failed: <error type>"}'          ← short and safe

look_up_tea(tea):
   tea not in TEAS → '{"error": "We do not sell jasmine. Call list_teas for the names."}'   ← expected error

check_delivery(postcode):
   always raises ConnectionError   ← broken on purpose, so you can see GUARD 2 work for real
```

Everything lives in **one new file**: `projects/vanilla_agent/src/vanilla_agent/guarded_agent.py`.
Spec 003's `agent_loop.py` does not change.

## Sample run

Illustration only. The real model may take a different path and use different words.

```text
$ uv run python -m vanilla_agent.guarded_agent
Leaf & Kettle agent (with guards). Type /quit to leave.
you: Can you deliver to LS1?
--- round 1 ---
model asks:  check_delivery {"postcode":"LS1"}
tool result: {"error": "check_delivery failed: ConnectionError"}
--- round 2 ---
answer (2 rounds): Sorry, I can't check delivery right now. Please try again later.
you: How much is jasmine tea?
--- round 1 ---
model asks:  list_teas {}
tool result: ["green", "black", "oolong"]
--- round 2 ---
answer (2 rounds): We don't sell jasmine tea. We have green, black and oolong.
you: /quit
```

When the round limit is hit (only seen in tests; a normal question takes 1-3 rounds):

```text
--- round 5 ---
model asks:  list_teas {}
tool result: ["green", "black", "oolong"]
answer (5 rounds, limit reached): Sorry, I could not finish that. Please try a simpler question.
you:
```

## States and transitions
None yet. State machines start in section 5.

## Must do

**Guard 1: the round limit**
- [ ] `MAX_ROUNDS = 5`. The loop is `for rounds in range(1, MAX_ROUNDS + 1)`, not `while True`.
- [ ] An answer before the limit returns as before: `(text, rounds)`.
- [ ] When all 5 rounds are used with no answer: append `{"role": "assistant", "content": LIMIT_MESSAGE}` to the history,
      and return `(LIMIT_MESSAGE, MAX_ROUNDS)`. **No 6th model call.**
- [ ] `LIMIT_MESSAGE = "Sorry, I could not finish that. Please try a simpler question."`
- [ ] `main` prints `answer (5 rounds, limit reached): ...` when the answer is `LIMIT_MESSAGE`. The chat continues.

**Guard 2: tool errors become results**
- [ ] **Expected error:** `look_up_tea(tea)` checks `tea not in TEAS` first and returns
      `'{"error": "We do not sell <tea>. Call list_teas for the names."}'`. It never raises `KeyError`.
- [ ] **Safety net:** `run_tool(call)` runs the tool inside `try/except Exception`. On any error it returns
      `'{"error": "<tool name> failed: <error type name>"}'`. It never raises.
      This catches a made-up tool name (`KeyError`), wrong arguments (`TypeError`) and a failing tool.
- [ ] **Short and safe:** the error text sent to the model has the tool name and the error **type** only,
      never the error's own message.
- [ ] The error result is a normal `function_call_output` with the same `call_id`. The loop goes on to the next round.

**The tools**
- [ ] `list_teas` and `look_up_tea` as in spec 003 (strict, no `enum`), plus the expected-error check.
- [ ] **New:** `check_delivery(postcode)` always raises `ConnectionError("delivery service is down")`, on purpose.
      A strict schema with one argument `postcode` (a string). Its description says it checks whether we deliver to a UK postcode.
- [ ] The instructions mention delivery, and tell the model to tell the user plainly when a tool fails.

**The chat:** the same as spec 003 (`main(input_fn=input, client=None)`, one history, `/quit`), with the new welcome line.
Run it with `uv run python -m vanilla_agent.guarded_agent`.

**The code stays short and plain:** about 130 lines, readable top to bottom.

**Tests** (fake client, $0, the same result every time)
- [ ] Round limit: a fake model that asks for a tool 5 times → 5 model calls, no 6th, returns `(LIMIT_MESSAGE, 5)`,
      and the history ends with the assistant `LIMIT_MESSAGE`.
- [ ] Before the limit: a normal 2-round run returns the model's text and `rounds == 2`.
- [ ] The chat continues after the limit: in `main`, question 1 hits the limit, question 2 still runs,
      and its first call holds everything from question 1, including the `LIMIT_MESSAGE`. The output shows `limit reached`.
- [ ] Expected error: `look_up_tea("jasmine")` returns an error string that mentions `list_teas`. No `KeyError`.
- [ ] Safety net, made-up tool: `look_up_coffee` → `{"error": "look_up_coffee failed: KeyError"}`, and the loop continues.
- [ ] Safety net, wrong arguments: `look_up_tea` with `{"name": "green"}` → `{"error": "look_up_tea failed: TypeError"}`.
- [ ] `check_delivery` → `{"error": "check_delivery failed: ConnectionError"}`, and "delivery service is down" is **not**
      in the text the model gets.
- [ ] No drift: the tool names in `TOOLS` are exactly the names in `TOOL_FUNCTIONS`.
- [ ] Real API (skipped without `OPENAI_API_KEY`): "Can you deliver to LS1?" does not crash. The history holds a
      `function_call_output` with an error, and the answer is not empty.

## Nice to have
- None. Kept small on purpose.

## Not in this version (out of scope)
- **The growing history.** Frameworks have this ready-made (LangChain's `SummarizationMiddleware`).
- **API errors** (no internet, wrong key, rate limits). They still crash the chat.
- **Retrying a failed tool.** The model decides whether to try again.
- Building tool schemas from the functions. That is what LangChain's `@tool` does, in Part D.
- A shared module for code that `agent_loop.py` and `guarded_agent.py` repeat. Kept apart so you can compare them.
- Streaming and live status messages. Side task, after this section.

## Parts we will use
| Part | Choice | Why |
|---|---|---|
| Model provider | OpenAI `gpt-6-luna`, Responses API | Same as specs 001-003. |
| Library | `openai`, `python-dotenv` | "By hand first". |
| Tools | `list_teas()`, `look_up_tea(tea)`, `check_delivery(postcode)` on made-up data | The third tool is broken on purpose, so the safety net can be seen for real. |
| State | one `history` list, owned by `main()` | Same as spec 003. Guard 1 keeps it valid by adding the `LIMIT_MESSAGE`. |
| Model in tests | the fake client, `make_response`, `make_tool_calls` | No new fixtures needed. |

## What the docs say
- **Installed SDK (`openai` 3.57.0):** a `function_call_output` input item has `call_id` and `output`
  (a string or a list of content). It has **no "error" field**. So an error is just text in `output`, which is what we send.
- **Checked by a real call (2026-11-29):** a history that ends with a `function_call_output`, then an assistant message,
  then a user message, is accepted. The model remembered the assistant message ("I said: Sorry, I could not finish that...").
- [LangChain built-in middleware: Tool error](https://docs.langchain.com/oss/python/langchain/middleware/built-in#tool-error):
  turns tool exceptions into error messages the model can see. "Prefer returning content that names the exception type
  over the raw exception message, which may carry sensitive or internal detail." We follow the same rule by hand.
- [LangGraph: recursion limit](https://docs.langchain.com/oss/python/langgraph/graph-api#recursion-limit):
  the framework version of `MAX_ROUNDS`. Its Python default is 10,007 steps (since 1.1.4), so you set your own.
- [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling):
  the `function_call` / `function_call_output` flow, the same as specs 002 and 003.

## Concerns
1. **The round limit cannot be seen in a real run.** A normal question takes 1-3 rounds. Only the fake-client test proves it.
2. **The real model may not call `check_delivery`.** It may say "I can't check delivery" without trying. The instructions
   tell it to use the tool. If the real test fails this way, it is a finding about the prompt, not a code bug.
3. **The safety net also hides your own bugs.** A typo in a tool becomes `{"error": "... failed: NameError"}` instead of a crash.
   The tests are what catch those. This is why the error type is printed on screen too, in `tool result:`.
4. **About 60 lines repeat `agent_loop.py`.** This is on purpose, so you can compare the files side by side.
