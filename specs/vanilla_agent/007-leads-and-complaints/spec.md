# Spec: leads and complaints

**Status:** Approved  
**Date:** 2026-12-10
**Built from:** [intent.md](intent.md) (Approved)

> Stage 2 — DESIGN. What the agent must do and how it should behave.

## The big picture (diagram)

The loop is the same as spec 006 (rounds, A, B, C). Four things change. They are marked **NEW**.

```text
main()
  state = {"step": "browsing", "history": []}         ← set ONCE when the chat starts; kept across messages
  │
  ├─ you: question → state["history"].append(user)
  │     answer, rounds = run_agent(client, state)
  │                         │
  │                         │  for rounds in 1..MAX_ROUNDS:
  │                         │     step = state["step"]                                ← the step the model SEES
  │                         │  A  tools = tools_for(step)                             ← NEW: ALWAYS_TOOLS + STEP_TOOLS[step]
  │                         │     instructions = INSTRUCTIONS + STEP_PROMPTS[step]
  │                         │     create(...) → history += response.output
  │                         │     no function_call items? → return (text, rounds)
  │                         │     for each call:
  │                         │  B     allowed in tools_for(step) AND in tools_for(state["step"])?   ← NEW: two checks
  │                         │           no  → error result "<tool> is not allowed in step <current step>"
  │                         │           yes → result = run_tool(call)
  │                         │  C     no "error" in result and MOVES has (current step, tool)? → move the step
  │                         │        history.append(function_call_output)
  │                         ▼  (limit) → LIMIT_MESSAGE
  │     print "answer (N rounds): ..."
  └─ next question: the SAME state
```

The state machine is a **hub** (`browsing`) with two **spokes** (the two workflows):

```text
                 ┌──── save_lead OK / go_back ──────────┐
                 ▼                                       │
            browsing ──start_lead──────▶ collecting_lead
            (hub)    ──start_complaint─▶ collecting_complaint
                 ▲                                       │
                 └──── file_complaint OK / go_back ─────┘
```

| Step                      | Tools sent (A) = look tools + action tools                           | Step prompt                                                                                                                                                                                                                                                                   |
| ------------------------- | -------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `browsing` (start, hub) | `list_teas`, `look_up_tea` + `start_lead`, `start_complaint` | Answer questions about our teas. If the customer wants to buy in bulk or wholesale, call start_lead. If they want to complain about an order, call start_complaint.                                                                                                           |
| `collecting_lead`       | `list_teas`, `look_up_tea` + `save_lead`, `go_back`          | Collect a bulk-buying lead: their name, an email or a phone number, and how much tea they need. When you have them, call save_lead. Answer tea questions with the tools and stay in this step. If the customer does not want to go on, or wants something else, call go_back. |
| `collecting_complaint`  | `list_teas`, `look_up_tea` + `file_complaint`, `go_back`     | Collect a complaint: the order number (like LK-1001) and what went wrong. When you have both, call file_complaint. Answer tea questions with the tools and stay in this step. If the customer does not want to go on, or wants something else, call go_back.                  |

`lead_saved` from spec 006 is gone. A finished workflow goes back to `browsing`, and the **tool result tells the
model what to say** (`"tell_customer"`).

Everything lives in **one new file**: `projects/vanilla_agent/src/vanilla_agent/s06_support_agent.py`.
It starts as a copy of `s06_lead_agent.py`. Spec 006's file does not change.

## Sample run

Illustration only. The real model may take a different path and use different words.

```text
$ uv run python -m vanilla_agent.s06_support_agent
Leaf & Kettle agent (leads and complaints). Type /quit to leave.
you: I want to buy tea in bulk
--- round 1 (step: browsing) ---
model asks:  start_lead {"interest":"bulk tea"}
tool result: {"ok": true}
step: browsing → collecting_lead
--- round 2 (step: collecting_lead) ---
answer (2 rounds): Great! What's your name, an email or phone number, and how much tea do you need?
you: which teas do you have?
--- round 1 (step: collecting_lead) ---
model asks:  list_teas {}                                    ← Finding 2 fixed: a look tool in every step
tool result: ["green", "black", "oolong"]
--- round 2 (step: collecting_lead) ---
answer (2 rounds): Green, black and oolong. Which one, and how much?
you: actually, never mind. My last order LK-1042 arrived broken
--- round 1 (step: collecting_lead) ---
model asks:  go_back {"reason":"wants to complain instead"}  ← Finding 1 fixed: "never mind" is now an event
tool result: {"ok": true}
step: collecting_lead → browsing
--- round 2 (step: browsing) ---
model asks:  start_complaint {"about":"order arrived broken"}
tool result: {"ok": true}
step: browsing → collecting_complaint
--- round 3 (step: collecting_complaint) ---
model asks:  file_complaint {"order_number":"LK-1042","problem":"arrived broken"}
tool result: {"ticket": "T-0001", "tell_customer": "Give them ticket T-0001. Say sorry, and that we will reply within two days."}
step: collecting_complaint → browsing
--- round 4 (step: browsing) ---
answer (4 rounds): I'm sorry your order arrived broken. Your ticket is T-0001. We'll reply within two days.
you: /quit
```

## States and transitions

| From                     | Event (a tool that worked) | To                       |
| ------------------------ | -------------------------- | ------------------------ |
| `browsing`             | `start_lead`             | `collecting_lead`      |
| `browsing`             | `start_complaint`        | `collecting_complaint` |
| `collecting_lead`      | `save_lead`              | `browsing`             |
| `collecting_lead`      | `go_back`                | `browsing`             |
| `collecting_complaint` | `file_complaint`         | `browsing`             |
| `collecting_complaint` | `go_back`                | `browsing`             |

Every other (step, tool) pair does **not** move the step. A tool that returns an `"error"` never moves it.
No final step: the chat ends with `/quit`, not with a step.

## Must do

**The tables (the rulebook)**

- [ ] `START = "browsing"`.
- [ ] `ALWAYS_TOOLS = ["list_teas", "look_up_tea"]`: the **look tools**, listed once.
- [ ] `STEP_TOOLS` holds only the **action tools** of each step, as in the table above.
- [ ] `tools_for(step)` returns `ALWAYS_TOOLS + STEP_TOOLS[step]`. A and B both use it.
- [ ] `STEP_PROMPTS` and `MOVES` as in the tables above. They are the only place the rules live.

**The tools**

- [ ] `list_teas`, `look_up_tea`, `start_lead`: the same as spec 006.
- [ ] `start_complaint(about)` and `go_back(reason)`: **signal tools**. They save nothing and return `'{"ok": true}'`.
- [ ] `save_lead(name, email, phone, quantity)`: email **or** phone (Finding 3). All four are strings, and an empty
  string means "not given". Checks, in this order (each failure is an error result, and nothing is saved):
  - `name` or `quantity` empty → `Missing: <field>. Ask the customer for it.`
  - `email` and `phone` both empty → `Missing: an email or a phone number. Ask the customer for one of them.`
  - `email` given but without `@` → `That email looks wrong. Ask the customer again.`
  - `phone` given but with fewer than 7 digits → `That phone number looks wrong. Ask the customer again.`
  - otherwise append `{"name", "email", "phone", "quantity"}` (stripped) to `LEADS_FILE` and return
    `{"saved": true, "tell_customer": "Thank them. Say our sales team will contact them within one day."}`
- [ ] `file_complaint(order_number, problem)`:
  - the order number is stripped and upper-cased, so `lk-1042` becomes `LK-1042`.
    It must be `LK-` and exactly 4 digits (option A: **the format only**). If not →
    `That order number looks wrong. It looks like LK-1001. Ask the customer again.`
  - `problem` empty → `Missing: problem. Ask the customer what went wrong.`
  - otherwise the ticket is `T-` + (lines already in `COMPLAINTS_FILE` + 1), with 4 digits (`T-0001`, `T-0002`, ...).
    Append `{"ticket", "order_number", "problem"}` to `COMPLAINTS_FILE` and return
    `{"ticket": "T-0001", "tell_customer": "Give them ticket T-0001. Say sorry, and that we will reply within two days."}`
- [ ] `LEADS_FILE = Path("data/leads.jsonl")`, `COMPLAINTS_FILE = Path("data/complaints.jsonl")`: module settings,
  so tests can point them at a temporary folder. `data/` is already in `.gitignore`.
- [ ] Strict schemas for all seven tools. `TOOLS` holds all seven; the step decides which are sent.

**The loop (A, B, C)**

- [ ] **A:** each round sends only `tools_for(step)`, and `instructions = INSTRUCTIONS + " " + STEP_PROMPTS[step]`.
- [ ] **B (the loophole fix, Finding 5):** a call runs only if its tool is in `tools_for(step)` (the step the model
  saw) **and** in `tools_for(state["step"])` (the step now). Otherwise its result is
  `'{"error": "<tool> is not allowed in step <current step>"}'`.
- [ ] **C:** the same as spec 006.
- [ ] The section 4 guards stay: `MAX_ROUNDS = 5` with `LIMIT_MESSAGE`, and `run_tool`'s safety net.

**The chat**

- [ ] The same as spec 006: one `state` in `main`, `--- round N (step: ...) ---`, UTF-8 screen, `/quit`,
  `main(input_fn=input, client=None)`. The welcome line says `(leads and complaints)`.
- [ ] Run it with `uv run python -m vanilla_agent.s06_support_agent`.

**The code stays short and plain:** about 240 lines, readable top to bottom. New parts are marked `# NEW`.

**Tests** (`test_s06_support_agent.py`. Fake client, $0, the same result every time. Both data files point at `tmp_path`.)

- [ ] **The loophole first:** two `save_lead` calls in one reply → **one** line saved, and the second call gets
  `not allowed in step browsing`. Shown failing first, then fixed (see the plan).
- [ ] Also from the B fix: `go_back` and `start_complaint` in one reply → `go_back` moves to `browsing`, and
  `start_complaint` is blocked (the model did not see it). The step is `browsing`.
- [ ] A: each of the 3 steps sends exactly `tools_for(step)` and its own step prompt. Both look tools are in every step.
- [ ] `start_complaint` → `collecting_complaint`. `file_complaint` with good details → line saved, ticket `T-0001`,
  step `browsing`. A second complaint gets `T-0002`.
- [ ] `file_complaint` refuses `1042`, `LK-12`, `LK-12345` and an empty problem: error, nothing saved, step stays.
  `lk-1042` is accepted and saved as `LK-1042`.
- [ ] `save_lead`: phone only → saved; email only → saved; neither → error; bad email → error; phone `abc` → error.
  A saved lead moves the step to `browsing`, and the result has `tell_customer`.
- [ ] `go_back` from each collecting step → `browsing`. `go_back` in `browsing` is blocked (not in its tools).
- [ ] The switch in one message: `go_back`, then `start_complaint`, then text → 3 rounds, ends in `collecting_complaint`.
- [ ] After a lead is saved, a complaint can start (the hub works both ways).
- [ ] The step carries across messages in `main`.
- [ ] The round limit still works, and the step it reached is kept.
- [ ] No drift in the tables: every step has a prompt; every tool in `ALWAYS_TOOLS` and `STEP_TOOLS` is in `TOOLS` and
  `TOOL_FUNCTIONS`; every move starts from a step where its tool is allowed, and ends at a real step;
  every step can be reached from `START`; **and `START` can be reached from every step (no dead ends, rule 5)**.
- [ ] A cp1252 screen does not crash on the `→`.
- [ ] Real API (skipped without `OPENAI_API_KEY`), 2 tests:
  - one message, "My order LK-1042 arrived broken, the box was crushed" → one complaint line with `T-0001`, step `browsing`.
  - "I want to buy tea in bulk", then "never mind, I don't want to buy" → step `browsing`, no lead saved. (Finding 1.)

## Nice to have

- None. Kept small on purpose.

## Not in this version (out of scope)

- **Pausing a workflow and coming back to it** (a stack of steps). The half-finished workflow is dropped.
- **Keeping half-collected details in the state** (custom state fields, section 7). They stay in the history only.
- **Checking that an order really exists.** Option A: the format only. Any `LK-` + 4 digits is accepted.
- **Checking the answer text.** The model may not repeat the ticket number word for word. We control actions, not words.
- **Full email and phone checks.** Only "has an `@`" and "at least 7 digits".
- Saving the step across restarts (section 13). API errors, the growing history, streaming (as in section 4).

## Parts we will use

| Part           | Choice                                                                                                                                                   | Why                                                 |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| Model provider | OpenAI `gpt-6-luna`, Responses API                                                                                                                     | Same as sections 1-6.                               |
| Library        | `openai`, `python-dotenv`, and `pathlib` / `json` / `re` from Python                                                                           | "By hand first".                                    |
| Tools          | 2 look tools (every step) + 5 action tools: `start_lead`, `start_complaint`, `go_back` (signals), `save_lead`, `file_complaint` (write a file) | Rule 3: look tools everywhere, action tools locked. |
| State          | `{"step": ..., "history": [...]}`, owned by `main`                                                                                                   | Same as spec 006.                                   |
| Storage        | `data/leads.jsonl`, `data/complaints.jsonl`, git-ignored                                                                                             | Easy to open and read.                              |
| Model in tests | the fake client, `make_response`, `make_tool_calls`                                                                                                  | No new fixtures needed.                             |

## What the docs say

- [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling): with `strict: true`,
  every parameter must be listed in `required`. An "optional" value must still be sent. We use an **empty string**
  for "not given" (the guide also shows a `null` type). A string is simpler to check with `.strip()`.
- `tools` and `instructions` are parameters of each `responses.create` call (checked in spec 006 with a real call).
  So each round can send a different tool list.
- Lesson 06: Findings 1-5 and "How to design a step machine" (the hub, look tools vs action tools, no dead ends).

## Concerns

1. **A switch now costs an extra round.** The B fix blocks a tool the model did not see. So if the model sends
   `go_back` and `start_complaint` together, the second is blocked, and it must try again next round. The sample switch
   uses 4 of the 5 rounds. If real chats hit the limit, we raise `MAX_ROUNDS` to 6. That would be a finding, not a bug.
2. **The model may call `go_back` too easily**, for example on a tea question during a lead. The step prompt says
   "stay in this step", and the look tools are there, so it should not need to. The real tests will show it.
3. **Ticket numbers come from counting lines in the file.** Delete the file and they start again at `T-0001`.
   Two chats running at once could get the same number. Fine for learning. A real shop uses a database.
4. **Option A accepts any well-formed number**, even an order that never existed. You chose this to keep it simple.
5. **`tell_customer` guides, it does not force.** Like a step prompt, it is a request to the model, not a rule.
6. **About 150 lines repeat `s06_lead_agent.py`.** On purpose, so you can compare the files side by side.
