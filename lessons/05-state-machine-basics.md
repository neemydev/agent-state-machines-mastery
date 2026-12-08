# 05 — State machine basics

**Section:** 5 of 15 · **Project:** vanilla_agent · **Date:** 2026-12-08

Plain Python. No AI and no library in this section.

## In one sentence

A **state machine** is a thing that is always in **exactly one state**, and moves to another state only when an
**event** happens that a **fixed rule** allows. Every other move is refused.

## Why it matters

Think about one tea order at Leaf & Kettle. It can be placed, paid, shipped, delivered or cancelled.

**Without a state machine**, the usual first try is a few yes/no flags:

```python
order = {"is_paid": False, "is_shipped": False, "is_cancelled": False}
order["is_cancelled"] = True   # the user cancels
order["is_shipped"] = True     # a bug elsewhere ships it anyway - nothing stops it
print(order)
```

Real output:

```text
{'is_paid': False, 'is_shipped': True, 'is_cancelled': True}
```

This order is **cancelled, shipped, and never paid**, all at once. That should be impossible, but nothing in the
code says so. Three flags allow 2 × 2 × 2 = **8 mixes**, and only some of them make sense.
To stop the bad mixes, you need an `if` check before every change, all over the code. One forgotten check is a bug.

**With a state machine**, the order holds **one** value, like `"paid"`. A single table lists every allowed move.
A move that is not in the table is refused, in one place, every time.

**Why this matters for agents:** your tea agent can call any tool at any time. The model decides, and the model
makes mistakes. A state machine lets **your code** decide what may happen next. For example: "the agent may only
file a complaint after it has the order number." Keeping an agent on track like this is the goal of this course.

## How it works

A state machine has four parts. Here they are for the tea order:

| Part                  | Plain meaning                                                   | For the tea order                                               |
| --------------------- | --------------------------------------------------------------- | --------------------------------------------------------------- |
| **States**      | Every situation the thing can be in. Exactly one at a time.     | `placed`, `paid`, `shipped`, `delivered`, `cancelled` |
| **Start state** | Where every new thing begins.                                   | `placed`                                                      |
| **Events**      | Things that happen, from outside.                               | `pay`, `ship`, `deliver`, `cancel`                      |
| **Transitions** | The rules: "in THIS state, THIS event moves you to THAT state." | `placed` + `pay` → `paid`                                |

As a picture:

```
              pay              ship               deliver
  placed ──────────▶ paid ──────────▶ shipped ──────────▶ delivered
     │                 │
     │ cancel          │ cancel
     ▼                 ▼
  cancelled         cancelled
```

Read it like a board game. You stand on one square. An arrow is a move you are **allowed** to make.
If there is no arrow for an event, you stay where you are, and the move is refused.

Some facts you can read straight off the picture:

- You **cannot ship an order that is still `placed`**. There is no `ship` arrow out of `placed`.
- You **can cancel** while `placed` or `paid`, but **not after `shipped`**. The parcel is already on its way.
- `delivered` and `cancelled` have **no arrows out**. They are **final states**: the story ends there.

## In code

The whole machine is one dictionary and two small functions.

```python
# 1. The transition table: (state now, event) -> next state.
TRANSITIONS = {
    ("placed", "pay"): "paid",
    ("placed", "cancel"): "cancelled",
    ("paid", "ship"): "shipped",
    ("paid", "cancel"): "cancelled",
    ("shipped", "deliver"): "delivered",
}

START = "placed"


def send(state: str, event: str) -> str:
    """Apply one event. Return the next state, or raise if the event is not allowed now."""
    key = (state, event)
    if key not in TRANSITIONS:
        raise ValueError(f"cannot '{event}' when the order is '{state}'")
    return TRANSITIONS[key]


def allowed_events(state: str) -> list[str]:
    """Which events are allowed in this state? Read straight from the table."""
    return [event for (s, event) in TRANSITIONS if s == state]
```

Line by line:

- **`TRANSITIONS`** is the picture above, written as data. Each key is a pair: *(where you are, what happened)*.
  Each value is *where you go*. The table has 5 lines because the picture has 5 arrows.
- **`START = "placed"`**: every new order begins here.
- **`send(state, event)`** looks the pair up in the table. If the pair is there, it returns the next state.
  If not, it **refuses** with a clear message. This one `if` replaces all the scattered checks of the flags version.
- **`allowed_events(state)`** answers "what may happen next?". It reads the same table, so it can never disagree with `send`.

Running it (real output):

```text
--- a happy order ---
placed    --pay--> paid
paid      --ship--> shipped
shipped   --deliver--> delivered

--- a wrong event ---
refused: cannot 'ship' when the order is 'placed'

--- what may happen next? ---
placed    -> ['pay', 'cancel']
paid      -> ['ship', 'cancel']
shipped   -> ['deliver']
delivered -> []
cancelled -> []
```

**Before and after**, for the same mistake ("ship an order that is not paid"):

|                      | Flags version                                   | State machine                                         |
| -------------------- | ----------------------------------------------- | ----------------------------------------------------- |
| The data             | `{'is_paid': False, 'is_shipped': True, ...}` | `"placed"`                                          |
| The mistake          | Allowed. The order is now in an impossible mix. | Refused: `cannot 'ship' when the order is 'placed'` |
| Where the rules live | In `if` checks spread through the code        | In one table                                          |

## Where it sits in an agent

This part came from questions in class. It previews section 6.

### The short version

A state machine is **a variable + a rulebook + a referee**:

| Part | What it is | For an agent |
|---|---|---|
| **The variable** | One value: "where we are now" | `step = "need_order_number"` |
| **The rulebook** | What is allowed in each step, and where each event leads | "in this step: these tools, this prompt" |
| **The referee** | Code that checks every move. It moves the step, or it refuses. | blocks a tool that is not allowed now |

### Why an agent needs one

In the agent loop, **the model decides everything**. Every round it sees all the tools and picks any of them.
That is fine for a price question. It is risky when steps must happen **in order**.

Made-up example (not a real run). The right order for a refund: get the order number → look up the order →
file a complaint → issue the refund. The user says "My tea arrived broken, give me my money back!"

- **Without a state machine:** the model sees `issue_refund` in round 1, and may call it at once, with no order number.
  "Always ask for the order number first" in the prompt is **a request, not a rule.** The model usually obeys, and sometimes it doesn't.
- **With a state machine:** `issue_refund` is not on the tool list until the earlier steps are done.
  It is a **locked door**, not a "please don't enter" sign.

### Where it plugs into the loop: 3 places

```text
   step = "need_order_number"      ← lives next to the history, across the whole chat
            │
   A. BEFORE the model call: send only this step's tools, and this step's prompt
            │
        model call
            │
   B. When the model asks for a tool: is it allowed in this step?
        no  → send an error back to the model (like section 4)
        yes → run it
            │
   C. AFTER the tool worked: YOUR CODE moves the step  (look_up_order OK → "order_found")
            │
        next round, back to A
```

**The model can never change `step` itself.** Only your code moves it, and only after a tool really worked.
So the model cannot skip ahead. **The loop is the engine. The state machine is the rails.**

### Each step sends a prompt AND tools

| What is sent | Job | Example |
|---|---|---|
| **Main prompt** (same every round) | Who the agent is, the tone | "You are the support agent for Leaf & Kettle." |
| **Step prompt** (changes with the step) | What to do **right now** | "Ask the user for their order number." |
| **Filtered tools** (change with the step) | What the agent **can** do right now | only `look_up_order` |

- **Tools only** is not enough: the model knows it *can* look up an order, but may guess a number instead of asking.
- **Prompt only** is not enough: that is the "please don't enter" sign again.
- **The step prompt guides. The tool filter enforces.**

This is cheap with our code. `instructions` is sent fresh on every call, and it is **not** saved in the history.
So the step prompt can change every round, and old step prompts never pile up.

### If the model can't see a tool, why check at B?

The filter (A) means the model **almost never** asks for a hidden tool. "Never" would be too strong:

- A tool call is text the model writes. It can write a made-up name. In section 4 you tested `look_up_coffee`.
- The **history** still holds tool calls from earlier steps, so the model can see old tool names there.

| | Job | Like |
|---|---|---|
| **A. Filter the tools** | The model doesn't see the wrong tools. This does the real work. | Hiding the button |
| **B. Check the call** | If a wrong call still comes, block it. One `if`. | A lock behind the button |

Sending all tools and **only** checking (no filter) would work, but it is worse: the model is tempted by tools it
sees, and every wrong try wastes a paid round.

### From a tea order to an agent: the same pieces

Every piece of the order machine has a twin in the agent. That is why we build the order machine first:

| Tea order (section 5) | Agent (section 6) |
|---|---|
| the order's state, like `"paid"` | the agent's `step`, like `"need_order_number"` |
| `allowed_events(state)` | the tools the model may see in this step (A) |
| a refused event, with a clear message | an error sent back to the model, not a crash (B) |
| only `send` changes the state | only your code moves the step, never the model (C) |
| a log of every move | like the agent's history: the whole story, in order |

### Key takeaways

- **A prompt is a request. A state machine is a rule.**
- **States are situations** (`paid`, `refund_due`). **Events are actions** (`pay`, `refund`).
- **Anything not in the table is forbidden by default.** A forgotten rule blocks a move; it never allows one by accident.
- **A state should hold everything you need to decide what comes next.** Two situations with different next steps
  are two states. Two situations with the same next steps can share one.
- **The step prompt guides. The tool filter enforces. The check is the second lock.**
- **The model never moves the step.** Your code does, after a tool really worked.

## Connects to

- **Section 4 (guards):** you already wrote a tiny state machine there. `rounds` counts 1, 2, 3, 4, 5, and
  reaching 5 is a final state that ends the run. And a refused event is like a tool error: a clear message,
  not a crash.
- **Section 6 (next):** the two ideas join. Your tea agent gets a `step` field, which is a state like `"placed"`.
  `allowed_events(step)` becomes **"which tools may the model see right now?"** A tool call becomes an **event**
  that moves the step. When the model tries a move that is not allowed, `send`'s refusal goes back to the model as
  a tool result, exactly like the guard errors in section 4.
- **Section 7 (LangGraph):** LangGraph is a library for state machines. Its **nodes** are like states that do work,
  and its **edges** are like the arrows. What you write by hand here, LangGraph gives you ready-made.

## Try it yourself

No AI. On paper first, then in Python if you like (copy the code above into a file and run it with `python3 file.py`).

1. **Add returns.** A customer may return a delivered order. Add a state `returned` and an event `return`.
   How many lines of the table change? Now picture adding the same rule to the flags version. How many
   `if` checks would you need, and where?
2. **Run a wrong event.** Call `send("delivered", "cancel")`. What happens, and why is that the right answer?
3. **A puzzle.** A cancelled order that was **paid** needs a refund. A cancelled order that was **not paid** does not.
   Both end in the same `cancelled` state, so the machine cannot tell them apart. How would you change the
   states to fix that? (One possible answer is folded at the bottom.)

Then build it with tests: `/new-spec vanilla_agent order state machine`.

## Check yourself

1. Why can a state machine never be "cancelled and shipped" at the same time, when the flags version can?
2. What does `send` do with an event that is not in the table, and why is that better than ignoring it?
3. What is a final state? Name the two final states of the tea order.
4. In section 6, what will `allowed_events` decide for the agent?

<details><summary>Answers</summary>

1. The order holds **one** value, like `"shipped"`. There is no room for two at once.
   The flags version holds three separate yes/no values, and any mix of them can be stored.
2. It **refuses** with a clear message (`cannot 'ship' when the order is 'placed'`). If it ignored the event,
   the caller would think the move worked. A clear refusal can be shown to the user, or sent back to the model.
3. A state with no arrows out, where the story ends: `delivered` and `cancelled`.
4. Which tools the model may use right now. For example, no `ship` tool until the order is `paid`.

**Puzzle (try 3), one answer:** split `cancelled` into two states. `placed` + `cancel` → `cancelled`,
and `paid` + `cancel` → `refund_due`. Then add `refund_due` + `refund` → `refunded`.
The lesson: **a state should hold everything you need to decide what comes next.** If two situations need
different next steps, they are two different states.

</details>

## My answers (2026-12-08)

1. **Returns:** `("delivered", "return"): "returned"`. One line. ✅
2. **Cancel after delivered:** refused, because there is no `("delivered", "cancel")` line.
   **Anything not in the table is forbidden by default.** ✅
3. **Paid + cancel:** right idea (a different state from unpaid + cancel). Fix: `refund` is an action, so it is an
   **event**. The state is `refund_due`, and `refund_due` + `refund` → `refunded`.
   - **States** are situations: `paid`, `refund_due`. **Events** are actions: `pay`, `refund`.
4. **Follow-up:** a returned order was paid, so it needs a refund too. I sent `return` to the same state:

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
```

Real output:

```text
placed --pay--> paid --cancel--> refund_due --refund--> refunded
placed --pay--> paid --ship--> shipped --deliver--> delivered --return--> refund_due --refund--> refunded
placed --cancel--> cancelled
```

7 states, 2 final states (`cancelled`, `refunded`). Two arrows lead into `refund_due`, so **one** `refund` rule
serves both. When two situations need the same next steps, they can share a state.

A real shop would wait for the tea to come back before paying:
`delivered --return--> awaiting_parcel --parcel_received--> refund_due`.
