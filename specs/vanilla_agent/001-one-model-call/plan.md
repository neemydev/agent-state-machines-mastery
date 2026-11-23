# Plan: one model call

**Status:** Tested   <!-- Draft → Approved → Built → Tested -->
**Date:** 2026-11-23
**Project:** vanilla_agent
**Built from:** [spec.md](spec.md) (Approved)

> Stage 3 — BUILD PLAN. Made in plan mode. The spec_gate hook blocks code in
> projects/vanilla_agent/ unless a plan for that project is Approved or Built.

## Spec concerns, settled in plan mode
Read from the installed SDK's own types (`openai==3.57.0`), not from memory:

- `Response.status`: `'completed' | 'failed' | 'in_progress' | 'cancelled' | 'queued' | 'incomplete'`
- `Response.incomplete_details.reason`: `'max_output_tokens' | 'max_messages' | 'content_filter' | 'steered'`
- `usage`: `input_tokens`, `input_tokens_details` (`cached_tokens`, `cache_write_tokens`), `output_tokens`,
  `output_tokens_details.reasoning_tokens`, `total_tokens`
- `Response.output_text` is a property. Output items have `.to_dict()`.
- `Response.model_validate({...})` builds a **real** `Response` from a dict. So the fake client returns real SDK
  objects, and pydantic rejects a wrong shape. This handles spec concern 2 (fake drift).
- Errors: `AuthenticationError`, `RateLimitError` and other HTTP errors are subclasses of `APIStatusError`.
  `APITimeoutError` is a subclass of `APIConnectionError`. Both parents are under `openai.APIError`.
- `python-dotenv` latest: 1.2.4.

## Files that change
| File | New or changed | What it does |
|---|---|---|
| `projects/vanilla_agent/pyproject.toml` | new | Package `vanilla-agent`. Deps: `openai>=3.57.0`, `python-dotenv>=1.2.4`. src layout. |
| `projects/vanilla_agent/src/vanilla_agent/__init__.py` | new | Package marker. |
| `projects/vanilla_agent/src/vanilla_agent/config.py` | new | Constants: `MODEL`, `REASONING_EFFORT="low"`, `MAX_OUTPUT_TOKENS=4000`, `SHOP_INSTRUCTIONS`. |
| `projects/vanilla_agent/src/vanilla_agent/session.py` | new | `ChatSession`: owns `history`. `send(text)` appends the user message, calls the model with the whole history, and appends all output items. On any error it removes the user message again, then re-raises. |
| `projects/vanilla_agent/src/vanilla_agent/view.py` | new | `format_reply(response)` and `format_history(history)`. Pure functions that return strings. |
| `projects/vanilla_agent/src/vanilla_agent/chat.py` | new | The terminal chat: `main(argv, input_fn, client) -> int`. Key check, `/quit`, `/history`, `--quiet`, error lines. |
| `projects/vanilla_agent/tests/conftest.py` | new | `make_response(...)` builds a real `Response`. `FakeClient` records a copy of each request and returns canned replies, or raises on cue. |
| `projects/vanilla_agent/tests/test_session.py` | new | History rules. |
| `projects/vanilla_agent/tests/test_view.py` | new | The "show me everything" view. |
| `projects/vanilla_agent/tests/test_chat.py` | new | The chat loop, errors, key handling. |
| `projects/vanilla_agent/tests/test_real_api.py` | new | One real call. Skipped without `OPENAI_API_KEY`. |
| `pyproject.toml` (root) | changed | Workspace member `projects/vanilla_agent`. Root depends on `vanilla-agent` (workspace source). |
| `uv.lock` | changed | Updated by `uv sync`. |
| `.env.example` | changed | Remove `ANTHROPIC_API_KEY`. |
| `lessons/01-one-model-call.md` | changed | Replace "What we have not checked yet" with the confirmed field names. |

## Order of work
1. You set this plan's Status to `Approved`. That opens the code gate.
2. Skeleton: package `pyproject.toml`, `__init__.py`, root workspace edits, `.env.example`. Run `uv sync`.
3. **Tests first:** write `conftest.py` and all test files. Run them and show they **fail**.
4. `config.py` and `session.py`. Show the session tests pass.
5. `view.py`. Show the view tests pass.
6. `chat.py`, with `--quiet` and `/history`. Show the chat tests pass.
7. Full suite: `uv run pytest`, including `tests/test_hooks.py`.
8. Lesson fix. Paste the real test output below. Status → `Built`.
9. You run the chat. When you are happy: Status → `Tested`, then the commit message and Finish commands.

## Risks
- **The `protect_env` hook may block editing `.env.example`**, because the path contains `.env`.
  If so, you remove the `ANTHROPIC_API_KEY=` line by hand.
- **The real `.env` could leak into tests.** `load_dotenv` could fill the key during the "missing key" test.
  Fix: that test patches `vanilla_agent.chat.load_dotenv` to do nothing.
- **Two `tests/` folders** (root and project) can clash in pytest on same-named helper modules.
  Fix: helpers live in `conftest.py`, and test file names are unique.
- **The real-API test spends money** when the key is set. It is one tiny call, a fraction of a cent.
- **Fake drift.** Handled: the fake returns real SDK `Response` objects that pydantic checks.

## Proof (how we know it works)
- Command: `uv run pytest projects/vanilla_agent -v` (and `uv run pytest` for everything)
- Tests (a fake client, so they are free and give the same result every time):
  - [x] session: the first request has `model`, `instructions`, `input=[user]`, `max_output_tokens`, `reasoning={"effort": "low"}`
  - [x] session: call 2's `input` = turn-1 user message + turn-1 output items + the new user message, in order
  - [x] session: after 2 turns the history has 6 entries, and `instructions` is never in it
  - [x] session: a failed call leaves the history unchanged and re-raises the error
  - [x] view: shows each item's type and id, "(hidden)" for reasoning, and the message text
  - [x] view: `status="incomplete"` with reason `max_output_tokens` prints a clear warning
  - [x] view: usage shows input, output, reasoning and total tokens
  - [x] view: the history shows one line per entry, with long text cut to 80 characters
  - [x] chat: a missing key prints the friendly message and returns 1
  - [x] chat: the API key never appears in the output
  - [x] chat: an empty line makes no call; `/quit` and end-of-input return 0
  - [x] chat: an API error prints one line, the chat continues, and the next turn works
  - [x] chat: the agent remembers across turns, end to end
  - [x] chat: `--quiet` hides the view; `/history` prints JSON
  - [x] real API (skipped without a key): `status == "completed"`, non-empty `output_text`,
        `usage.input_tokens > 0`, `reasoning_tokens` is an int
- Manual check: `uv run python -m vanilla_agent.chat`. Tell it your name, then ask for it a few turns later.
  Watch the history list and `input_tokens` grow.

## After building (filled in at the end)

### Test output

Tests first: before any code existed, all 4 test files failed to import (`ModuleNotFoundError: No module named
'vanilla_agent.session'` / `'vanilla_agent.view'` / ...).

`uv run pytest projects/vanilla_agent -v -rs` (the real-API test RAN, it was not skipped):

```text
projects/vanilla_agent/tests/test_chat.py::test_missing_key_gives_a_friendly_message PASSED [  4%]
projects/vanilla_agent/tests/test_chat.py::test_empty_lines_make_no_call_and_quit_returns_0 PASSED [  8%]
projects/vanilla_agent/tests/test_chat.py::test_end_of_input_returns_0 PASSED [ 13%]
projects/vanilla_agent/tests/test_chat.py::test_ctrl_c_returns_0 PASSED  [ 17%]
projects/vanilla_agent/tests/test_chat.py::test_agent_remembers_across_turns PASSED [ 21%]
projects/vanilla_agent/tests/test_chat.py::test_api_error_prints_one_line_and_the_chat_continues PASSED [ 26%]
projects/vanilla_agent/tests/test_chat.py::test_api_key_is_never_printed PASSED [ 30%]
projects/vanilla_agent/tests/test_chat.py::test_view_is_shown_by_default PASSED [ 34%]
projects/vanilla_agent/tests/test_chat.py::test_quiet_hides_the_view PASSED [ 39%]
projects/vanilla_agent/tests/test_chat.py::test_emoji_in_a_reply_does_not_crash_a_cp1252_screen PASSED [ 43%]
projects/vanilla_agent/tests/test_chat.py::test_history_command_prints_json PASSED [ 47%]
projects/vanilla_agent/tests/test_real_api.py::test_real_two_turn_chat_remembers_the_name PASSED [ 52%]
projects/vanilla_agent/tests/test_session.py::test_first_request_sends_settings_and_the_user_message PASSED [ 56%]
projects/vanilla_agent/tests/test_session.py::test_second_call_sends_the_whole_history_in_order PASSED [ 60%]
projects/vanilla_agent/tests/test_session.py::test_history_after_two_turns_has_six_entries PASSED [ 65%]
projects/vanilla_agent/tests/test_session.py::test_instructions_are_sent_every_call_but_never_stored PASSED [ 69%]
projects/vanilla_agent/tests/test_session.py::test_failed_call_leaves_history_unchanged PASSED [ 73%]
projects/vanilla_agent/tests/test_view.py::test_reply_shows_every_output_item PASSED [ 78%]
projects/vanilla_agent/tests/test_view.py::test_completed_reply_has_no_warning PASSED [ 82%]
projects/vanilla_agent/tests/test_view.py::test_cut_off_reply_shows_a_clear_warning PASSED [ 86%]
projects/vanilla_agent/tests/test_view.py::test_reply_shows_usage_numbers PASSED [ 91%]
projects/vanilla_agent/tests/test_view.py::test_history_shows_one_line_per_entry PASSED [ 95%]
projects/vanilla_agent/tests/test_view.py::test_long_text_is_shortened PASSED [100%]
============================= 23 passed in 13.69s =============================
```

`uv run pytest -rs` (everything, including the hook tests): `48 passed in 14.91s`.

First real chat (piped input, after the emoji fix), shortened:

```text
you> agent> Hi Priya! Yes, Leaf & Kettle sells oolong tea. Would you like some general tips on brewing it?
status: completed
usage:  input=103  output=29 (reasoning=0)  total=132
-- history (2 entries) -------------------
you> agent> Your name is Priya.
usage:  input=144  output=10 (reasoning=0)  total=154
-- history (4 entries) -------------------
```

### What we changed from the plan, and why
- **The real-API test makes two calls, not one.** Call 2 asks for the name from call 1. This proves against the
  real API that sending output items back as history works. It is still a fraction of a cent.
- **A bug fix: emoji crashed the chat on a Windows pipe.** The first real reply had a tea emoji, and
  piped output on Windows uses `cp1252`, which has no emoji. A failing test came first
  (`test_emoji_in_a_reply_does_not_crash_a_cp1252_screen`), then the fix: `chat.main()` switches
  stdout and stderr to UTF-8, replacing anything that still cannot be shown.
- **The `.env.example` risk did not happen.** The `protect_env` hook allows example files, so Claude edited it.
- **Learned from the real run: the reasoning item is optional.** At effort `low`, easy questions got no reasoning
  (`reasoning=0`), and `output` held only the message item. The code already handles this, because it reads
  `output_text` and checks each item's `type`. The lesson now says so.
