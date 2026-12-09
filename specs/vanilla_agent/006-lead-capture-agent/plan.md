# Plan: lead capture agent

**Status:** Tested   <!-- Draft → Approved → Built → Tested -->
**Date:** 2026-12-09
**Project:** vanilla_agent
**Built from:** [spec.md](spec.md) (Approved)

> Stage 3 — BUILD PLAN. Made in plan mode. The spec_gate hook blocks code in
> projects/vanilla_agent/ unless a plan for that project is Approved or Built.

## Files that change
| File | New or changed | What it does |
|---|---|---|
| `projects/vanilla_agent/src/vanilla_agent/s06_lead_agent.py` | new | About 180 lines. Starts as a copy of `s04_guarded_agent.py` (without `check_delivery`), plus the step machine: `START`, `STEP_TOOLS`, `STEP_PROMPTS`, `MOVES`, `LEADS_FILE`, `start_lead`, `save_lead`, and `run_agent(client, state)` with places A, B and C. `main` keeps one `state` dict and writes UTF-8. |
| `projects/vanilla_agent/tests/test_s06_lead_agent.py` | new | 14 fake-client tests and 1 real-API test (skipped without a key). |
| `.gitignore` | changed | Add `data/`, so saved leads (personal data) are never committed. |

Reused as-is: `fake_client`, `make_response`, `make_tool_calls` from `conftest.py`. Copied on purpose: the tea tools,
`run_tool` and the round limit from `s04_guarded_agent.py`, and the cp1252 test from `test_s05_order_machine.py`.

## The code shape
```python
START = "browsing"
STEP_TOOLS = {"browsing": ["list_teas", "look_up_tea", "start_lead"],
              "collecting_lead": ["look_up_tea", "save_lead"],
              "lead_saved": ["list_teas", "look_up_tea"]}
STEP_PROMPTS = {...}  # from the spec table
MOVES = {("browsing", "start_lead"): "collecting_lead", ("collecting_lead", "save_lead"): "lead_saved"}
LEADS_FILE = Path("data/leads.jsonl")

def start_lead(interest: str) -> str:
    return json.dumps({"ok": True})                       # a signal tool: saves nothing

def save_lead(name: str, email: str, quantity: str) -> str:
    ...empty field → {"error": "Missing: <field>. Ask the customer for it."}
    ...no "@" in email → {"error": "That email looks wrong. Ask the customer again."}
    ...otherwise append one JSON line to LEADS_FILE → {"saved": true}

def run_agent(client, state):
    for rounds in range(1, MAX_ROUNDS + 1):
        step = state["step"]                              # the step the model will see this round
        print(f"--- round {rounds} (step: {step}) ---")
        tools = [tool for tool in TOOLS if tool["name"] in STEP_TOOLS[step]]               # STEP A
        response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS + " " + STEP_PROMPTS[step],
                                           tools=tools, input=state["history"])
        ...
        for call in calls:
            if call.name not in STEP_TOOLS[step]:                                          # STEP B
                result = json.dumps({"error": f"{call.name} is not allowed in step {step}"})
            else:
                result = run_tool(call)
            ...print, append the function_call_output...
            new_step = MOVES.get((state["step"], call.name))                               # STEP C
            if new_step and "error" not in json.loads(result):
                print(f"step: {state['step']} → {new_step}")
                state["step"] = new_step
    ...round limit, as in section 4...
```

## Order of work
1. You set this plan's Status to `Approved`.
2. Tests first: `test_s06_lead_agent.py`. Run it and show it fails.
3. Write `s06_lead_agent.py`, and add `data/` to `.gitignore`. Show the tests pass.
4. Run everything (`uv run pytest -rs`). Run the chat once for real: hi → products → bulk → a bad email → a good email.
5. Paste the output below. Status → `Built`. You try it. Then `Tested` and a commit message.

## Risks
- **The real model may ask a follow-up question instead of calling `save_lead`.** Then the real test fails.
  That is a finding about the prompt, not a code bug.
- **`data/leads.jsonl` is relative to where you run the command.** Run from the repo root.
- **Cost:** 4-6 real model calls per real run, a fraction of a cent.

## Proof (how we know it works)
- Command: `uv run pytest projects/vanilla_agent/tests/test_s06_lead_agent.py -v -rs`, then `uv run pytest -rs`
- Tests (a fake client; the leads file goes to a temporary folder):
  - [x] the first step is `browsing`, and round 1 sends exactly `list_teas`, `look_up_tea`, `start_lead` with the browsing prompt
  - [x] normal chat: `list_teas` does not move the step
  - [x] `start_lead` moves to `collecting_lead`, and the next round sends `look_up_tea`, `save_lead` with the collecting prompt
  - [x] a good `save_lead` writes one line and moves to `lead_saved`
  - [x] a bad email: an error, nothing saved, the step stays
  - [x] an empty field: a `Missing:` error, nothing saved, the step stays
  - [x] blocked: `save_lead` in `browsing` gets `not allowed in step browsing`, and nothing is saved
  - [x] `start_lead` and `save_lead` in one reply: the step moves, but `save_lead` is still blocked
  - [x] `lead_saved` does not send `save_lead` (no double save)
  - [x] the step carries across messages in `main`
  - [x] the round limit still works, and the step it reached is kept
  - [x] no drift in the tables (prompts, tool names, moves, every step reachable)
  - [x] a cp1252 screen does not crash on `→`
  - [x] `.gitignore` lists `data/`
  - [x] real API (skipped without a key): "I want to buy teas in bulk", then "I'm Sam Test, sam@example.com, 20 kg of green tea"
        → step `lead_saved`, and one lead line with `sam@example.com`
- Manual check: `uv run python -m vanilla_agent.s06_lead_agent`

## After building (filled in at the end)

### Test output

Tests first: before the code existed, the test file failed with
`ImportError: cannot import name 's06_lead_agent' from 'vanilla_agent'`.

`uv run pytest projects/vanilla_agent/tests/test_s06_lead_agent.py -v -rs` (the real-API test RAN):

```text
test_a_new_chat_starts_in_browsing_with_the_browsing_tools PASSED [  6%]
test_normal_chat_does_not_move_the_step PASSED [ 12%]
test_start_lead_moves_the_step_and_the_next_round_gets_new_tools PASSED [ 18%]
test_lead_saved_has_no_save_lead PASSED [ 25%]
test_good_details_save_one_lead_and_move_the_step PASSED [ 31%]
test_a_bad_email_saves_nothing_and_the_step_stays PASSED [ 37%]
test_an_empty_field_saves_nothing_and_the_step_stays PASSED [ 43%]
test_save_lead_in_browsing_is_blocked PASSED [ 50%]
test_one_reply_cannot_skip_a_step PASSED [ 56%]
test_the_step_carries_across_messages PASSED [ 62%]
test_the_round_limit_still_works_and_keeps_the_step PASSED [ 68%]
test_the_tables_agree PASSED [ 75%]
test_every_step_can_be_reached_from_the_start PASSED [ 81%]
test_the_step_arrow_does_not_crash_a_cp1252_screen PASSED [ 87%]
test_saved_leads_are_kept_out_of_git PASSED [ 93%]
test_real_api_captures_a_lead PASSED [100%]
============================= 16 passed in 19.95s =============================
```

`uv run pytest -rs -q` (everything): `151 passed in 42.88s`.

Real chat run on Windows, output piped (the typed messages do not show after `you:`):

```text
Leaf & Kettle agent (lead capture). Type /quit to leave.
you: --- round 1 (step: browsing) ---                         <- "Hi, how are you?"
answer (1 rounds): I'm doing well, thanks! How can I help you today?
you: --- round 1 (step: browsing) ---                         <- "Show me all the products you have"
model asks:  list_teas {}
tool result: ["green", "black", "oolong"]
--- round 2 (step: browsing) ---
answer (2 rounds): We have three teas: green, black, and oolong.
you: --- round 1 (step: browsing) ---                         <- "I want to buy teas in bulk"
model asks:  start_lead {"interest":"bulk tea purchase"}
tool result: {"ok": true}
step: browsing → collecting_lead
--- round 2 (step: collecting_lead) ---
answer (2 rounds): Great! What's your name, email address, and how much tea would you like (for example, "20 kg green")?
you: --- round 1 (step: collecting_lead) ---                  <- "Sam Test, sam.at.example, 20 kg green"
answer (1 rounds): Thanks, Sam. "sam.at.example" doesn't look like a complete email address - could you confirm the correct one?
you: --- round 1 (step: collecting_lead) ---                  <- "Sorry: sam@example.com"
model asks:  save_lead {"name":"Sam Test","email":"sam@example.com","quantity":"20 kg green"}
tool result: {"saved": true}
step: collecting_lead → lead_saved
--- round 2 (step: lead_saved) ---
answer (2 rounds): Thanks, Sam! Your bulk tea inquiry is saved. Our team will email you within one day.
you: --- round 1 (step: lead_saved) ---                       <- "How much is oolong?"
model asks:  look_up_tea {"tea":"oolong"}
tool result: {"price": 12.0, "in_stock": 0}
--- round 2 (step: lead_saved) ---
answer (2 rounds): Oolong is £12, but it's currently out of stock.
```

After the run, `data/leads.jsonl` had 1 line, and `git status` did not list `data/` (it is ignored).

### What we changed from the plan, and why
- `s06_lead_agent.py` is 222 lines (the plan said about 180): mostly the 4 tool schemas and comments.
- **16 tests, not 15:** "every step can be reached" became its own test, apart from the table checks.
- No change to `conftest.py`. The leads file goes to pytest's `tmp_path` through an autouse fixture.
- **Learned from the real run:**
  - Every move happened exactly as designed: `browsing → collecting_lead → lead_saved`. The normal chat
    (hello, products, price) never moved the step.
  - **The model checked the bad email itself** and asked again, without calling `save_lead`. So the
    `save_lead` email check did not fire for real. Only the fake-client test proves it. Like section 4's
    jasmine guard: the code check is there for the day the model does not catch it.
  - The step prompt for `collecting_lead` took effect in the same question: round 2 already asked for
    the three details.

### The user's own test (2026-12-09)
The user chatted for real and found three weak spots. They are fixed in spec 007:
1. **No way back.** "I don't want to buy this" → the model said nothing was submitted, but the step stayed
   `collecting_lead` (seen on the next "hi"). The state machine only hears tool calls, not words.
2. **`list_teas` missing in `collecting_lead`.** "What teas do you sell?" was answered from old history only.
3. **No email = dead end.** A buyer of 25 kg could never be saved.
