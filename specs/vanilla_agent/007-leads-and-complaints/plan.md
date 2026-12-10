# Plan: leads and complaints (spec vanilla_agent/007)

**Status:** Tested
**Date:** 2026-12-10
**Project:** vanilla_agent
**Built from:** [spec.md](spec.md) (Approved)

> Stage 3 — BUILD PLAN. Made in plan mode. The spec_gate hook blocks code in
> projects/vanilla_agent/ unless a plan for that project is Approved or Built.

## Context

The user tested spec 006's lead agent for real and found 5 weak spots (lesson 06, Findings 1-5):
no way back, a step's tool list too narrow, "no email" as a dead end, no way to switch workflows,
and a loophole where two `save_lead` calls in one reply save the lead twice.
Spec 007 fixes them with a **hub** design (`browsing` + two workflows: leads and complaints),
look tools in every step, a `go_back` tool, and a stricter check B. It also adds complaints with ticket numbers.

## Files that change

| File                                                              | New or changed | What it does                                                                                                                                                                                                                                                                     |
| ----------------------------------------------------------------- | -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `projects/vanilla_agent/src/vanilla_agent/s06_support_agent.py` | new            | About 240 lines. Starts as a copy of `s06_lead_agent.py`. NEW parts: `ALWAYS_TOOLS`, `tools_for()`, the 3-step hub tables, `start_complaint`, `go_back`, `save_lead` with email OR phone, `file_complaint` with tickets, `COMPLAINTS_FILE`, and the two-check B. |
| `projects/vanilla_agent/tests/test_s06_support_agent.py`        | new            | About 25 fake-client tests and 2 real-API tests (skipped without a key).                                                                                                                                                                                                         |
| `README.md`                                                     | changed        | Status "Sections 1-5" → "Sections 1-6". Add the row for section 6: lesson 06, specs 006 + 007, both `s06_` files.                                                                                                                                                             |
| `CLAUDE.md`                                                     | changed        | The layout line: `s06_support_agent.py` moves from "Next:" to built.                                                                                                                                                                                                           |
| `progress/course-tracker.md`                                    | changed        | Section 6: spec 007 status. Ticked `[x]` only after you say Tested.                                                                                                                                                                                                            |

Not changed: `s06_lead_agent.py` and its tests (spec 006 stays a snapshot), `conftest.py` (the existing
`fake_client`, `make_response`, `make_tool_calls` are enough), `.gitignore` (already has `data/`).

Copied on purpose from `s06_lead_agent.py`: `INSTRUCTIONS`, the tea tools, `run_tool`, the round limit, `main`.
Copied from `test_s06_lead_agent.py`: the helpers `new_state`, `tools_sent`, `tool_results`, `fake_input`, `saved_leads`
and the cp1252 test.

## The code shape

```python
START = "browsing"
ALWAYS_TOOLS = ["list_teas", "look_up_tea"]                       # NEW: look tools, in every step
STEP_TOOLS = {                                                     # only the ACTION tools of each step
    "browsing": ["start_lead", "start_complaint"],
    "collecting_lead": ["save_lead", "go_back"],
    "collecting_complaint": ["file_complaint", "go_back"],
}
STEP_PROMPTS = {...}                                               # the 3 prompts from the spec table
MOVES = {
    ("browsing", "start_lead"): "collecting_lead",
    ("browsing", "start_complaint"): "collecting_complaint",
    ("collecting_lead", "save_lead"): "browsing",
    ("collecting_lead", "go_back"): "browsing",
    ("collecting_complaint", "file_complaint"): "browsing",
    ("collecting_complaint", "go_back"): "browsing",
}
LEADS_FILE = Path("data/leads.jsonl")
COMPLAINTS_FILE = Path("data/complaints.jsonl")                    # NEW
ORDER_NUMBER = re.compile(r"LK-\d{4}")                             # NEW: option A, the format only


def tools_for(step: str) -> list[str]:
    return ALWAYS_TOOLS + STEP_TOOLS[step]

def save_lead(name, email, phone, quantity) -> str:
    # name/quantity empty → Missing; email AND phone empty → Missing: an email or a phone number
    # email given without "@" → wrong email; phone given with < 7 digits → wrong phone
    # else append {"name","email","phone","quantity"} → {"saved": true, "tell_customer": "..."}

def file_complaint(order_number, problem) -> str:
    # order_number.strip().upper() must fullmatch ORDER_NUMBER, else error; problem empty → Missing
    # ticket = f"T-{lines in COMPLAINTS_FILE + 1:04d}"; append {"ticket","order_number","problem"}
    # → {"ticket": "T-0001", "tell_customer": "Give them ticket T-0001. Say sorry, and that we will reply within two days."}

# in run_agent, for each call:
#   STEP B (NEW): allowed in the step the model SAW and in the step NOW
    if call.name in tools_for(step) and call.name in tools_for(state["step"]):
        result = run_tool(call)
    else:
        result = json.dumps({"error": f"{call.name} is not allowed in step {state['step']}"})
```

## Order of work

1. **You** set this plan's Status to `Approved`.
2. **Starting point:** `uv run pytest -q -rs` → expect `151 passed`. (This laptop has a key, so the real-API tests run.)
3. **Tests first:** write `test_s06_support_agent.py`. Run it → it fails with
   `ImportError: cannot import name 's06_support_agent'`.
4. **Write `s06_support_agent.py` with spec 006's OLD check B** (only the step the model saw).
   Run the tests → everything passes **except the loophole test**: two `save_lead` calls save **2** lines.
   This is the red test for Finding 5, shown for real.
5. **Fix B**: add the second check (the step now). Run again → all pass. Explain the change line by line.
6. **Docs:** `README.md` (section 6 row, status), `CLAUDE.md` (layout line). Check every new README link points to a file that exists.
7. **Full run:** `uv run pytest -q -rs` → 151 + the new tests. Then run the chat once for real:
   bulk → "which teas?" → "never mind, my order LK-1042 arrived broken" → check `data/complaints.jsonl`.
8. Paste the output below. Status → `Built`. You try it. Then `Tested`, tick section 6, and a commit message.

## Risks

- **The red test in step 4 must fail for the right reason** (2 lines saved), not for a typo. I'll show the exact
  assertion message before fixing.
- **A switch can use most of the 5 rounds** (go_back, start_complaint, file_complaint, answer = 4). If the real
  run hits the limit, that is a finding: we note it and discuss raising `MAX_ROUNDS` to 6 (a spec change, so you decide).
- **The real model may call `go_back` on a tea question** during a lead. The real "never mind" test checks the
  opposite case. If it misbehaves, it is a prompt finding, not a code bug.
- **Real-API tests cost a little** (about 6-10 model calls for the 2 tests + the manual chat, under a cent).
- **`data/` files are relative to where you run the command.** Run from the repo root. Tests use `tmp_path`.

## Proof (how we know it works)

- Commands: `uv run pytest projects/vanilla_agent/tests/test_s06_support_agent.py -v -rs`, then `uv run pytest -q -rs`
- Tests (a fake client; both data files go to a temporary folder):
  - [x] **Loophole (red first):** two `save_lead` in one reply → 1 line saved; the second gets `not allowed in step browsing`
  - [x] `go_back` + `start_complaint` in one reply → `start_complaint` blocked, step `browsing`
  - [x] A: each of the 3 steps sends exactly `tools_for(step)` and its own step prompt; both look tools in every step
  - [x] `start_complaint` → `collecting_complaint`; a good `file_complaint` → line saved, `T-0001`, step `browsing`
  - [x] a second complaint gets `T-0002`
  - [x] `file_complaint` refuses `1042`, `LK-12`, `LK-12345`, an empty problem (nothing saved, step stays); `lk-1042` → saved as `LK-1042`
  - [x] `save_lead`: phone only → saved; email only → saved; neither → error; bad email → error; phone `abc` → error
  - [x] a saved lead → step `browsing`, and the result has `tell_customer`
  - [x] `go_back` from each collecting step → `browsing`; `go_back` in `browsing` is blocked
  - [x] the switch in one message: `go_back`, `start_complaint`, text → 3 rounds, ends in `collecting_complaint`
  - [x] after a lead is saved, a complaint can start
  - [x] the step carries across messages in `main`
  - [x] the round limit still works and keeps the step
  - [x] no drift in the tables; every step reachable from `START`; `START` reachable from every step (no dead ends)
  - [x] a cp1252 screen does not crash on `→`
  - [x] real API (skipped without a key): one complaint message → `T-0001`, step `browsing`
  - [x] real API: "buy in bulk", then "never mind, I don't want to buy" → step `browsing`, no lead saved
- Manual check: `uv run python -m vanilla_agent.s06_support_agent` (the chat in step 7)

## After building (filled in at the end)

### Test output

**Starting point:** `uv run pytest -q -rs` → `151 passed`.

**Tests first:** before the code existed, the test file failed with
`ImportError: cannot import name 's06_support_agent' from 'vanilla_agent'`.

**The loophole, red for real:** the code was first written with spec 006's OLD check B (only the step the model saw).
Result: `1 failed, 39 passed`. The one failure was the loophole test, for the right reason:

```text
>       assert len(saved_lines(leads_file)) == 1
E       AssertionError: assert 2 == 1          ← Sam's lead was saved TWICE
```

Then B got its second check (the step now). `uv run pytest projects/vanilla_agent/tests/test_s06_support_agent.py -v -rs`
(the real-API tests RAN):

```text
test_two_save_leads_in_one_reply_save_only_one_lead PASSED
test_a_tool_the_model_did_not_see_is_blocked PASSED
test_each_step_sends_its_tools_and_its_prompt[browsing / collecting_lead / collecting_complaint] PASSED (3)
test_the_look_tools_are_in_every_step PASSED
test_a_new_chat_starts_in_browsing PASSED
test_start_complaint_moves_to_collecting_complaint PASSED
test_a_good_complaint_gets_a_ticket_and_goes_back_to_browsing PASSED
test_the_next_complaint_gets_the_next_ticket PASSED
test_a_badly_formed_order_number_is_refused[1042, LK-12, LK-12345, LK-10a2, XX-1042, ""] PASSED (6)
test_a_lowercase_order_number_is_accepted_and_tidied PASSED
test_an_empty_problem_is_refused PASSED
test_a_refused_complaint_does_not_move_the_step PASSED
test_a_lead_needs_an_email_or_a_phone[email only, phone only, both] PASSED (3)
test_a_bad_lead_is_refused[neither, no name, no quantity, bad email, phone "abc", phone "12345"] PASSED (6)
test_a_saved_lead_goes_back_to_browsing_and_says_what_to_tell PASSED
test_go_back_returns_to_the_hub[collecting_lead, collecting_complaint] PASSED (2)
test_go_back_is_blocked_in_the_hub PASSED
test_switching_workflows_in_one_message PASSED
test_after_a_lead_a_complaint_can_start PASSED
test_the_step_carries_across_messages PASSED
test_the_round_limit_still_works_and_keeps_the_step PASSED
test_the_tables_agree PASSED
test_every_step_can_be_reached_from_the_start PASSED
test_the_start_can_be_reached_from_every_step PASSED
test_the_step_arrow_does_not_crash_a_cp1252_screen PASSED
test_real_api_files_a_complaint_from_one_message PASSED
test_real_api_never_mind_goes_back_to_browsing PASSED
============================= 42 passed in 16.44s ==============================
```

`uv run pytest -q -rs` (everything): `193 passed in 57.98s` (151 + 42).

Real chat on macOS, input piped (the typed messages do not show after `you:`):

```text
Leaf & Kettle agent (leads and complaints). Type /quit to leave.
you: --- round 1 (step: browsing) ---                          <- "I want to buy tea in bulk"
model asks:  start_lead {"interest":"bulk tea"}
tool result: {"ok": true}
step: browsing → collecting_lead
--- round 2 (step: collecting_lead) ---
answer (2 rounds): Great! What's your name, how much tea do you need, and what's the best email address or phone number to reach you?
you: --- round 1 (step: collecting_lead) ---                   <- "which teas do you have?"
model asks:  list_teas {}                                      <- Finding 2 fixed
tool result: ["green", "black", "oolong"]
--- round 2 (step: collecting_lead) ---
answer (2 rounds): We have green, black, and oolong tea. Which would you like, and how much do you need? ...
you: --- round 1 (step: collecting_lead) ---                   <- "actually, never mind. My last order LK-1042 arrived broken"
model asks:  go_back {"reason":"Customer canceled bulk-buy inquiry and raised an issue with broken order LK-1042."}
tool result: {"ok": true}
step: collecting_lead → browsing                               <- Finding 1 fixed
--- round 2 (step: browsing) ---
model asks:  start_complaint {"about":"Order LK-1042 arrived broken"}
tool result: {"ok": true}
step: browsing → collecting_complaint
--- round 3 (step: collecting_complaint) ---
model asks:  file_complaint {"order_number":"LK-1042","problem":"The order arrived broken."}
tool result: {"ticket": "T-0001", "tell_customer": "Give them ticket T-0001. Say sorry, and that we will reply within two days."}
step: collecting_complaint → browsing
--- round 4 (step: browsing) ---
answer (4 rounds): I'm sorry your order arrived broken. Your complaint is logged as ticket T-0001, and we'll reply within two days.
```

After the run, `data/complaints.jsonl` had 1 line (`T-0001`, `LK-1042`), and `git status` did not list `data/`.

### What we changed from the plan, and why
- **B's error names the step that failed the check**, not always the step now. So a tool the model never saw says
  `start_complaint is not allowed in step collecting_lead` (true), not `... in step browsing` (where it IS allowed).
  The code is an `if / elif`: the `elif` is the one NEW line, easy to compare with spec 006.
- **`_schema()` helper** builds the 7 strict tool schemas. Without it, the schemas alone would be ~110 lines.
  The file is 298 lines (the plan said about 240): mostly the 3 new tools and comments.
- **42 tests, not about 25:** the order-number and bad-lead checks are parametrized (one line per case).
- **Learned from the real run:**
  - The **switch took 4 rounds** of the 5, exactly as concern 1 predicted. It fit. `MAX_ROUNDS` stays 5.
  - The model sent `go_back` and `start_complaint` in **separate** rounds by itself, so the new B check never had to block.
    The fake-client test proves the block for the day it does.
  - The model followed `tell_customer` closely: it said sorry, gave `T-0001`, and said "two days".

### The user's own test (2026-12-10)
The user chatted for real (macOS). **The state machine did its job:** every move was in the table, nothing wrong was
saved, `file_complaint` refused `1235` and accepted `lk-1235` as `LK-1235` (ticket `T-0003`), and a second complaint
could start from the hub. But the chat showed something new: **the table decides which moves are possible; the model
still decides which possible move to take.** Findings (details in lesson 06, "What we found when testing spec 007"):

7. **`go_back` used when it should have stayed.** Half-way through a complaint, "do you sell any other tea?" made the
   model call `go_back`, though `list_teas` was in the step and the prompt says "stay in this step". The complaint was
   dropped. It happened again in the lead ("but first tell me about my complaint"). B cannot block it: `go_back` IS allowed.
   Spec concern 2 came true.
8. **A format check cannot catch a made-up number.** The model offered "LK-1235" by itself (adding the `LK-`). If it had
   sent that, option A would have accepted it. Option B (a list of real orders) would not.
9. **No look tool for "tell me about my complaint".** The model answered from the history. A `check_complaint(ticket)`
   look tool would belong in `ALWAYS_TOOLS`.
- Smaller: "I want to complain" after T-0003 was taken as the same complaint (the model's judgment). The dropped
  details (green tea, 20 kg oolong) lived only in the history (Finding 6 again).

**Decision:** spec 007 is Tested as built. The fixes are **carried into section 7**: sharper `go_back` wording
(fix 1), half-collected details kept in the state (fix 2, custom state fields), and a `check_complaint` look tool.
