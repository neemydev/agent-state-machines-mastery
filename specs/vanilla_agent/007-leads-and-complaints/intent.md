# Intent: leads and complaints

**Status:** Draft  <!-- Draft → Approved -->
**Author:** neemydev
**Date:** 2026-12-09
**Lesson:** [lessons/06-state-machine-controls-an-agent.md](../../../lessons/06-state-machine-controls-an-agent.md) (section "What we found when testing")

> Stage 1 — PLAN. Written in the user's own words. No technical design here.
> **Still a draft:** two questions at the bottom must be answered before approval.

## Problem
I tested spec 006's lead agent for real and found weak spots:
- When I said "I don't want to buy this", the model said nothing was submitted, but the step stayed `collecting_lead`.
  There is no way back, because the state machine only hears tool calls, not words.
- In `collecting_lead`, the agent had no `list_teas`, so "what teas do you sell?" only worked from old history.
- "I don't have any email" was a dead end. A buyer of 25 kg was lost.
- If a customer starts a bulk order and then wants to complain about an old order, there is nowhere to go.
- Two `save_lead` calls in one reply would save the lead twice (found by reading the code).

I also want the agent to handle **complaints**: ask for the order number and what went wrong, log the complaint,
and tell the customer their ticket number.

## What I want (the outcome)
I start `uv run python -m vanilla_agent.s06_support_agent` and:
- Chat normally about teas.
- Ask to buy in bulk → it collects my name, my email **or** phone, and how much → saves the lead.
- Say "never mind" while it collects → it goes back to normal chat, and the step shows `browsing` again.
- Say "my last order arrived broken" → it asks for my order number and what went wrong → logs the complaint →
  tells me my ticket number, like `T-0001`.
- Switch from a bulk order to a complaint in the middle → it goes back to `browsing` and then starts the complaint,
  in one message.
- After any flow finishes, I can start the other one.

## What I want to learn
- How a **hub** step (`browsing`) lets the customer change their mind, and still keeps every move in the rulebook.
- Why "fully dynamic" (the model picks any step) would throw away the rules.
- How to close the double-call loophole: a tool must be allowed in the step the model saw **and** the step we are in now.
- How a tool result can tell the model what to say (a ticket number), so we need fewer steps.

## Limits (constraints)
- **Simple code.** One new file, `s06_support_agent.py`, built on `s06_lead_agent.py`. Spec 006's file does not change.
- **Provider and model:** OpenAI, `gpt-6-luna`, Responses API. Libraries: `openai` and `python-dotenv` only.
- **Three steps (hub design):** `browsing` (the hub and first step), `collecting_lead`, `collecting_complaint`.
  - `browsing` → `collecting_lead` via `start_lead`; → `collecting_complaint` via `start_complaint`.
  - Both collecting steps go back to `browsing` via `go_back`, or when their save/file tool works.
  - `collecting_lead` also gets `list_teas` (finding 2).
- **A lead needs a name, an email OR a phone, and a quantity.** Saved to `data/leads.jsonl`.
- **A complaint needs an order number and what went wrong.** Logged to `data/complaints.jsonl` with a ticket number
  (`T-0001`, `T-0002`, ...). The tool result gives the ticket number to the model.
- **Fix the double-call loophole**, starting with a failing test.
- **Not in scope:** pausing one flow and coming back to it later (needs a stack); keeping half-collected details in
  the state (custom state fields, from section 7).
- **Tests:** short tests with the fake client ($0). Real-API tests are skipped when there is no key.

## Open questions (answer these before approval)
1. **Is the hub design OK?** Three steps, a `go_back` tool, and finished flows returning to `browsing`.
   (Claude recommends yes. Details and the 3 options: lesson 06, "Finding 4".)
2. **How should `file_complaint` check the order number?**
   - **A.** The format only: `LK-` followed by 4 digits, like `LK-1001`.
   - **B.** It must be a real order in a small made-up list (Claude recommends B), so the model can say
     "I'm sorry your green tea arrived damaged".
