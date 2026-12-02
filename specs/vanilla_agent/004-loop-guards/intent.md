# Intent: loop guards

**Status:** Approved  <!-- Draft → Approved -->
**Author:** neemydev
**Date:** 2026-11-29
**Lesson:** [lessons/04-where-the-loop-hurts.md](../../../lessons/04-where-the-loop-hurts.md)

> Stage 1 — PLAN. Written in the user's own words. No technical design here.

## Problem
The spec 003 agent trusts the model and the tools completely. `while True` can loop forever, and every round costs money.
A tool error, like `look_up_tea("jasmine")`, crashes the whole chat and the history is lost.
In my real test the model was careful, so nothing broke. But that was the model being careful, not my code being safe.

## What I want (the outcome)
I start `uv run python -m vanilla_agent.guarded_agent`. It is the same chat as spec 003, with guards added.
- If the agent needs more than 5 rounds, it stops and says it could not finish. The chat keeps going, and the history is kept.
  I see `answer (5 rounds, limit reached): Sorry, I could not finish that...`.
- If the model asks for a tea we do not sell, the tool answers with a helpful error, and the model recovers.
- A third tool, `check_delivery`, is broken on purpose (like a delivery service that is down).
  When I ask "Can you deliver to LS1?", I see the error caught and sent to the model, and the model tells me
  it cannot check delivery right now. **The chat does not crash.**
- Spec 003's `agent_loop.py` stays as it is, so I can compare the two files.

## What I want to learn
- How a round limit works: a `for` loop with a maximum instead of `while True`.
- How to send a tool error back to the model as a normal tool result, so it can recover.
- The two kinds of error: expected (a wrong tea name, checked inside the tool) and unexpected
  (anything else, caught by a safety net around every tool run).
- Why the error text sent to the model should be short and safe, not the full error message.
- How many edits one new tool takes, so I feel why frameworks build tool schemas for you.

## Limits (constraints)
- **Simple code.** One new file, `guarded_agent.py`, readable top to bottom. Spec 003's file does not change.
- **Provider and model:** OpenAI, `gpt-6-luna`, Responses API. Libraries: `openai` and `python-dotenv` only.
- **Round limit:** `MAX_ROUNDS = 5`. When it is hit, a polite answer, and the chat continues.
- **Both error guards:** a check inside `look_up_tea`, and a safety net in the loop.
- **Three tools:** `list_teas`, `look_up_tea`, and `check_delivery` (always fails, on purpose).
- **Not fixed here:** the growing history, and API errors (no internet, wrong key). Frameworks handle these later.
- **Tests:** short tests with the fake client ($0). One real-API test, skipped when there is no key.

## Open questions
- None.
