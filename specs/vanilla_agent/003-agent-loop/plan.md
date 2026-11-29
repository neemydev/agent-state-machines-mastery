# Plan: agent loop

**Status:** Tested   <!-- Draft → Approved → Built → Tested -->
**Date:** 2026-11-28
**Project:** vanilla_agent
**Built from:** [spec.md](spec.md) (Approved)

> Stage 3 — BUILD PLAN. Made in plan mode. The spec_gate hook blocks code in
> projects/vanilla_agent/ unless a plan for that project is Approved or Built.

## Files that change
| File | New or changed | What it does |
|---|---|---|
| `projects/vanilla_agent/src/vanilla_agent/agent_loop.py` | new | About 90 lines: the catalog, `list_teas`, `look_up_tea`, `TOOL_FUNCTIONS`, the two tool schemas (no `enum`), the instructions, `run_agent(client, history) -> (answer, rounds)` and `main(input_fn=input, client=None)`. Run it with `python -m`. |
| `projects/vanilla_agent/tests/conftest.py` | changed | `make_tool_calls(..., text=None)`: with `text`, the fake reply also holds a message. Spec 002's tests do not change. |
| `projects/vanilla_agent/tests/test_agent_loop.py` | new | 8 fake-client tests and 1 real-API test (skipped without a key). |

Reused as-is: `FakeClient`, `make_response`, `make_tool_calls` from `conftest.py`, and `MODEL` from `config.py`.
No changes to `one_tool_call.py` or the spec 001 files.

## The code shape
```python
def run_agent(client, history):
    rounds = 0
    while True:
        rounds += 1
        print(f"--- round {rounds} ---")
        response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=history)
        history += response.output
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text, rounds          # the ONLY way out
        for call in calls:
            function = TOOL_FUNCTIONS[call.name]
            result = function(**json.loads(call.arguments))
            print(f"model asks:  {call.name} {call.arguments}")
            print(f"tool result: {result}")
            history.append({"type": "function_call_output", "call_id": call.call_id, "output": result})

def main(input_fn=input, client=None):
    if client is None:
        load_dotenv()
        client = OpenAI()
    history = []                                         # one history for the whole chat
    print("Leaf & Kettle agent. Type /quit to leave.")
    while True:
        question = input_fn("you: ")
        if question.strip() == "/quit":
            break
        history.append({"role": "user", "content": question})
        answer, rounds = run_agent(client, history)
        print(f"answer ({rounds} rounds): {answer}")
```
`history += response.output` changes the list that `main` passed in (`+=` on a list adds to the same list).
That is how the chat remembers.

## Order of work
1. You set this plan's Status to `Approved`.
2. Tests first: the `text=` option in `conftest.py` and `test_agent_loop.py`. Run them and show they fail.
3. Write `agent_loop.py`. Show the tests pass.
4. Run everything (`uv run pytest -rs`). Run the chat once for real and show the rounds.
5. Paste the output below. Status → `Built`. You try it. Then `Tested` and a commit message.

## Risks
- **The real model may skip `list_teas`** and guess the names. The real test only asks for 2 or more rounds.
- **A wrong guessed name** (for example "Green") crashes the real run with `KeyError`. That is the weak spot we keep
  on purpose. If it happens, it is a finding, and it goes in the notes below.
- **Cost:** 2-4 real model calls per real run, a fraction of a cent.

## Proof (how we know it works)
- Command: `uv run pytest projects/vanilla_agent/tests/test_agent_loop.py -v -rs`, then `uv run pytest -rs`
- Tests (a fake client, so they are free and give the same result every time):
  - [x] three rounds: `list_teas` → two `look_up_tea` calls in one reply → a message. 3 model calls, `rounds == 3`,
        and call 3's input holds the question, every request and every result with the matching `call_id`
  - [x] no tool needed: exactly **1** model call, `rounds == 1`
  - [x] stop rule: a reply with text **and** a `function_call` does not stop the loop
  - [x] `TOOLS` is sent on every call
  - [x] memory: in a chat with two questions, the second question's first call starts with everything from the first
  - [x] `/quit` makes no model call
  - [x] `list_teas()` returns a string that parses to `["green", "black", "oolong"]`
  - [x] weak spot, on purpose: a request for `"jasmine"` raises `KeyError`
  - [x] real API (skipped without a key): "What's your cheapest tea that is in stock?" mentions black, in 2 or more rounds
- Manual check: `uv run python -m vanilla_agent.agent_loop`, then ask "What's your cheapest tea that is in stock?",
  then "And how much is green?", then `/quit`.

## After building (filled in at the end)

### Test output

Tests first: before the code existed, the test file failed with
`ModuleNotFoundError: No module named 'vanilla_agent.agent_loop'`.

`uv run pytest projects/vanilla_agent/tests/test_agent_loop.py -v -rs` (the real-API test RAN):

```text
projects/vanilla_agent/tests/test_agent_loop.py::test_three_rounds PASSED [ 11%]
projects/vanilla_agent/tests/test_agent_loop.py::test_no_tool_needed_makes_one_call PASSED [ 22%]
projects/vanilla_agent/tests/test_agent_loop.py::test_text_with_a_tool_request_does_not_stop_the_loop PASSED [ 33%]
projects/vanilla_agent/tests/test_agent_loop.py::test_tools_are_sent_on_every_call PASSED [ 44%]
projects/vanilla_agent/tests/test_agent_loop.py::test_chat_remembers_earlier_questions PASSED [ 55%]
projects/vanilla_agent/tests/test_agent_loop.py::test_quit_makes_no_model_call PASSED [ 66%]
projects/vanilla_agent/tests/test_agent_loop.py::test_list_teas_returns_a_json_string PASSED [ 77%]
projects/vanilla_agent/tests/test_agent_loop.py::test_unknown_tea_crashes_the_agent PASSED [ 88%]
projects/vanilla_agent/tests/test_agent_loop.py::test_real_api_finds_the_cheapest_tea_in_stock PASSED [100%]
============================= 9 passed in 11.90s ==============================
```

`uv run pytest -rs` (everything): `63 passed in 21.88s`.

Real chat run (input piped in, so the typed questions do not show after `you:`):

```text
Leaf & Kettle agent. Type /quit to leave.
you: --- round 1 ---                              ← "What's your cheapest tea that is in stock?"
model asks:  list_teas {}
tool result: ["green", "black", "oolong"]
--- round 2 ---
model asks:  look_up_tea {"tea":"green"}
tool result: {"price": 8.5, "in_stock": 12}
model asks:  look_up_tea {"tea":"black"}
tool result: {"price": 6.0, "in_stock": 30}
model asks:  look_up_tea {"tea":"oolong"}
tool result: {"price": 12.0, "in_stock": 0}
--- round 3 ---
answer (3 rounds): Black tea is the cheapest in-stock option at £6.00.
you: --- round 1 ---                              ← "And how much is green?"
answer (1 rounds): Green tea is £8.50.
you: --- round 1 ---                              ← "Hi!"
answer (1 rounds): Hi! How can I help you?
```

### What we changed from the plan, and why
- Nothing in the code. `agent_loop.py` is 104 lines (the plan said about 90), mostly comments and the two tool schemas.
- `conftest.py` got the `text=` option as planned. All of spec 002's tests still pass.
- **Learned from the real run:**
  - The model took exactly the 3 rounds from lesson 03: `list_teas`, then all three teas in one reply, then the answer.
  - **"And how much is green?" took 1 round, with no tool call.** Green's price was already in the history
    from the first question, so the model read it from there. Memory saved a tool call.
  - "Hi!" took 1 round. Spec 002 would have made 2 calls.
- The real run used `PYTHONIOENCODING=utf-8` so `£` shows right when piped. In a normal terminal it is not needed.
