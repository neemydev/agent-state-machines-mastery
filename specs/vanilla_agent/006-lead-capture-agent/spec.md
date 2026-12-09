# Spec: lead capture agent

**Status:** Approved  <!-- Draft → Approved -->
**Date:** 2026-12-08
**Built from:** [intent.md](intent.md) (Approved)

> Stage 2 — DESIGN. What the agent must do and how it should behave.

## The big picture (diagram)

```text
main()
  state = {"step": "browsing", "history": []}         ← set ONCE when the chat starts; kept across messages
  │
  ├─ you: question → state["history"].append(user)
  │     answer, rounds = run_agent(client, state)
  │                         │
  │                         │  for rounds in 1..MAX_ROUNDS:                       (guard 1, from section 4)
  │                         │     step = state["step"]                             ← the step the model will see
  │                         │     print "--- round N (step: <step>) ---"
  │                         │  A  tools = only STEP_TOOLS[step]; instructions = INSTRUCTIONS + STEP_PROMPTS[step]
  │                         │     create(...) → history += response.output
  │                         │     no function_call items? → return (text, rounds)
  │                         │     for each call:
  │                         │  B     call.name not in STEP_TOOLS[step]? → error result "not allowed in step <step>"
  │                         │        else result = run_tool(call)                  (guard 2, from section 4)
  │                         │  C          no "error" in result and MOVES has (current step, tool)?
  │                         │                → move the step, print "step: old → new"
  │                         │        history.append(function_call_output)
  │                         ▼  (limit) history.append(assistant LIMIT_MESSAGE) → return
  │     print "answer (N rounds): ..."
  └─ next question: the SAME state, so the step carries on
```

The state machine:

```text
browsing ──start_lead OK──▶ collecting_lead ──save_lead OK──▶ lead_saved
```

| Step | Tools sent (A) | Step prompt |
|---|---|---|
| `browsing` (start) | `list_teas`, `look_up_tea`, `start_lead` | Answer questions about our teas. If the customer wants to buy in bulk or wholesale, call start_lead. |
| `collecting_lead` | `look_up_tea`, `save_lead` | Ask for their name, email and how much tea they need. When you have all three, call save_lead. |
| `lead_saved` | `list_teas`, `look_up_tea` | The lead is saved. Thank them, and say our team will email them within one day. Keep helping with questions. |

Everything lives in **one new file**: `projects/vanilla_agent/src/vanilla_agent/s06_lead_agent.py`.
It starts as a copy of `s04_guarded_agent.py`. Section 4's file does not change.

## Sample run

Illustration only. The real model may take a different path and use different words.

```text
$ uv run python -m vanilla_agent.s06_lead_agent
Leaf & Kettle agent (lead capture). Type /quit to leave.
you: Hi, how are you?
--- round 1 (step: browsing) ---
answer (1 rounds): Hi! I'm well, thanks. How can I help with your tea today?
you: Show me all the products you have
--- round 1 (step: browsing) ---
model asks:  list_teas {}
tool result: ["green", "black", "oolong"]
--- round 2 (step: browsing) ---
answer (2 rounds): We sell green, black and oolong tea.
you: I want to buy teas in bulk
--- round 1 (step: browsing) ---
model asks:  start_lead {"interest":"bulk tea"}
tool result: {"ok": true}
step: browsing → collecting_lead
--- round 2 (step: collecting_lead) ---
answer (2 rounds): Great! What's your name, email address, and how much tea do you need?
you: Sam, sam.at.example, 20 kg green
--- round 1 (step: collecting_lead) ---
model asks:  save_lead {"name":"Sam","email":"sam.at.example","quantity":"20 kg green"}
tool result: {"error": "That email looks wrong. Ask the customer again."}
--- round 2 (step: collecting_lead) ---
answer (2 rounds): Sorry, that email doesn't look right. Could you check it?
you: sam@example.com
--- round 1 (step: collecting_lead) ---
model asks:  save_lead {"name":"Sam","email":"sam@example.com","quantity":"20 kg green"}
tool result: {"saved": true}
step: collecting_lead → lead_saved
--- round 2 (step: lead_saved) ---
answer (2 rounds): Thanks, Sam! Our team will email you within one day.
you: /quit
```

## States and transitions
| From | Event (a tool that worked) | To |
|---|---|---|
| `browsing` | `start_lead` | `collecting_lead` |
| `collecting_lead` | `save_lead` | `lead_saved` |

Every other (step, tool) pair does **not** move the step. A tool that returns an `"error"` never moves it.
`lead_saved` has no move out (and no `save_lead`), so a lead is saved once per chat.

## Must do

**The tables (the rulebook)**
- [ ] `START = "browsing"`. `STEP_TOOLS`, `STEP_PROMPTS` and `MOVES` as in the tables above. They are the only place the rules live.

**The tools**
- [ ] `list_teas` and `look_up_tea`: the same as section 4 (with the "We do not sell ..." check).
- [ ] `start_lead(interest)`: a **signal tool**. It saves nothing and returns `'{"ok": true}'`.
- [ ] `save_lead(name, email, quantity)`:
  - any field empty (after stripping spaces) → `'{"error": "Missing: <field>. Ask the customer for it."}'`, nothing saved
  - email without `@` → `'{"error": "That email looks wrong. Ask the customer again."}'`, nothing saved
  - otherwise append one JSON line `{"name", "email", "quantity"}` to `LEADS_FILE` (create the folder if needed)
    and return `'{"saved": true}'`
- [ ] `LEADS_FILE = Path("data/leads.jsonl")`, a module setting, so tests can point it at a temporary folder.
- [ ] `check_delivery` from section 4 is **not** included. It was only there to show the safety net.
- [ ] Strict schemas for all four tools. `TOOLS` holds all four; the step decides which are sent.

**The loop (A, B, C)**
- [ ] **A:** each round sends only `STEP_TOOLS[step]` schemas, and `instructions = INSTRUCTIONS + " " + STEP_PROMPTS[step]`.
- [ ] **B:** a call whose name is not in `STEP_TOOLS[step]` (the step at the **start** of the round) is not run.
      Its result is `'{"error": "<tool> is not allowed in step <step>"}'`.
- [ ] **C:** after a tool runs with no `"error"` in its result, if `MOVES` has `(current step, tool)`, the step moves
      and the screen shows `step: <old> → <new>`.
- [ ] The section 4 guards stay: `MAX_ROUNDS = 5` with `LIMIT_MESSAGE`, and `run_tool`'s safety net.

**The chat**
- [ ] `state = {"step": START, "history": []}` is made once in `main`. `run_agent(client, state)` changes it in place.
- [ ] Each round prints `--- round N (step: <step>) ---`.
- [ ] `main` writes UTF-8 to the screen (the `→` would crash piped output on Windows, like section 5).
- [ ] `main(input_fn=input, client=None)`, `/quit`, and `answer (N rounds[, limit reached]): ...` as in section 4.
- [ ] Run it with `uv run python -m vanilla_agent.s06_lead_agent`.

**Privacy**
- [ ] `data/` is added to `.gitignore`, so saved leads are never committed.

**The code stays short and plain:** about 180 lines, readable top to bottom. New parts are marked `# STEP A/B/C`.

**Tests** (fake client, $0, the same result every time; `LEADS_FILE` points at pytest's `tmp_path`)
- [ ] The first step: a new chat starts in `browsing`, and round 1 sends exactly `list_teas`, `look_up_tea`, `start_lead`,
      with the browsing step prompt in `instructions`.
- [ ] Normal chat: `list_teas` runs and the step stays `browsing`.
- [ ] `start_lead` moves to `collecting_lead`, and the **next round of the same question** sends `look_up_tea`, `save_lead`
      with the collecting step prompt.
- [ ] `save_lead` with good details: one line in the leads file, and the step moves to `lead_saved`.
- [ ] `save_lead` with a bad email, and with an empty field: an error result, nothing saved, step stays `collecting_lead`.
- [ ] Blocked (B): `save_lead` asked for in `browsing` → `not allowed` error, nothing saved, step stays `browsing`.
- [ ] Round-start step: `start_lead` and `save_lead` in **one** reply → `start_lead` moves the step, `save_lead` is still blocked.
- [ ] No double save: `lead_saved` does not send `save_lead`.
- [ ] The step carries across messages: in `main`, message 1 moves to `collecting_lead`, and message 2's first call
      already sends the `collecting_lead` tools.
- [ ] The round limit still works, and the step it reached is kept.
- [ ] No drift in the tables: every step has a prompt; every tool in `STEP_TOOLS` is in `TOOLS` and `TOOL_FUNCTIONS`;
      every move starts from a step where its tool is allowed, and ends at a real step; every step can be reached from `START`.
- [ ] A cp1252 screen does not crash on the `→` (Windows piped output).
- [ ] `.gitignore` lists `data/`.
- [ ] Real API (skipped without `OPENAI_API_KEY`): a 2-message chat ("I want to buy teas in bulk", then
      "I'm Sam Test, sam@example.com, 20 kg of green tea") ends in `lead_saved`, with one lead line holding `sam@example.com`.

## Nice to have
- None. Kept small on purpose.

## Not in this version (out of scope)
- **A way back** (`cancel_lead`). On purpose: we test the weak spots first, then fix them in a follow-up spec.
- **Checking the answer text.** The model can still *say* "saved" before it is. We control actions, not words.
- **Saving the step across restarts.** Section 13 (checkpointer).
- **Full email validation.** Only "has an `@`". Real checks are a later detail.
- **The `interest` from `start_lead`** is not saved with the lead. It stays in the history only.
- API errors (no internet, wrong key), the growing history, streaming. As in section 4.

## Parts we will use
| Part | Choice | Why |
|---|---|---|
| Model provider | OpenAI `gpt-6-luna`, Responses API | Same as sections 1-5. |
| Library | `openai`, `python-dotenv`, and `pathlib` / `json` from Python | "By hand first". |
| Tools | `list_teas`, `look_up_tea`, `start_lead` (signal), `save_lead` (writes a file) | Free chat plus a locked lead flow. |
| State | `{"step": ..., "history": [...]}`, owned by `main` | The step and the history live together across messages. Section 7's LangGraph state has the same shape. |
| Storage | `data/leads.jsonl`, git-ignored | Survives a restart; easy to open and read. |
| Model in tests | the fake client, `make_response`, `make_tool_calls` | No new fixtures needed. |

## What the docs say
- [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling):
  `tools` and `instructions` are parameters of each `responses.create` call, so each call can send different ones.
- **Checked by a real call (2026-12-08):** call 1 sent `[list_teas, start_lead]`; the model called `start_lead`.
  Call 2 sent only `[save_lead]`, while the history still held the `start_lead` call and its output. The API **accepted** it
  (`status: completed`), and the model followed the new step prompt at once:
  "Great! What's your name, email address, and how much tea do you need?"
- No `step` ever sends an empty `tools` list, so we do not depend on how the API handles one.
- Lesson 05 and 06: the 3 places (A, B, C); "the step prompt guides, the tool filter enforces".

## Concerns
1. **The real model decides what a lead is.** It may call `start_lead` too early (a price question) or too late
   (after asking itself). The real test uses a clear message ("buy teas in bulk"). Odd cases are for the weak-spot spec.
2. **The real test needs the model to collect all three fields from one message.** If it asks a follow-up question
   instead of calling `save_lead`, the test fails. That is a prompt finding, not a code bug. The message gives all three fields.
3. **`data/leads.jsonl` is relative to where you run the command.** Run from the repo root, as with every other script.
4. **About 100 lines repeat `s04_guarded_agent.py`.** On purpose, so you can compare the files side by side.
