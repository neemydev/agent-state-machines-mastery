# Plan: loop guards

**Status:** Tested  <!-- Draft → Approved → Built → Tested -->
**Date:** 2026-11-29
**Project:** vanilla_agent
**Built from:** [spec.md](spec.md) (Approved)

> Stage 3 — BUILD PLAN. Made in plan mode. The spec_gate hook blocks code in
> projects/vanilla_agent/ unless a plan for that project is Approved or Built.

## Files that change
| File | New or changed | What it does |
|---|---|---|
| `projects/vanilla_agent/src/vanilla_agent/guarded_agent.py` | new | About 130 lines: spec 003's chat, plus `MAX_ROUNDS`, `LIMIT_MESSAGE`, the check inside `look_up_tea`, `check_delivery` (broken on purpose), and `run_tool(call)` (the safety net). Run it with `python -m`. |
| `projects/vanilla_agent/tests/test_guarded_agent.py` | new | 8 fake-client tests and 1 real-API test (skipped without a key). |

Reused as-is: `fake_client`, `make_response`, `make_tool_calls` from `conftest.py` (no change needed), and `MODEL` from `config.py`.
`agent_loop.py` does not change.

## The code shape
```python
MAX_ROUNDS = 5
LIMIT_MESSAGE = "Sorry, I could not finish that. Please try a simpler question."

def look_up_tea(tea: str) -> str:
    if tea not in TEAS:                                   # expected error
        return json.dumps({"error": f"We do not sell {tea}. Call list_teas for the names."})
    return json.dumps(TEAS[tea])

def check_delivery(postcode: str) -> str:
    raise ConnectionError("delivery service is down")     # broken on purpose

def run_tool(call) -> str:                                # the safety net: never raises
    try:
        function = TOOL_FUNCTIONS[call.name]
        return function(**json.loads(call.arguments))
    except Exception as error:
        return json.dumps({"error": f"{call.name} failed: {type(error).__name__}"})

def run_agent(client, history):
    for rounds in range(1, MAX_ROUNDS + 1):               # was: while True
        ...same as spec 003, but: result = run_tool(call)
    history.append({"role": "assistant", "content": LIMIT_MESSAGE})
    return LIMIT_MESSAGE, MAX_ROUNDS
```
`main` is the same as spec 003. It prints `answer (5 rounds, limit reached): ...` when the answer is `LIMIT_MESSAGE`.

## Order of work
1. You set this plan's Status to `Approved`.
2. Tests first: `test_guarded_agent.py`. Run it and show it fails.
3. Write `guarded_agent.py`. Show the tests pass.
4. Run everything (`uv run pytest -rs`). Run the chat once for real with "Can you deliver to LS1?" and "How much is jasmine tea?".
5. Paste the output below. Status → `Built`. You try it. Then `Tested` and a commit message.

## Risks
- **The real model may not call `check_delivery`.** Then the real test fails. That is a finding about the prompt, not a code bug.
- **The round limit cannot be seen in a real run.** Only the fake-client tests prove it.
- **Cost:** 2-3 real model calls per real run, a fraction of a cent.

## Proof (how we know it works)
- Command: `uv run pytest projects/vanilla_agent/tests/test_guarded_agent.py -v -rs`, then `uv run pytest -rs`
- Tests (a fake client, so they are free and give the same result every time):
  - [x] round limit: a model that always asks for a tool → exactly 5 model calls, returns `(LIMIT_MESSAGE, 5)`,
        and the history ends with the assistant `LIMIT_MESSAGE`
  - [x] before the limit: a normal 2-round run returns the model's text and `rounds == 2`
  - [x] the chat continues after the limit: question 2 still runs, its input holds everything from question 1
        including `LIMIT_MESSAGE`, and the screen shows `limit reached`
  - [x] expected error: `look_up_tea("jasmine")` returns an error that mentions `list_teas`, with no `KeyError`
  - [x] made-up tool: `look_up_coffee` → `{"error": "look_up_coffee failed: KeyError"}`, and the loop continues
  - [x] wrong arguments: `look_up_tea` with `{"name": "green"}` → `{"error": "look_up_tea failed: TypeError"}`
  - [x] broken delivery: `{"error": "check_delivery failed: ConnectionError"}`, and "delivery service is down" is not in it
  - [x] no drift: the tool names in `TOOLS` are exactly the names in `TOOL_FUNCTIONS`
  - [x] real API (skipped without a key): "Can you deliver to LS1?" does not crash, the history holds an error result,
        and the answer is not empty
- Manual check: `uv run python -m vanilla_agent.guarded_agent`, then ask "Can you deliver to LS1?" and "How much is jasmine tea?".

## After building (filled in at the end)

### Test output

Tests first: before the code existed, the test file failed with
`ModuleNotFoundError: No module named 'vanilla_agent.guarded_agent'`.

`uv run pytest projects/vanilla_agent/tests/test_guarded_agent.py -v -rs` (the real-API test RAN):

```text
projects/vanilla_agent/tests/test_guarded_agent.py::test_round_limit_stops_after_max_rounds PASSED [ 11%]
projects/vanilla_agent/tests/test_guarded_agent.py::test_answer_before_the_limit PASSED [ 22%]
projects/vanilla_agent/tests/test_guarded_agent.py::test_chat_continues_after_the_limit PASSED [ 33%]
projects/vanilla_agent/tests/test_guarded_agent.py::test_unknown_tea_returns_a_helpful_error PASSED [ 44%]
projects/vanilla_agent/tests/test_guarded_agent.py::test_made_up_tool_is_caught PASSED [ 55%]
projects/vanilla_agent/tests/test_guarded_agent.py::test_wrong_arguments_are_caught PASSED [ 66%]
projects/vanilla_agent/tests/test_guarded_agent.py::test_broken_delivery_tool_is_caught_with_a_safe_message PASSED [ 77%]
projects/vanilla_agent/tests/test_guarded_agent.py::test_tool_names_match_the_functions PASSED [ 88%]
projects/vanilla_agent/tests/test_guarded_agent.py::test_real_api_survives_the_broken_delivery_tool PASSED [100%]
============================== 9 passed in 6.91s ==============================
```

`uv run pytest -rs` (everything): `72 passed in 26.88s`.

Real chat run (input piped in, so the typed questions do not show after `you:`):

```text
Leaf & Kettle agent (with guards). Type /quit to leave.
you: --- round 1 ---                       <- "Can you deliver to LS1?"
model asks:  check_delivery {"postcode":"LS1"}
tool result: {"error": "check_delivery failed: ConnectionError"}
--- round 2 ---
answer (2 rounds): Sorry, I couldn't check delivery to LS1 because the delivery service returned a connection error.
you: --- round 1 ---                       <- "How much is jasmine tea?"
model asks:  list_teas {}
tool result: ["green", "black", "oolong"]
--- round 2 ---
answer (2 rounds): We don't have jasmine tea - the teas listed are green, black, and oolong.
you: --- round 1 ---                       <- 'Call look_up_tea with "jasmine" right now. Don't list the teas first.'
answer (1 rounds): I can't look up jasmine because it isn't one of the teas listed by Leaf & Kettle.
```

### What we changed from the plan, and why
- Nothing in the code. `guarded_agent.py` is 135 lines (the plan said about 130).
- No change to `conftest.py` was needed. The existing fixtures were enough.
- **Learned from the real run:**
  - **The safety net worked live.** `check_delivery` raised `ConnectionError`, the model got a short error,
    and it told the user plainly. The chat did not crash.
  - **The expected-error check (`"jasmine"`) did not fire for real.** The model checked `list_teas` first. Even when told
    to call `look_up_tea` directly, it refused, because the tea list was already in the history.
    Only the fake-client test proves this guard. That is fine: a guard is for the day the model makes a mistake.
  - The model used the error type in its answer ("a connection error"). The type name is safe to show.
    The raw message ("delivery service is down") never reached the model.
- The round limit cannot be seen in a real run, as expected. Two fake-client tests prove it.
