# Intent: lead capture agent

**Status:** Approved  <!-- Draft → Approved -->
**Author:** neemydev
**Date:** 2026-12-08
**Lesson:** [lessons/06-state-machine-controls-an-agent.md](../../../lessons/06-state-machine-controls-an-agent.md)

> Stage 1 — PLAN. Written in the user's own words. No technical design here.

## Problem
My agent from section 4 sees every tool in every round. If I give it a `save_lead` tool, it could save a "lead"
from a hello, with made-up details, or save the same lead twice. A prompt line can ask it not to, but that is a request,
not a rule. I want normal chat about teas to keep working, and I want to capture a lead only when a customer
really wants to buy in bulk.

## What I want (the outcome)
I start `uv run python -m vanilla_agent.s06_lead_agent` and chat like this:
- "Hi, how are you?" → a normal answer.
- "Show me all the products you have" → the agent lists the teas.
- "I want to buy teas in bulk" → the agent asks for my name, email and how much tea I need.
- I give a bad email → it asks again. I give good details → it saves the lead and thanks me.
- "How much is oolong?" → normal chat again.

On screen I see the step for every round, like `--- round 1 (step: browsing) ---`, and each move,
like `step: browsing → collecting_lead`. If the model asks for a tool that is not allowed in this step, I see it blocked.
After the chat, I can open `data/leads.jsonl` and see the saved lead.

## What I want to learn
- How a `step` field picks the tools and the prompt for each model call.
- How a tool call becomes an event that moves the step, and why only my code moves it.
- What a signal tool is (`start_lead`).
- Why hiding a tool is stronger than a prompt line, and why there is still a second check.
- How the step carries across messages, in one state dict with the history.
- Where this state machine has weak spots, so I can test them and fix them next.

## Limits (constraints)
- **Simple code.** One new file, `s06_lead_agent.py`, built on `s04_guarded_agent.py`. Section 4's file does not change.
- **Provider and model:** OpenAI, `gpt-6-luna`, Responses API. Libraries: `openai` and `python-dotenv` only.
- **Three steps:** `browsing` (first step) → `collecting_lead` → `lead_saved`.
- **A lead has three fields:** name, email, quantity. Before saving: the email has an `@`, and no field is empty.
- **Saved to `data/leads.jsonl`**, one line per lead. `data/` goes in `.gitignore`. Tests use a temporary folder.
- **No way back yet.** The customer cannot cancel in `collecting_lead`. On purpose: we test the weak spots first,
  then fix them in a follow-up spec.
- **The guards from section 4 stay:** the round limit, and tool errors sent back to the model.
- **Tests:** short tests with the fake client ($0). One real-API test, skipped when there is no key.

## Open questions
- None.
