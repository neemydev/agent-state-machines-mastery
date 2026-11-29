# Intent: agent loop

**Status:** Approved  <!-- Draft → Approved -->
**Author:** neemydev
**Date:** 2026-11-28
**Lesson:** [lessons/03-agent-loop.md](../../../lessons/03-agent-loop.md) · [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling)

> Stage 1 — PLAN. Written in the user's own words. No technical design here.

## Problem
Spec 002 always makes exactly two model calls. If the model needs no tool, the second call is wasted.
If the model must see one result before it knows what to ask next, our code never runs that second
request, and the answer comes back empty. My code decides the steps, not the model. That is not an agent yet.

## What I want (the outcome)
I start a chat in the terminal with `uv run python -m vanilla_agent.agent_loop`.
- I type a question, for example "What's your cheapest tea that is in stock?"
- I see each round printed: `--- round 1 ---`, what the model asked for, and each tool result.
  Then round 2, and so on, until the model stops asking for tools.
- I see the answer and how many rounds it took, for example `answer (3 rounds): ...`.
- I can ask a follow-up, like "And is it in stock?", and the agent remembers what "it" means.
- I type `/quit` to leave.

## What I want to learn
- The agent loop: the model call and the tool runs inside a `while` loop.
- The stop rule: stop when the reply has **no** tool requests, not just when it has some text.
- How to pick the right function from the tool name, when there is more than one tool.
- That the model, not my code, decides how many rounds it needs.
- How memory (spec 001) and tools (spec 002) work together: one history holds my messages and every tool round,
  so later questions cost more input tokens.

## Limits (constraints)
- **Simple code.** One small file that I can read top to bottom.
- **Provider and model:** OpenAI, `gpt-6-luna`, Responses API. Libraries: `openai` and `python-dotenv` only.
- **Two tools:** `list_teas` and `look_up_tea`, on the made-up Leaf & Kettle catalog.
  No `enum` on the tea name, so the model must call `list_teas` first to learn the names.
- **The weak spots stay in, on purpose.** There is no step limit. An unknown tea name crashes the chat.
  Section 4 fixes both.
- **Tests:** short tests with the fake client ($0). One real-API test, skipped when there is no key.
- **No streaming yet.** Live status messages are a side task, after this section.

## Open questions
- None.
