# Plan: order state machine (spec vanilla_agent/005)

**Status:** Tested  <!-- Draft → Approved → Built → Tested -->
**Date:** 2026-12-08
**Project:** vanilla_agent
**Built from:** [spec.md](spec.md) (Approved)

## Context

Lesson 05 taught state machines on paper. Nothing in the project uses one yet, and nothing proves the rules work.
This spec builds a tea order state machine on its own (no AI), as the "rails" that section 6 will put inside the agent loop.
The user also asked that every code file be named by its section (`s01_`, `s02_`, ...), and that the README links to the files.

## Files that change

**Part 1: new**

| File                                                              | New or changed | What it does                                                                                                                                                                |
| ----------------------------------------------------------------- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `projects/vanilla_agent/src/vanilla_agent/s05_order_machine.py` | new            | About 80 lines: `TRANSITIONS`, `START`, `STATES` and `EVENTS` (worked out from the table), `MoveRefused`, `class Order`, and the `main(input_fn=input)` demo. |
| `projects/vanilla_agent/tests/test_s05_order_machine.py`        | new            | About 55 tests. 42 of them are the "every pair" test. No model, $0.                                                                                                         |

**Part 2: renamed** (with `git mv`, so git records them as renames)

| Before                                                                              | After                                                                                         |
| ----------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `src/vanilla_agent/chat.py`, `session.py`, `view.py`                          | `s01_chat.py`, `s01_session.py`, `s01_view.py`                                          |
| `src/vanilla_agent/one_tool_call.py`                                              | `s02_one_tool_call.py`                                                                      |
| `src/vanilla_agent/agent_loop.py`                                                 | `s03_agent_loop.py`                                                                         |
| `src/vanilla_agent/guarded_agent.py`                                              | `s04_guarded_agent.py`                                                                      |
| `tests/test_chat.py`, `test_session.py`, `test_view.py`, `test_real_api.py` | `test_s01_chat.py`, `test_s01_session.py`, `test_s01_view.py`, `test_s01_real_api.py` |
| `tests/test_one_tool_call.py`, `test_agent_loop.py`, `test_guarded_agent.py`  | `test_s02_...`, `test_s03_...`, `test_s04_...`                                          |

Not renamed: `config.py`, `__init__.py` (shared), `conftest.py` (pytest needs that exact name).

**Part 2: small text fixes after the rename** (names only, no behaviour change)

- `s01_chat.py`: imports `s01_session`, `s01_view`; the `Run it:` lines; `prog="vanilla_agent.s01_chat"`.
- `s02`, `s03`, `s04`: the `Run it:` line. `s04` also says "Compare it with `s03_agent_loop.py`".
- The 7 test files: their `import` lines. `test_s01_chat.py` uses `from vanilla_agent import s01_chat as chat`,
  so the rest of that file does not change.

**Docs**

- `CLAUDE.md`: the code layout list and the one-test command use the new names. Add the naming rule:
  "a new file is `sNN_<name>.py`, where NN is the section number."
- `lessons/04-where-the-loop-hurts.md`: the link and the mention of `agent_loop.py` → `s03_agent_loop.py`.
- `README.md`: `vanilla_agent` status "🔜 Next" → "🟡 Sections 1-5". A new table, "vanilla_agent, section by section":
  one row per section, linking the lesson, the spec folder, and the code file(s) by their new names.
- Old specs 001-004 do **not** change (they are history).

## The code shape

```python
TRANSITIONS = {
    ("placed", "pay"): "paid",
    ("placed", "cancel"): "cancelled",
    ("paid", "ship"): "shipped",
    ("paid", "cancel"): "refund_due",
    ("shipped", "deliver"): "delivered",
    ("delivered", "return"): "refund_due",
    ("refund_due", "refund"): "refunded",
}
START = "placed"
STATES = ...   # every state named in the table, in order: 7
EVENTS = ...   # every event named in the table, in order: 6


class MoveRefused(ValueError):
    """A move that is not in the rulebook."""


class Order:
    def __init__(self):
        self.state = START
        self.log = []                        # (old state, event, new state), one per move

    def allowed_events(self) -> list[str]:
        return [e for (s, e) in TRANSITIONS if s == self.state]

    def is_finished(self) -> bool:
        return not self.allowed_events()     # no moves out = a final state

    def send(self, event: str) -> str:
        if (self.state, event) not in TRANSITIONS:
            allowed = ", ".join(self.allowed_events()) or "none"
            raise MoveRefused(f"cannot '{event}' when the order is '{self.state}'. Allowed now: {allowed}")
        new = TRANSITIONS[(self.state, event)]
        self.log.append((self.state, event, new))
        self.state = new
        return new

    def story(self) -> str:
        return " → ".join([START] + [new for (_, _, new) in self.log])


def main(input_fn=input) -> None:
    # welcome; loop until finished: status line, read event, /quit, /log, empty line,
    # send → print "<old> --<event>--> <new>"  or  "refused: <message>"
    # at the end: "The order is finished: <state>."  and  "story: ..."
    # Ctrl+C / Ctrl+D: leave quietly (the nice-to-have)
```

## Order of work

1. **You** set this plan's Status to `Approved`.
2. **Starting point:** `uv run pytest -q` → expect `72 passed`. Write the number down.
3. **Part 2, the rename:** `git mv` the 13 files, fix the imports and `Run it:` lines.
   Search for any old name left over. Run `uv run pytest -q` → **still exactly 72 passed.** That proves "names only".
4. **Part 1, tests first:** write `test_s05_order_machine.py`. Run it and show it fail
   (`ModuleNotFoundError: No module named 'vanilla_agent.s05_order_machine'`).
5. Write `s05_order_machine.py`. Run its tests and show them pass. Explain each part.
6. Docs: `CLAUDE.md`, lesson 04, `README.md`. Check that every README link points to a file that exists.
7. Full run: `uv run pytest -q` → 72 + the new tests. Run the demo for real with typed input.
8. Paste the output below. Status → `Built`. You try it. Then `Tested` and a commit message.

## Risks

- **A missed old name after the rename** → `ModuleNotFoundError`. The full test run catches it, and a search for the
  old names (`agent_loop`, `guarded_agent`, ...) inside `projects/` must find nothing.
- **`git mv` stages the renames** (it tells git about them). You still make the commit. Nothing is committed by me.
- **The "every pair" test puts the order into a state directly** (`order.state = "shipped"`), to test one move at a time.
  That is a test shortcut only. Real code always moves through `send`.
- **42 extra test lines** make `-v` output long. Full runs use `-q`.
- **Old commits and old specs still say `agent_loop.py`.** On purpose. `git log --follow` shows a renamed file's history.

## Proof (how we know it works)

- Commands: `uv run pytest projects/vanilla_agent/tests/test_s05_order_machine.py -v`, then `uv run pytest -q`
- Tests (no model, so free and repeatable):
  - [x] Rename: the full suite passes with the **same count (72)** before and after the rename
  - [x] Every pair: 7 states × 6 events = 42. The 7 in the table move to the right state; the 35 others raise
    `MoveRefused`, and the state and log do not change
  - [x] `STATES` has 7 names and `EVENTS` has 6, all worked out from the table
  - [x] The happy path ends in `refunded`; cancel-after-pay ends in `refunded`; cancel-while-placed ends in `cancelled`
  - [x] The log after `pay`, `ship` is `[("placed", "pay", "paid"), ("paid", "ship", "shipped")]`; a refused move adds nothing
  - [x] The refusal message names what is allowed now, and says `none` in a final state; an unknown event (`py`) is refused the same way
  - [x] `allowed_events()` for every state; `is_finished()` is `True` for exactly `cancelled` and `refunded`
  - [x] `story()` is `placed` for a new order, and the full path after moves
  - [x] Every state can be reached from `placed`
  - [x] Demo: a refused move, then moves to `refunded` → prints the right lines and stops by itself
  - [x] Demo: `/log` prints the story; `/quit` leaves early; spaces and empty lines are handled; Ctrl+D leaves quietly
- Manual check: `uv run python -m vanilla_agent.s05_order_machine`, then try `ship`, `pay`, `/log`, ... to `refunded`.
  Also run one renamed script, e.g. `uv run python -m vanilla_agent.s04_guarded_agent`, to see the new name works.

## After building (filled in at the end)

### Test output

**Part 2, the rename (names only):**

```text
before the rename:                 72 passed
right after git mv (no fixes yet): 7 errors during collection
                                   ModuleNotFoundError: No module named 'vanilla_agent.agent_loop' (and 5 more)
after fixing the imports:          72 passed        ← the same count: nothing broke
search for old names in projects/: nothing found
```

**Part 1, tests first.** Before the code existed:

```text
E   ModuleNotFoundError: No module named 'vanilla_agent.s05_order_machine'
1 error in 0.25s
```

After writing `s05_order_machine.py`:
`uv run pytest projects/vanilla_agent/tests/test_s05_order_machine.py -q` → `62 passed in 0.10s` (42 "every pair" + 20 others).

**Do the tests catch a bad rule?** In memory only, we added `("placed", "ship"): "shipped"` and ran the tests:

```text
FAILED test_s05_order_machine.py::test_the_table_is_the_one_from_the_spec
FAILED test_s05_order_machine.py::test_every_pair[placed-ship]          ← names the exact rule
FAILED test_s05_order_machine.py::test_the_refusal_says_what_is_allowed_instead
FAILED test_s05_order_machine.py::test_an_unknown_event_is_refused_the_same_way
FAILED test_s05_order_machine.py::test_allowed_events_for_every_state
FAILED test_s05_order_machine.py::test_demo_a_refused_move_then_all_the_way_to_refunded
6 failed, 56 passed
```

**Everything:** `uv run pytest -q` → `134 passed in 27.70s` (72 old + 62 new; the real-API tests ran).

**Docs:** every link in `README.md` and in `lessons/` points to a file that exists (checked by a script).

**Real demo run** (input piped in, so the typed words do not show after `event:`):

```text
Leaf & Kettle order machine. Type an event, /log for the story, /quit to leave.
order is: placed   allowed: pay, cancel
event: refused: cannot 'ship' when the order is 'placed'. Allowed now: pay, cancel
order is: placed   allowed: pay, cancel
event: placed --pay--> paid
order is: paid   allowed: ship, cancel
event: story: placed → paid
order is: paid   allowed: ship, cancel
event: paid --ship--> shipped
order is: shipped   allowed: deliver
event: shipped --deliver--> delivered
order is: delivered   allowed: return
event: delivered --return--> refund_due
order is: refund_due   allowed: refund
event: refund_due --refund--> refunded
The order is finished: refunded.
story: placed → paid → shipped → delivered → refund_due → refunded
```

A renamed script still starts: `uv run python -m vanilla_agent.s04_guarded_agent` (typed `/quit`, no model call)
printed `Leaf & Kettle agent (with guards). Type /quit to leave.`

### What we changed from the plan, and why

- **Nothing in the design.** `s05_order_machine.py` is 100 lines with comments (the plan said about 80).
- **62 new tests**, not about 55: Ctrl+C and Ctrl+D are tested separately, and there are a few extra small checks.
- **The table test compares against the spec's rules written out by hand** (`SPEC_RULES`), not against `TRANSITIONS`
  itself. Otherwise a wrong rule in the table would test against itself and pass.
- **Added:** the "do the tests catch a bad rule?" check above. Not in the plan, but it proves the 42-pair test has teeth.

### Bug fix after building (2026-12-08)

- **Found in a real run on Windows:** with piped output, `/log` and the final story line crashed with
  `UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'`. Windows pipes use the old cp1252 encoding,
  which has no `→`. It did not show on macOS or in a normal terminal, and pytest's captured output hid it.
- **Failing test first:** `test_demo_story_arrow_does_not_crash_a_cp1252_screen` (a fake cp1252 screen) failed with the same error.
- **Fix:** `main` writes UTF-8 (`sys.stdout.reconfigure(encoding="utf-8", errors="replace")`), the same fix as `s01_chat.py`.
- After the fix: the new test passes, `uv run pytest -q` → `135 passed`, and the piped demo prints `story: placed → paid`.
