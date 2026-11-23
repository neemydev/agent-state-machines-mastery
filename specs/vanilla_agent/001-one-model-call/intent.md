# Intent: one model call

**Status:** Approved  <!-- Draft → Approved -->
**Author:** neemydev
**Date:** 2026-11-23
**Lesson:** [lessons/01-one-model-call.md](../../../lessons/01-one-model-call.md) · [GPT-6 Luna model page](https://developers.openai.com/api/docs/models/gpt-6-luna)

> Stage 1 — PLAN. Written in the user's own words. No technical design here.

## Problem
Two things are not clear to me yet: **how history works** and **what comes back** from a model call.
I want to see them, not just read about them.

## What I want (the outcome)
- **A small chat in the terminal.** I type a message, the tea shop agent answers.
  It remembers what I said earlier in the same chat.
- **A "show me everything" view.** After each turn I can see:
  - every output item in the reply (for example `reasoning` and `message`),
  - `output_text`, `status` and the token counts in `usage`,
  - the full history list, so I can watch it grow turn by turn.

## What I want to learn
- **What is inside a reply:** the output items, `output_text`, `status` and `usage`.
- **Why `input_tokens` grows every turn**, and what that means for cost.
- **How to test model code without a real model**, using a fake model,
  so the tests are free and give the same result every time.

## Limits (constraints)
- **Provider and model:** OpenAI, `gpt-6-luna`, through the Responses API.
- **Libraries:** only `openai` and `python-dotenv`. No LangChain yet ("by hand first").
- **Cost:** tests use a fake model and cost $0. Only the chat I run myself spends money.
- **Real-API test:** one optional test that makes a real call. It is skipped when `OPENAI_API_KEY` is missing.
- **History:** kept in memory only. It is lost when the chat ends.
- **Tools:** none yet. They come in section 2.
- **Running example:** a made-up tea shop, "Leaf & Kettle", selling green, black and oolong teas.
  In this spec the shop only sets the `instructions` text.

## Open questions
- None from me. The spec will confirm the exact field names (`status`, `incomplete_details`, `usage`) from the docs.
