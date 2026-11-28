# Intent: one tool call

**Status:** Approved  <!-- Draft → Approved -->
**Author:** neemydev
**Date:** 2026-11-27
**Lesson:** [lessons/02-one-tool-call.md](../../../lessons/02-one-tool-call.md) · [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling)

> Stage 1 — PLAN. Written in the user's own words. No technical design here.

## Problem
Spec 001 made a chat with memory, not an agent. The model can only talk. It cannot get real data,
like our tea prices. I want to see how a model uses a tool: it asks, my code runs the function,
and the model answers with the result.

## What I want (the outcome)
I run one question, for example "How much is your oolong?", and I see each step printed:
- the model asks for a tool, with its name and arguments,
- my code runs the tool and gets the result,
- the model answers using that result.

## What I want to learn
- What a `function_call` item looks like: `name`, `arguments` (a JSON string) and `call_id`.
- How the result goes back: a `function_call_output` item with the same `call_id`.
- Why the model's `function_call` item must be in the history before its result.
- Where "one round of tool calls" stops working, so I understand why section 3 needs a loop.

## Limits (constraints)
- **Simple code.** One small file that I can read top to bottom. No views, flags or extra error handling.
- **Provider and model:** OpenAI, `gpt-6-luna`, Responses API. Libraries: `openai` and `python-dotenv` only.
- **One tool:** `look_up_tea`, reading a made-up catalog of the Leaf & Kettle tea shop.
- **Exactly one round of tool calls.** The weakness stays visible on purpose. Section 3 fixes it.
- **Tests:** short tests with the fake client ($0). One real-API test, skipped when there is no key.
- **No streaming yet.** Live status messages ("Checking the tea catalog...") are a side task after section 3.

## Open questions
- None.
