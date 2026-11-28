# Spec: one tool call

**Status:** Approved  <!-- Draft → Approved -->
**Date:** 2026-11-27
**Built from:** [intent.md](intent.md) (must be Approved first)

> Stage 2 — DESIGN. What the agent must do and how it should behave.

## The big picture (diagram)

```text
ask(client, "How much is your oolong?")
   │
   │  history = [user question]
   ▼
 CALL 1  client.responses.create(model, instructions, tools=TOOLS, input=history)
   │     reply: [reasoning?, function_call look_up_tea '{"tea": "oolong"}' call_id=call_1]
   │     history += reply.output
   ▼
 OUR CODE  for each function_call item:
   │         args   = json.loads(item.arguments)
   │         result = look_up_tea(**args)               → '{"price": 12.0, "in_stock": 0}'
   │         history.append(function_call_output, call_id=call_1, output=result)
   ▼
 CALL 2  client.responses.create(..., tools=TOOLS, input=history)
   │     reply: message "Our oolong is £12.00, but it is out of stock."
   ▼
 return reply.output_text
```

Everything lives in **one file**: `projects/vanilla_agent/src/vanilla_agent/one_tool_call.py`.

## Sample run

Illustration only. Real wording will differ.

```text
$ uv run python -m vanilla_agent.one_tool_call "How much is your oolong?"
model asks:  look_up_tea {"tea":"oolong"}
tool result: {"price": 12.0, "in_stock": 0}
answer:      Our oolong is £12.00 per pack, but it is out of stock right now.
```

## States and transitions
None yet. State machines start in section 5.

## Must do
- [ ] `uv run python -m vanilla_agent.one_tool_call "<question>"` prints each tool request, each tool result,
      and the final answer. With no question, it uses "How much is your oolong?".
- [ ] **The function:** `look_up_tea(tea)` returns a JSON string with `price` and `in_stock`, from a made-up catalog:
      green £8.50 (12 in stock), black £6.00 (30), oolong £12.00 (0).
- [ ] **The tool description:** name `look_up_tea`, a clear description, one argument `tea`
      with `enum` `["green", "black", "oolong"]`, `"strict": True`, `"additionalProperties": False`.
- [ ] **Call 1** sends the question with `tools`. Then **all** of `response.output` is added to the history.
- [ ] **For every `function_call` item** (there may be several): parse `arguments` with `json.loads`, run the function,
      and append `{"type": "function_call_output", "call_id": <same call_id>, "output": <result string>}`.
- [ ] **Call 2** sends the whole history, with the same `tools`, and returns `output_text`.
- [ ] The file has its own short shop instructions, which tell the model to use the tool for prices and stock.
      (001's `SHOP_INSTRUCTIONS` says "you have no tools yet", so it cannot be reused.)
- [ ] The code stays short and plain: about 60 lines, readable top to bottom.

**Tests** (fake client, $0, the same result every time)
- [ ] One tool call: call 2's input is `[question, *call-1 output, function_call_output]`,
      the `call_id` matches, and `output` is the function's JSON string.
- [ ] Two tool calls in one reply: both get a `function_call_output`, each with its own `call_id`.
- [ ] `tools` is sent on both calls.
- [ ] No tool needed: call 2 still works and its answer is returned. There is no `function_call_output` in the history.
- [ ] `look_up_tea("green")` returns a string, and the string parses to the catalog values.
- [ ] Real API (skipped without `OPENAI_API_KEY`): "How much is your oolong?" gives an answer that contains "12".
      The model cannot know that price without calling the tool.

## Nice to have
- None. Kept small on purpose.

## Not in this version (out of scope)
- A second round of tool calls. If call 2 asks for another tool, we do not run it. **This is the weakness section 3 fixes.**
- Skipping call 2 when no tool was needed. It is a wasted call, kept so the code shows the same two steps every time.
- Error handling (an unknown tea, a failed call). Strict mode plus the `enum` means the model cannot ask for an unknown tea.
- Streaming and live status messages. Side task after section 3.
- Changing 001's chat, session or view.

## Parts we will use
| Part | Choice | Why |
|---|---|---|
| Model provider | OpenAI `gpt-6-luna`, Responses API | Same as 001. With Luna, Chat Completions allows tools only with reasoning off. |
| Library | `openai`, `python-dotenv` | "By hand first". |
| Tools | `look_up_tea(tea)` on a made-up dict | The smallest real tool: the model cannot guess our prices. |
| State | one local `history` list inside `ask()` | Same idea as 001, kept in plain sight. |
| Model in tests | 001's fake client, plus one new fixture that builds replies with `function_call` items | The fake returns real SDK objects, so it cannot drift from the API. |

## What the docs say
- [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling):
  - Tool shape: `type: "function"`, `name`, `description`, `parameters` (JSON schema), `strict`. "We recommend always enabling strict mode."
  - Strict mode needs `additionalProperties: false` and every property in `required`.
  - Flow: `input_list += response.output`, then for `item.type == "function_call"`: `json.loads(item.arguments)`,
    then append `{"type": "function_call_output", "call_id": item.call_id, "output": ...}`.
  - "for reasoning models ... any reasoning items returned in model responses with tool calls must also be passed back."
  - The response "may contain zero, one, or multiple calls ... it is best practice to assume there are several."
  - The output "should typically be a string".
  - `tool_choice` defaults to `"auto"`. The guide's examples pass `tools` again on the second call.
- Installed SDK (`openai` 3.57.0): `ResponseFunctionToolCall` has `type="function_call"`, `name`, `arguments: str`, `call_id`.
  A fake `Response` with a `function_call` item validates. Its `output_text` is `''`.

## Concerns
1. **The real-API test depends on the model choosing the tool.** If it answers "I can't check prices" instead,
   the test fails. Low risk: the instructions tell it to use the tool, and the price is not knowable otherwise.
   If it ever fails this way, that is a real finding about the prompt, not a code bug.
2. **Two real calls per real test run** (call 1 + call 2). It costs a fraction of a cent.
