# Intent: order state machine

**Status:** Approved  <!-- Draft → Approved -->
**Author:** neemydev
**Date:** 2026-12-08
**Lesson:** [lessons/05-state-machine-basics.md](../../../lessons/05-state-machine-basics.md)

> Stage 1 — PLAN. Written in the user's own words. No technical design here.

## Problem
I understand the idea of a state machine from lesson 05, and I solved the try-it tasks on paper.
But I have only run small snippets in a scratch file. Nothing in the project uses a state machine yet,
and nothing proves that every rule works. Before I put a state machine inside the agent (section 6),
I want to build one on its own, with no AI, and see it work.

## What I want (the outcome)
I start `uv run python -m vanilla_agent.s05_order_machine`. It is a small terminal demo for one Leaf & Kettle tea order.
- It shows where the order is now, and which events are allowed next:
  `order is: placed   allowed: pay, cancel`.
- I type an event, like `pay`. If the move is allowed, I see it: `placed --pay--> paid`.
- If the move is not allowed, like `ship` while the order is `placed`, I see a clear refusal,
  and the order does not change: `refused: cannot 'ship' when the order is 'placed'`.
- The order keeps a log of every move it made, so I can see its whole story: `placed → paid → shipped → ...`.
- When the order reaches a final state (`cancelled` or `refunded`), the demo says the story has ended.
- The rules are my own table from lesson 05 (7 states):

```text
placed     --pay-->     paid
placed     --cancel-->  cancelled       (final)
paid       --ship-->    shipped
paid       --cancel-->  refund_due
shipped    --deliver--> delivered
delivered  --return-->  refund_due
refund_due --refund-->  refunded        (final)
```

- **Also (added 2026-12-08):** every code file in `vanilla_agent` gets its section number in front, so the files
  sort in the order I learned them: `s01_chat.py`, `s02_one_tool_call.py`, `s03_agent_loop.py`, ...
  A Python file name cannot start with a digit (`import 2_x` is a syntax error), so the name starts with `s` for "section".

## What I want to learn
- **The table and the referee:** how one dictionary holds every rule, and how one function moves the order or refuses.
- **"What may happen next":** how to read the allowed events for a state straight from the table.
  In section 6 this becomes "which tools the model may see right now".
- **A log of every move:** how the order remembers its past moves, like the agent keeps its history.
- **Testing every rule:** tests that prove each allowed move works, AND that a forbidden move is refused,
  for every state. Anything not in the table must be forbidden by default.

## Limits (constraints)
- **No AI and no API calls.** Plain Python only. No new libraries. Cost: $0.
- **Shop:** Leaf & Kettle, the made-up tea shop (not coffee), so section 6 can reuse it.
- **States:** exactly the 7-state table above. No `awaiting_parcel` for now.
- **Simple code.** One new file, `s05_order_machine.py`, readable top to bottom.
- **The rename changes names only.** No code behaviour changes. All the old tests must still pass after it.
- **Tests:** with pytest, free, the same result every time.

## Open questions
- None.
