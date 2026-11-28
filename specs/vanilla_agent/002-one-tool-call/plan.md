# Plan: one tool call

**Status:** Tested  <!-- Draft → Approved → Built → Tested -->
**Date:** 2026-11-27
**Project:** vanilla_agent
**Built from:** [spec.md](spec.md) (Approved)

> Stage 3 — BUILD PLAN. Made in plan mode. The spec_gate hook blocks code in
> projects/vanilla_agent/ unless a plan for that project is Approved or Built.

## Files that change
| File | New or changed | What it does |
|---|---|---|
| `projects/vanilla_agent/src/vanilla_agent/one_tool_call.py` | new | About 60 lines: the catalog, `look_up_tea`, the tool description, the instructions, and `ask(client, question)`: call 1 → run every `function_call` → call 2. Run it with `python -m`. |
| `projects/vanilla_agent/tests/conftest.py` | changed | One new fixture, `make_tool_calls(...)`: a real SDK reply with `function_call` items. |
| `projects/vanilla_agent/tests/test_one_tool_call.py` | new | 5 fake-client tests and 1 real-API test (skipped without a key). |

Reused as-is: `FakeClient` and `make_response` from `conftest.py`, and `MODEL` from `config.py`.
No changes to `chat.py`, `session.py` or `view.py`.

## Order of work
1. You set this plan's Status to `Approved`.
2. Tests first: the new fixture and `test_one_tool_call.py`. Run them and show they fail.
3. Write `one_tool_call.py`. Show the tests pass.
4. Run everything (`uv run pytest`). Run the script once for real and show the printed steps.
5. Paste the output below. Status → `Built`. You try it. Then `Tested` and a commit message.

## Risks
- **The real model may not choose the tool.** The instructions and the `enum` make this unlikely.
  If the real test fails this way, it is a finding about the prompt, not a code bug.
- **The real test makes two calls** (call 1 + call 2). It costs a fraction of a cent.

## Proof (how we know it works)
- Command: `uv run pytest projects/vanilla_agent -v -rs`, then `uv run pytest`
- Tests (a fake client, so they are free and give the same result every time):
  - [x] one tool call: call 2's input = question + call-1 output items + a `function_call_output`
        with `call_id` `call_1` and `output` = `look_up_tea("oolong")`. `ask()` returns call 2's text.
  - [x] two tool calls in one reply: two `function_call_output` items, each with its own `call_id` and the right tea
  - [x] `tools` is sent on both calls
  - [x] no tool needed: no `function_call_output` in call 2's input, and the answer is still returned
  - [x] `look_up_tea("green")` returns a string that parses to `{"price": 8.5, "in_stock": 12}`
  - [x] real API (skipped without a key): the answer to "How much is your oolong?" contains "12"
- Manual check: `uv run python -m vanilla_agent.one_tool_call "Is green tea in stock, and how much is black?"`

## After building (filled in at the end)

### Test output

Tests first: before the code existed, the test file failed with
`ModuleNotFoundError: No module named 'vanilla_agent.one_tool_call'`.

`uv run pytest projects/vanilla_agent/tests/test_one_tool_call.py -v -rs` (the real-API test RAN):

```text
projects/vanilla_agent/tests/test_one_tool_call.py::test_one_tool_call PASSED [ 16%]
projects/vanilla_agent/tests/test_one_tool_call.py::test_two_tool_calls_in_one_reply PASSED [ 33%]
projects/vanilla_agent/tests/test_one_tool_call.py::test_tools_are_sent_on_both_calls PASSED [ 50%]
projects/vanilla_agent/tests/test_one_tool_call.py::test_no_tool_needed PASSED [ 66%]
projects/vanilla_agent/tests/test_one_tool_call.py::test_look_up_tea_returns_a_json_string PASSED [ 83%]
projects/vanilla_agent/tests/test_one_tool_call.py::test_real_api_uses_the_tool PASSED [100%]
============================= 6 passed in 10.28s ==============================
```

`uv run pytest -rs` (everything): `54 passed in 13.28s`.

Real runs:

```text
$ uv run python -m vanilla_agent.one_tool_call "Is green tea in stock, and how much is black?"
model asks:  look_up_tea {"tea": "green"}
tool result: {"price": 8.5, "in_stock": 12}
model asks:  look_up_tea {"tea": "black"}
tool result: {"price": 6.0, "in_stock": 30}
answer:      Yes, green tea is in stock (12 available). Black tea costs £6.00.

$ uv run python -m vanilla_agent.one_tool_call "Hi! Which teas do you sell?"
answer:      We sell green, black, and oolong tea.
```

### What we changed from the plan, and why
- Nothing in the code. `one_tool_call.py` is 71 lines (the plan said about 60), mostly comments and the tool schema.
- **Learned from the real runs:**
  - The real model asked for **two tools in one reply**. The `for` loop handled both.
  - "Which teas do you sell?" needed **no tool**: the model read the tea names from the tool's `enum`.
    Call 2 was then a wasted call, as the lesson and spec expected.
- **Not fixed, on purpose:** when output is piped on Windows, `£` shows as `�` (the old cp1252 encoding).
  It looks right in a normal terminal. The UTF-8 fix from 001 was left out to keep this file simple.
