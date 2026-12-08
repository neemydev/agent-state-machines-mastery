# Spec: order state machine

**Status:** Approved  <!-- Draft → Approved -->
**Date:** 2026-12-08
**Built from:** [intent.md](intent.md) (Approved)

> Stage 2 — DESIGN. What the agent must do and how it should behave.

## The big picture (diagram)

```text
TRANSITIONS  (the rulebook: one dict, 7 rules)
     │  read by
     ▼
class Order                                   one tea order
  state = "placed"                            ← the variable (START)
  log   = []                                  ← every move made, in order
  │
  ├─ send(event)                              ← the referee
  │     (state, event) in TRANSITIONS?
  │       yes → log.append((state, event, new)); state = new
  │       no  → raise MoveRefused("cannot 'ship' when the order is 'placed'. Allowed now: pay, cancel")
  │             state and log do NOT change
  │
  ├─ allowed_events()   → ["pay", "cancel"]    read straight from TRANSITIONS
  ├─ is_finished()      → True when allowed_events() is empty (a final state)
  └─ story()            → "placed → paid → shipped"

main(input_fn=input)                          the terminal demo, no AI
  loop:  print "order is: <state>   allowed: <events>"
         read an event → order.send(event) → print the move, or "refused: <reason>"
         finished? → print the story, stop
```

The new code lives in **one new file**: `projects/vanilla_agent/src/vanilla_agent/s05_order_machine.py`.
This spec also **renames** the older files to the same `sNN_` style (see "Part 2" under Must do).

## Sample run

This shows the planned behaviour. It will be replaced by a real run after the build.

```text
$ uv run python -m vanilla_agent.s05_order_machine
Leaf & Kettle order machine. Type an event, /log for the story, /quit to leave.
order is: placed   allowed: pay, cancel
event: ship
refused: cannot 'ship' when the order is 'placed'. Allowed now: pay, cancel
order is: placed   allowed: pay, cancel
event: pay
placed --pay--> paid
order is: paid   allowed: ship, cancel
event: ship
paid --ship--> shipped
order is: shipped   allowed: deliver
event: deliver
shipped --deliver--> delivered
order is: delivered   allowed: return
event: return
delivered --return--> refund_due
order is: refund_due   allowed: refund
event: refund
refund_due --refund--> refunded
The order is finished: refunded.
story: placed → paid → shipped → delivered → refund_due → refunded
```

## States and transitions

Your table from lesson 05. **Anything not in this table is refused.**

| From | Event | To |
|---|---|---|
| placed | pay | paid |
| placed | cancel | cancelled *(final)* |
| paid | ship | shipped |
| paid | cancel | refund_due |
| shipped | deliver | delivered |
| delivered | return | refund_due |
| refund_due | refund | refunded *(final)* |

- **Start state:** `placed`.
- **7 states:** placed, paid, shipped, delivered, cancelled, refund_due, refunded.
- **6 events:** pay, ship, deliver, cancel, return, refund.
- **Final states:** `cancelled` and `refunded`. They are **not** written down anywhere. They are worked out from the
  table: a state with no rules out of it.

## Must do

### Part 1: the order state machine

**The rulebook**
- [ ] `TRANSITIONS` is one dict: `(state, event) → next state`, with exactly the 7 rules above. `START = "placed"`.
- [ ] The table is the **only** place the rules live. Allowed events, final states, the list of all states and
      all events are all **worked out from the table**, so they can never disagree with it.

**The order (`class Order`)**
- [ ] A new `Order()` starts in `placed`, with an empty log.
- [ ] `send(event)`: if `(state, event)` is in the table, add `(old state, event, new state)` to the log,
      move to the new state, and return the new state.
- [ ] `send(event)` with a move that is **not** in the table raises `MoveRefused`. The **state and the log do not change.**
- [ ] The refusal message names the event, the state, and what is allowed instead:
      `cannot 'ship' when the order is 'placed'. Allowed now: pay, cancel`.
      In a final state: `cannot 'cancel' when the order is 'refunded'. Allowed now: none`.
      (In section 6 this exact text goes back to the model, so it must tell it what to do instead.)
- [ ] An unknown event, like a typo `py`, is refused the same way. It is just another move that is not in the table.
- [ ] `allowed_events()` returns the events allowed in the current state, in table order. `[]` in a final state.
- [ ] `is_finished()` is `True` only in a final state.
- [ ] `story()` returns the path so far, like `placed → paid → shipped`. A new order's story is `placed`.
- [ ] `MoveRefused` is our own small error type (a kind of `ValueError`).

**The demo (`main(input_fn=input)`)**
- [ ] Welcome line, then each turn: `order is: <state>   allowed: <a, b>`, then the prompt `event: `.
- [ ] An allowed event prints `<old> --<event>--> <new>`. A refused one prints `refused: <message>`.
- [ ] Spaces around the typed event are ignored (`" pay "` works). An empty line just shows the status again.
- [ ] `/log` prints `story: <the story>`. `/quit` leaves.
- [ ] When the order reaches a final state, print `The order is finished: <state>.` and the story, then stop.
- [ ] `main` takes `input_fn`, like the agent scripts, so tests can type for you.
- [ ] Run it with `uv run python -m vanilla_agent.s05_order_machine`.

**The code stays short and plain:** about 80 lines, readable top to bottom. No AI, no API calls, no new libraries.

**Tests** (plain pytest, $0, the same result every time)
- [ ] **Every pair is checked:** all 7 states × all 6 events = **42 pairs**. The 7 pairs in the table move to the
      right state. The other **35 are refused**, and the state and log stay the same.
- [ ] The full happy path, and both refund paths (cancel after pay, and return after delivery), end in the right state.
- [ ] `cancel` while `placed` ends in `cancelled`, which is final.
- [ ] The log after `pay`, `ship` is `[("placed", "pay", "paid"), ("paid", "ship", "shipped")]`. A refused move adds nothing.
- [ ] The refusal message says what is allowed now, and says `none` in a final state.
- [ ] `allowed_events()` for each state, and `is_finished()` is `True` for exactly `cancelled` and `refunded`.
- [ ] Every state can be reached from `placed` (no forgotten, unreachable state in the table).
- [ ] The demo, with typed input: a refused move, then good moves to `refunded`, prints the lines above and stops by itself.
- [ ] The demo: `/log` prints the story, and `/quit` leaves before the end.

### Part 2: name every file by its section

A file name starts with `s` + the two-digit section number, so the files sort in the order you learned them.
(`2_one_tool_call.py` is not possible: Python cannot `import` a name that starts with a digit. Checked by a real run:
`SyntaxError: invalid decimal literal`.)

| Section | Before | After |
|---|---|---|
| 1 | `chat.py`, `session.py`, `view.py` | `s01_chat.py`, `s01_session.py`, `s01_view.py` |
| 2 | `one_tool_call.py` | `s02_one_tool_call.py` |
| 3 | `agent_loop.py` | `s03_agent_loop.py` |
| 4 | `guarded_agent.py` | `s04_guarded_agent.py` |
| 5 | *(new)* | `s05_order_machine.py` |
| — | `config.py`, `__init__.py` | no change (shared by all sections) |

- [ ] Rename the code files as in the table.
- [ ] Rename the test files the same way: `test_agent_loop.py` → `test_s03_agent_loop.py`, and so on.
      `test_real_api.py` tests section 1, so it becomes `test_s01_real_api.py`. `conftest.py` keeps its name
      (pytest looks for that exact name).
- [ ] Fix every `import` and every `Run it:` line inside the code and tests to the new names.
- [ ] Fix the docs that people read today: `CLAUDE.md` (the code layout and the commands) and the links in `lessons/`.
- [ ] **Old specs stay as they were.** `specs/vanilla_agent/001-004` are a record of what was built at that time.
      Changing them would rewrite history.
- [ ] **Names only, no behaviour change.** Run all tests **before** the rename and **after** it. The same tests pass.

**Tests for Part 2:** no new tests. The proof is the full test run, before and after, with the same count.

## Nice to have
- [ ] Ctrl+C or Ctrl+D leaves the demo quietly, without a Python traceback.

## Not in this version (out of scope)
- **No AI.** The agent uses a state machine in section 6.
- **`awaiting_parcel`.** You chose the 7-state table. The real-shop version can come later.
- **Many orders at once, or saving an order to a file.** One order, in memory.
- **Logging refused moves.** The log only holds moves that happened.
- **A library.** Python has state machine libraries, and LangGraph is one too (section 7). By hand first.

## Parts we will use
| Part | Choice | Why |
|---|---|---|
| Model provider | none | No AI in this spec. |
| Library | none (plain Python) | "By hand first". |
| Tools | none | In section 6, allowed events become the tools. |
| State | one `Order` object: `state` (a string) and `log` (a list of moves) | The order needs to remember its own story. A class keeps the two together, like `ChatSession` in spec 001. |
| Tests | pytest, with `parametrize` for the 42 pairs | Each pair shows as its own line, so a failure names the exact rule. |

## What the docs say
- **No API and no library**, so there are no LangChain or OpenAI docs for this spec.
- [Python tutorial: user-defined exceptions](https://docs.python.org/3/tutorial/errors.html#user-defined-exceptions):
  you make your own error type by inheriting from an existing one, like `class MoveRefused(ValueError)`.
- [pytest: parametrizing tests](https://docs.pytest.org/en/stable/how-to/parametrize.html):
  `@pytest.mark.parametrize` runs one test once for each value in a list. We use it for the 42 pairs.

## Concerns
1. **Why a class now, when lesson 05 used plain functions?** The lesson's `send(state, event)` only knew the state.
   You asked for a log, so the order must keep two things together: its state and its story. A class does that.
   The rulebook (`TRANSITIONS`) stays a plain dict outside the class, so the rules are still easy to read.
2. **Why raise an error for a refused move, not return a message?** If `send` returned a message, a caller could forget
   to check it and think the move worked. An error cannot be ignored by accident. And in section 6, `MoveRefused`
   lets the agent tell **a refused move** (send a helpful message to the model) apart from **a bug** (the section 4
   safety net).
3. **`refund_due` forgets how it got there.** Both `cancel` and `return` lead to it. The state does not say which one,
   but **the log does.** That is one reason a log is useful: it remembers what the state does not need to.
4. **`return` is a Python keyword.** That is fine here, because events are strings (`"return"`).
   We could not name a method `order.return()`, which is one more reason to keep events as data in a table.
5. **The rename breaks old links.** The old specs (001-004) and the old commit messages still say `agent_loop.py`.
   That is on purpose: they describe the past. Git keeps the history of a renamed file, and
   `git log --follow <file>` shows it.
6. **The rename touches finished code.** That is why it is "names only", with the full test run before and after.
   If the count changes, something broke.
