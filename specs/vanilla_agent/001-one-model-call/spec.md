# Spec: one model call

**Status:** Approved  <!-- Draft → Approved -->
**Date:** 2026-11-23
**Built from:** [intent.md](intent.md) (Approved)

> Stage 2 — DESIGN. What the agent must do and how it should behave.

## The big picture (diagram)

```text
 you type a line
       │
       ▼
 ┌──────────────┐   1. append {"role": "user", ...} to history
 │  chat loop   │   2. call the model with the WHOLE history
 │  (terminal)  │   3. if the call worked: append ALL response.output items
 └──────┬───────┘   4. print the answer, then the "show me everything" view
        │
        ▼
 ┌──────────────┐        client.responses.create(
 │ ChatSession  │──────►     model="gpt-6-luna",
 │  .history    │            instructions=<tea shop text>,
 │  .send(text) │            input=history,
 └──────────────┘            max_output_tokens=..., reasoning={"effort": "low"})
        ▲
        │ in tests, a FAKE client takes the real client's place:
        │ same .responses.create(...) shape, canned replies, and it
        │ records every request so tests can check what was sent
```

The **history list is the agent's memory**. `ChatSession` owns it. Nothing else changes it.

## Sample run

Illustration only. Real ids, text and numbers will differ.

```text
$ uv run python -m vanilla_agent.chat
Leaf & Kettle support. Type /quit to leave.

you> Hi, I'm Priya. Do you sell oolong?
agent> Hi Priya! Yes, we sell two oolongs: ...

── reply ──────────────────────────────
output items:
  [0] reasoning  id=rs_...   (hidden, no text)
  [1] message    id=msg_...  role=assistant
      text: "Hi Priya! Yes, we sell two oolongs: ..."
status: completed
usage:  input=58  output=91 (reasoning=40)  total=149
── history (3 entries) ────────────────
  [0] user       "Hi, I'm Priya. Do you sell oolong?"
  [1] reasoning  (hidden)
  [2] assistant  "Hi Priya! Yes, we sell two oolongs: ..."

you> What was my name again?
agent> Your name is Priya.

── reply ──────────────────────────────
...
usage:  input=160  output=30 (reasoning=12)  total=190     ← input grew: the history was resent
── history (6 entries) ────────────────
  ...
```

## States and transitions
None yet. State machines start in section 5.

## Must do

**The chat**
- [ ] `uv run python -m vanilla_agent.chat` starts a terminal chat with the Leaf & Kettle tea shop agent.
- [ ] The agent remembers earlier turns of the same chat, because every call sends the whole history.
- [ ] `/quit` (or Ctrl+C or Ctrl+D) ends the chat cleanly, with no traceback.
- [ ] An empty line is ignored. No model call is made for it.

**History (`ChatSession`)**
- [ ] Each turn appends `{"role": "user", "content": <text>}`, then calls the model with the whole history.
- [ ] After a successful call, it appends **all** items from `response.output`, not only the text.
  This follows OpenAI's docs: reasoning items must go back too.
- [ ] **If a call fails, the history is unchanged.** The failed user message is removed again.
  Otherwise the next call would send a user message with no answer after it.
- [ ] The tea shop text is sent as `instructions` on **every** call. It is not stored in the history.

**The "show me everything" view** (printed after every reply)
- [ ] Every output item: its index, `type` and `id`. For a `message` item, also its role and text.
  A reasoning item is shown as "(hidden)" because its text is not returned.
- [ ] `status`. If it is not `completed`, print a clear warning with the reason
  (for example, the reply was cut off by `max_output_tokens`).
- [ ] `usage`: input tokens, output tokens, reasoning tokens, total.
- [ ] The full history list, one short line per entry, so you can watch it grow.
- [ ] Long texts are shortened in the view (for example, to 80 characters) so the screen stays readable.

**Errors and secrets**
- [ ] If `OPENAI_API_KEY` is missing, print "Set OPENAI_API_KEY in .env (copy .env.example)." and exit with code 1. No traceback.
- [ ] If a call fails (wrong key, rate limit, no network), print one short line naming the problem, and keep the chat running.
- [ ] The API key is never printed, logged or stored in the history.

**Tests**
- [ ] All tests except one use the **fake client**. They cost $0 and give the same result every time.
- [ ] Tests prove:
  - Call 2 sends call 1's user message **and** call 1's output items, in order.
  - `instructions` is sent on every call, and never appears in the history.
  - A failed call leaves the history unchanged.
  - The view shows each item type, the `status` warning and the `usage` numbers.
  - A missing key gives the friendly message and exit code 1.
- [ ] One real-API test makes a single small call to `gpt-6-luna`. It checks: `status == "completed"`,
  `output_text` is not empty, and `usage.input_tokens > 0`.
  It is **skipped** (not failed) when `OPENAI_API_KEY` is not set.

## Nice to have
- [ ] A `--quiet` flag that hides the "show me everything" view and prints only the answers.
- [ ] A `/history` command that prints the full history as JSON (`item.to_dict()`).

## Not in this version (out of scope)
- Tools and function calls (section 2).
- The agent loop (section 3).
- Saving history between runs (section 13).
- `previous_response_id` or the Conversations API. We keep the history ourselves on purpose.
- Streaming the answer word by word.
- LangChain or LangGraph.

## Parts we will use
| Part | Choice | Why |
|---|---|---|
| Model provider | OpenAI, `gpt-6-luna`, Responses API | The intent's choice. With Luna, Chat Completions allows tools only when reasoning is off. |
| Library | `openai` (latest is 3.57.0), `python-dotenv` | "By hand first". No frameworks. |
| Reasoning effort | `low` | Faster, cheaper chat replies. You still see reasoning tokens in `usage`. One constant, easy to change. |
| `max_output_tokens` | `4000` | Room for reasoning plus a short answer. One constant, easy to change. |
| Tools | none | Section 2. |
| State | one Python list, `ChatSession.history`, in memory | You can print it and see exactly what the model "remembers". |
| Model in tests | a fake client with the same `.responses.create(...)` shape | Free, the same result every time, and it records what was sent. |

## What the docs say
- [GPT-6 Luna model page](https://developers.openai.com/api/docs/models/gpt-6-luna):
  model ID `gpt-6-luna`. Responses and Chat Completions are both supported.
  "Chat Completions supports function calling only with `reasoning_effort` set to `none`."
  Reasoning effort: `none`, `low`, `medium` (default), `high`, `xhigh`, `max`. Price: $0.10 in / $0.50 out per 1M tokens.
- [Responses vs Chat Completions](https://developers.openai.com/api/docs/guides/responses-vs-chat-completions):
  Responses is recommended for all new projects. Chat Completions is still supported.
- [Migrate to Responses](https://developers.openai.com/api/docs/guides/migrate-to-responses):
  multi-turn by hand is `context += res1.output`, then append the next user message.
  For stateless use: "Preserve and replay every returned reasoning item." Responses are stored by default.
- [Responses API reference: create](https://developers.openai.com/api/reference/resources/responses/methods/create):
  `max_output_tokens` is "an upper bound ... including visible output tokens and reasoning tokens" (minimum 16).
  `reasoning={"effort": ...}`. `store` defaults to `true`. `instructions` is a top-level string.
- [openai-python README](https://github.com/openai/openai-python): Python 3.10+.
  Objects have `.to_dict()` and `.to_json()`. Errors: `AuthenticationError` (401), `RateLimitError` (429),
  `APIConnectionError` (no network), all under `openai.APIError`. The SDK retries 429 and 5xx twice by default.

## Concerns
1. **Three field names are not confirmed word for word yet.** These are `response.status`
   (`"completed"` / `"incomplete"` / ...), `response.incomplete_details.reason` (`"max_output_tokens"`),
   and `usage.output_tokens_details.reasoning_tokens`. The docs pages were too long to read in full.
   **Fix:** the plan's first step reads these fields from the installed SDK's types
   (`openai.types.responses.Response`). The real-API test then checks them against a live reply.
2. **The fake client must not drift from the real one.** If the fake returns a shape the real API never
   returns, tests pass but the chat breaks. **Fix:** build the fake's replies from the SDK's own
   `Response` type where possible, and keep the one real-API test.
3. **Responses are stored by OpenAI by default (`store=true`).** That is fine for learning.
   We do not send anything private. If we later set `store=False`, passing reasoning items back needs
   `include=["reasoning.encrypted_content"]`. Not needed now.
4. **`.env.example` still lists `ANTHROPIC_API_KEY`.** We do not use it. The plan removes it to keep the public repo clean.
