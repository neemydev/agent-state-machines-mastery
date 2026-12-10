# 06 — A state machine that controls an agent

**Section:** 6 of 15 · **Project:** vanilla_agent · **Date:** 2026-12-08

**Provider:** OpenAI, model `gpt-6-luna`, Responses API.

## In one sentence
Give the agent a `step` field. **The step picks the prompt and the tools** for each model call,
and **only your code moves the step**, after a tool really worked. The model drives, but it can only drive on the rails.

## Why it matters
In section 4's agent, the model sees **every** tool in **every** round. For a price question, that is fine.
For a job with rules about **when** something may happen, it is risky.

Our job here: **capture a lead**. A lead is a customer who wants to buy, especially in bulk, and whose contact details
we save so the sales team can follow up. Leaf & Kettle wants this:

- A normal chat about teas must keep working. "Hi", "what do you sell?", "how much is oolong?" are not leads.
- When someone shows buying intent ("I want to buy teas in bulk"), the agent asks for their name, email and how much they need.
- Then it saves the lead, **once**.

| | What the model sees on "Hi, how are you?" | What can go wrong |
|---|---|---|
| **Section 4 style** (all tools, always) | `list_teas`, `look_up_tea`, `save_lead` | It may save a "lead" from a hello, or save one with made-up details, or save the same lead twice. |
| **Section 6** (tools by step) | `list_teas`, `look_up_tea`, `start_lead` | It **cannot** save anything yet. `save_lead` is not on the list. |

A prompt line like "only save a lead after you have their email" is **a request**. The model usually obeys,
and sometimes it does not. A tool that is not sent is **a rule**. Lesson 05 called this a locked door instead of
a "please don't enter" sign.

## How it works

### The steps

| Step | Tools the model gets | Step prompt (what to do now) |
|---|---|---|
| `browsing` (**the first step**) | `list_teas`, `look_up_tea`, `start_lead` | "Answer questions about our teas. If the customer wants to buy in bulk, call start_lead." |
| `collecting_lead` | `look_up_tea`, `save_lead` | "Ask for their name, email and how much tea they need. Then call save_lead." |
| `lead_saved` | `list_teas`, `look_up_tea` | "Thank them. Say our team will email them within one day. Keep helping with questions." |

And the moves. A tool call is the **event**:

```text
browsing ──start_lead OK──▶ collecting_lead ──save_lead OK──▶ lead_saved
  ▲   │                          ▲    │
  └───┘ list_teas, look_up_tea   └────┘ save_lead error (bad email): no move, ask again
        (normal chat: no move)
```

- **`browsing` is a free step.** The model chats normally. `list_teas` and `look_up_tea` are allowed, but they do not move the step.
- **`collecting_lead` is a locked step.** The only way forward is a `save_lead` that works.
- **`lead_saved` has no `save_lead`.** So the same lead cannot be saved twice.

### `start_lead`: a signal tool

`start_lead` does not save anything. Its only job is to tell your code: "the model thinks this customer is a lead".

```python
def start_lead(interest: str) -> str:
    return json.dumps({"ok": True, "next": "Ask for their name, email and how much tea they need."})
```

The model decides **when** a customer sounds like a lead, because reading intent is what models are good at.
**Your code decides what that is allowed to change:** only the move `browsing → collecting_lead`, and only from `browsing`.

### How the first step is set

Once, when the chat starts, in `main`:

```python
state = {"step": "browsing", "history": []}
```

The step lives in the chat's `state`, next to the history, so **it carries across messages**.
`run_agent` runs once per message, and it never resets the step. That is how a later message still knows
we are in the middle of collecting a lead.

### The 3 places it plugs into the loop

```text
   state = {"step": "browsing", "history": [...]}     ← lives across the whole chat
            │
   A. BEFORE the call:  tools = only STEP_TOOLS[step]
                        instructions = main prompt + STEP_PROMPTS[step]
            │
        model call
            │
   B. For each tool call: is call.name in STEP_TOOLS[step]?
        no  → error result: "save_lead is not allowed in step browsing"   (like section 4)
        yes → run it
            │
   C. The tool worked (no "error" in its result)?  → step = MOVES[(step, tool)], if there is a move
            │
        next round, back to A with the NEW step
```

### One chat, step by step

This trace is an illustration, not a real run.

| You type | Step at start | What happens | Step after |
|---|---|---|---|
| "Hi, how are you?" | `browsing` | The model answers. No tool. | `browsing` |
| "Show me all the products you have" | `browsing` | `list_teas` → the model lists green, black, oolong. | `browsing` (not a move) |
| "I want to buy teas in bulk" | `browsing` | Round 1: `start_lead {"interest": "bulk tea"}` → **move**. Round 2: the model now has the `collecting_lead` prompt and asks: "Great! What's your name, email, and how much do you need?" | `collecting_lead` |
| "Sam, sam.at.example, 20 kg green" | `collecting_lead` | `save_lead` → `{"error": "That email looks wrong. Ask again."}` → no move. The model asks for the email again. | `collecting_lead` |
| "Sorry: sam@example.com" | `collecting_lead` | `save_lead {"name": "Sam", "email": "sam@example.com", "quantity": "20 kg green"}` → saved → **move** | `lead_saved` |
| "How much is oolong?" | `lead_saved` | `look_up_tea` → the model answers. | `lead_saved` |

The normal chat never stopped working. The lead tools only appeared when they made sense.

### `save_lead` checks before it saves

`save_lead` is a normal Python function. It checks the details and returns an **error result** if they are wrong,
like section 4. A failed tool never moves the step, so the agent stays in `collecting_lead` and asks again.

```python
def save_lead(name: str, email: str, quantity: str) -> str:
    if "@" not in email:
        return json.dumps({"error": "That email looks wrong. Ask again."})
    with open(LEADS_FILE, "a", encoding="utf-8") as file:
        file.write(json.dumps({"name": name, "email": email, "quantity": quantity}) + "\n")
    return json.dumps({"saved": True})
```

The leads go into `data/leads.jsonl`: one line of JSON per lead. **A lead is personal data.**
That file must be in `.gitignore`, so it is never pushed to the public repo. In this course we only use made-up names.

### Why we still check at B

The model only gets this step's tools, so it almost never asks for another one. "Almost" matters:

- A tool call is text the model writes. It can write any name. You tested `look_up_coffee` in section 4.
- The history holds tool calls from earlier steps, so the model can see old tool names there.

So B is a second lock, behind the hidden button. It costs one `if`.

One detail: B checks against the step **the model saw** at the start of the round. If the model asks for
`start_lead` and `save_lead` in one reply, `start_lead` moves the step, but `save_lead` is still judged by `browsing`.
It was not on the model's list, so it is blocked.

### The state is a dict

Until now, the chat kept one thing: `history`. Now it keeps two things that belong together:

```python
state = {"step": "browsing", "history": []}
```

**Remember this shape.** In section 7, LangGraph calls this dict the graph's **state**. It holds the messages
and your own fields, like `step`.

## In code

The new parts on top of section 4's guarded loop. The tea tools and the guards are the same as before.
This code has not been run yet. We build and test it through the spec.

```python
START = "browsing"

# Table 1: what each step allows.
STEP_TOOLS = {
    "browsing": ["list_teas", "look_up_tea", "start_lead"],
    "collecting_lead": ["look_up_tea", "save_lead"],
    "lead_saved": ["list_teas", "look_up_tea"],
}
STEP_PROMPTS = {
    "browsing": "Answer questions about our teas. If the customer wants to buy in bulk, call start_lead.",
    "collecting_lead": "Ask for their name, email and how much tea they need. Then call save_lead.",
    "lead_saved": "Thank them. Say our team will email them within one day. Keep helping with questions.",
}

# Table 2: which tool, when it works, moves the step. Anything not here does not move it.
MOVES = {
    ("browsing", "start_lead"): "collecting_lead",
    ("collecting_lead", "save_lead"): "lead_saved",
}


def run_agent(client, state):
    for rounds in range(1, MAX_ROUNDS + 1):
        step = state["step"]
        tools = [tool for tool in TOOLS if tool["name"] in STEP_TOOLS[step]]          # A: filter the tools

        response = client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS + " " + STEP_PROMPTS[step],                       # A: the step prompt
            tools=tools,
            input=state["history"],
        )
        state["history"] += response.output

        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text, rounds

        for call in calls:
            if call.name not in STEP_TOOLS[step]:                                       # B: the second lock
                result = json.dumps({"error": f"{call.name} is not allowed in step {step}"})
            else:
                result = run_tool(call)
                if "error" not in json.loads(result):                                   # C: only on success
                    state["step"] = MOVES.get((state["step"], call.name), state["step"])
            state["history"].append({"type": "function_call_output", "call_id": call.call_id, "output": result})

    state["history"].append({"role": "assistant", "content": LIMIT_MESSAGE})
    return LIMIT_MESSAGE, MAX_ROUNDS
```

The new parts, line by line:

- **`tools = [... if tool["name"] in STEP_TOOLS[step]]`** sends only this step's tool schemas. This is the real lock.
- **`INSTRUCTIONS + " " + STEP_PROMPTS[step]`** adds "what to do now". `instructions` is sent fresh on every call and
  is **not** saved in the history, so old step prompts never pile up.
- **`if call.name not in STEP_TOOLS[step]`** is the second lock. A blocked call becomes an error result, not a crash.
- **`MOVES.get((step, tool), step)`** looks up the move. If there is none, the step stays the same.
  `.get(key, default)` returns `default` when the key is missing. That is why `list_teas` never moves the step.
- **`if "error" not in ...`** means a failed tool never moves the step. A bad email keeps the agent in `collecting_lead`.

## Where this design is weak (on purpose)

- **It controls actions, not words.** In `browsing`, the model can still **say** "I've saved your details".
  It just cannot **do** it. The step prompt makes this unlikely. A check on the answer text would be a separate guard.
- **The model decides what "a lead" is.** If it calls `start_lead` for "how much is green?", the agent asks for contact
  details too early. The description of `start_lead` and the step prompt are what keep this rare. Nothing is saved
  until the customer gives real details, so the cost is an odd question, not bad data.
- **The customer cannot back out.** In `collecting_lead`, "never mind, just browsing" has no move back to `browsing`.
  A real agent would add a `cancel_lead` tool and a move for it. A good "try it yourself".
- **The step lives in memory.** Close the chat and the step is gone. Section 13 (checkpointer) saves it.
- **The tables are plain dicts that you keep in sync by hand.** A test checks that every step has a prompt and a tool list,
  the same "no drift" idea as section 4.

## What we found when testing (2026-12-09)

We built this design in spec 006 (`s06_lead_agent.py`) and then chatted with it for real. It did what it was built
to do: "can I order a bigger amount of tea" called `start_lead`, it remembered "my name is Naeem" and "25 kg" across
messages, and with no email it saved nothing. But the real chat found weak spots. They are the plan for spec 007.

### Finding 1: the state machine only hears tool calls, not words

```text
you: i dont want to buy this
answer: No problem—there's no order or enquiry submitted.
you: hi
--- round 1 (step: collecting_lead) ---      ← still collecting!
```

The model understood the customer. But there was no tool for "cancel", so our code never heard it, and the step
stayed `collecting_lead`. **The model's words and the code's state disagreed.** Every later message still got the
"ask for name, email and quantity" prompt.

**Rule: if a decision matters, it must be a tool call (an event). The state machine cannot hear words.**

### Finding 2: a step's tool list can be too narrow

In `collecting_lead`, "what teas do you sell?" had no `list_teas`. The model answered from an old `list_teas` result
still in the history. Without that history, it would have had no way to answer. **A locked step still needs the tools
for normal questions**, just not the tools that skip ahead.

### Finding 3: a required field can be a dead end

"I don't have any email" meant this lead could never be saved, and the agent stayed stuck. A buyer of 25 kg was lost.
Fix for spec 007: a lead needs an email **or** a phone number.

### Finding 4: switching flows. Can the customer go back, or change topic?

A customer starts a bulk order, then says "actually, my last order arrived broken". With the spec 006 tables, the
complaint has nowhere to go. Three ways to allow it:

| Option | How | Problem |
|---|---|---|
| **1. Hub** (our choice) | Each collecting step gets a `go_back` tool → `browsing`. From `browsing`, the model can start any flow. | One extra round per switch. |
| 2. Direct moves | Add every "start the other flow" tool to every step, with a move for each | Moves grow fast: 3 flows need 6, 5 flows need 20. |
| 3. Fully dynamic | One tool, `go_to_step(step)`: the model picks any step | **The model controls the state.** The rulebook is gone. |

**"Dynamic" and "on rails" are not opposites.** The table may allow many moves. What matters is that every allowed move
is written down, and anything not in the table is forbidden. Option 3 removes that rule. Option 1 keeps it.

With a hub, the switch happens inside **one** customer message, because the loop keeps going:

| Round | Step | It calls | Step after |
|---|---|---|---|
| 1 | `collecting_lead` | `go_back` | `browsing` |
| 2 | `browsing` | `start_complaint` | `collecting_complaint` |
| 3 | `collecting_complaint` | (asks for the order number) | |

The hub also makes the machine **smaller**. A finished flow just returns to `browsing`, and the tool result tells the
model what to say (for example `{"ticket": "T-0001", "tell_customer": "..."}`). So the "done" steps like `lead_saved`
are no longer needed:

```text
                 ┌──── save_lead OK / go_back ────┐
                 ▼                                 │
            browsing ──start_lead──────▶ collecting_lead
            (hub)    ──start_complaint─▶ collecting_complaint
                 ▲                                 │
                 └── file_complaint OK / go_back ──┘
```

**What the hub does not do:** "pause the lead, file the complaint, then come back to the lead". That needs a **stack**
of steps, a list that remembers where you were. The half-finished lead is dropped instead. Its details are still in the
history, so the model may remember them, but the code does not keep them.

### Finding 5: a loophole in place B (found by reading the code)

If the model sends **two `save_lead` calls in one reply**, both run, and the lead is saved **twice**. Place B checks
against the step from the start of the round (`collecting_lead`), and both calls pass that check.

**Fix for spec 007:** a tool must be allowed in the step the model saw **and** in the step we are in right now.
After the first `save_lead`, the step has moved, so the second call is blocked. Spec 007 starts with a failing test for it.

### Finding 6: details live only in the history

"Naeem" and "25 kg" were only chat text. The code held them nowhere. If the history is ever shortened (section 4's
weak spot), they are gone. A real agent keeps them in the state, for example `state["lead"] = {"name": "Naeem"}`.
These are **custom state fields**, and LangGraph uses them heavily from section 7.

## How to design a step machine (2026-12-09)

The findings above lead to a few design rules. They came from two questions: "can a state machine go back?"
and "search tools are needed in every step, right?"

### A state machine can go back

Going back is just one more row in the table: `("collecting_lead", "go_back"): "browsing"`.
The real rule is: **only moves that are in the table are allowed.** Back, forward or sideways.

The order in section 5 could not go back, because the real world cannot: money that was paid cannot be "un-paid",
only refunded. That gives two kinds of state machine:

| Kind | What it follows | Going back? |
|---|---|---|
| **Thing machine** (section 5, the order) | The life of a real thing | Usually no. The order cannot un-ship. |
| **Conversation machine** (this section, `step`) | Where the chat is now | **Yes, it must.** People change their minds. |

### Look tools everywhere, action tools locked

| Group | What it does | Example | Allowed in |
|---|---|---|---|
| **Look tools** (read-only) | Only reads. Changes nothing. | `list_teas`, `look_up_tea`, search a knowledge base | **Every step.** A wrong call does no harm. |
| **Action tools** | Saves, sends, files, pays | `save_lead`, `file_complaint`, `issue_refund` | **Only their own step.** |

**The state machine exists to guard the action tools.** List the look tools once, and add them to every step:

```python
ALWAYS_TOOLS = ["list_teas", "look_up_tea"]
STEP_TOOLS = {"browsing": ["start_lead", "start_complaint"], "collecting_lead": ["save_lead", "go_back"]}
tools_now = ALWAYS_TOOLS + STEP_TOOLS[step]     # Finding 2 can't happen again
```

### Steps and workflows are not the same thing

- A **step** is where the chat is now. It decides which tools are allowed.
- A **workflow** is a path of steps from the hub and back, made to finish one job.

Spec 007 has **3 steps but 2 workflows**. `browsing` is the hub (home), not a workflow.
Small workflows fit in one step. A bigger one can need more steps:

```text
browsing → collecting_refund → waiting_for_approval → browsing
           └──────── one workflow, two steps ──────────┘
```

**Is it an agent or a workflow? Both.** In Anthropic's "Building effective agents", a *workflow* means the code picks
the path, and an *agent* means the model picks what to do next. A step machine mixes them:

| Level | Who decides | So it is... |
|---|---|---|
| **Between steps** (which workflow, when it ends) | The **table** in your code | a workflow: fixed rails |
| **Inside a step** (what to ask, which look tool, what to say) | The **model** | an agent: free to talk |

**The model drives freely inside the lane. The state machine decides which lanes exist.**

### Adding a workflow = adding a spoke

With a hub, a new workflow (for example refunds) is a few new rows. Lead and complaint do not change:

```python
STEP_TOOLS["browsing"]          += ["start_refund"]
STEP_TOOLS["collecting_refund"]  = ["issue_refund", "go_back"]
MOVES[("browsing", "start_refund")]           = "collecting_refund"
MOVES[("collecting_refund", "issue_refund")]  = "browsing"
MOVES[("collecting_refund", "go_back")]       = "browsing"
```

The limit: with about 20 workflows, the hub's tool list gets long and the model picks wrong more often.
Then you group them (a "money" hub, an "orders" hub). LangGraph calls a graph inside a graph a **subgraph** (Part C).

### The design checklist

1. **List the actions**: the tools that change something. No action means no step is needed.
2. **A new step only when the allowed actions change.** Not one step per question ("ask name", "ask email").
   One `collecting_lead` step, and `save_lead` checks that every field is there.
3. **Look tools in every step.** Action tools only in their own step.
4. **One hub, many spokes.** Every workflow starts and ends at the hub.
5. **No dead ends.** Every step has a way back to the hub (`go_back`). Test it, like section 5's "every state can be reached".
6. **Only code moves the step**, and only after a tool works. Words never move it (Finding 1).
7. **Actions that cannot be undone get extra guards.** No back move, and maybe a confirm step or a human check
   (section 14, interrupts). A duplicate lead is cheap. A double refund is not.

## What we found when testing spec 007 (2026-12-10)

Spec 007 (`s06_support_agent.py`) fixed Findings 1-5. Then we chatted with it for real. **The state machine did its
job**: every move was in the table, nothing wrong was saved, and `file_complaint` refused `1235` but took `lk-1235`.
But the chat showed a new idea:

> **The table decides which moves are POSSIBLE. The model still decides which possible move to TAKE.**

### Finding 7: an allowed move, at the wrong moment

```text
--- (step: collecting_complaint) ---        ← half-way through a green tea complaint
you: do you sell any other tea as well?
model asks:  go_back {"reason":"Customer wants to ask about other teas"}   ← should have stayed
```

`list_teas` was in the step, and the step prompt said "stay in this step". The model left anyway, and the complaint
was dropped. B cannot stop it, because `go_back` **is** allowed there. This is a "guide" problem, not an "enforce"
problem: **the step prompt guides, the tool filter enforces.** Only better wording (or keeping the details safe) helps.

### Finding 8: a format check cannot catch a made-up value

The model asked "is it **LK-1235**?", adding the `LK-` itself. Had it sent that straight away, the format check
(option A) would have said yes. **A check can only be as strong as the data it checks against.** A list of real
orders (option B) would have caught it.

### Finding 9: a question with no tool gets answered from memory

"Tell me about my complaint" had no tool. The model answered from the history. A `check_complaint(ticket)` would be a
**look tool**, so it belongs in `ALWAYS_TOOLS` (the same lesson as Finding 2).

### Carried into section 7
1. Sharper `go_back` wording: "only when the customer wants to stop this request; NOT for tea questions".
2. Keep half-collected details in the state (custom state fields), so leaving a step loses nothing.
3. A `check_complaint` look tool.

## Connects to
- **Section 4 (guards):** the round limit, `run_tool`'s safety net, and errors as tool results all stay.
  A blocked tool (B) and a bad email are just more error results.
- **Section 5 (order machine):** the same three parts. **The variable** is `state["step"]`. **The rulebook** is
  `STEP_TOOLS` + `MOVES`. **The referee** is the B check plus the C move. A tool call is the event.
- **Section 7 (LangGraph):** `state` becomes the graph's state, with `messages` and your `step` field.
- **Section 12 (`create_agent`):** the same step machine inside LangChain. A custom state field holds the step,
  `wrap_model_call` middleware picks the tools (place A), and tools return `Command` to move the step (place C).
- **Section 15 (capstone):** a support agent whose steps decide when it may file **a lead or a complaint**.
  This section builds the lead half.

## Try it yourself
No code. On paper or in a text file.

1. The first message is "Save my details: Sam, sam@example.com". In round 1 the model somehow asks for `save_lead`.
   Follow the code: which line stops it, what does the model get back, and what is the step after the round?
2. In `collecting_lead`, the customer types "Never mind, I'm just looking." What can the agent do with the current tables?
   What would you add so the customer can back out?
3. The model calls `start_lead` for "How much is green tea?". What does the customer see next? Is any data saved?

Then build it: `/new-spec vanilla_agent lead capture agent`.

## Check yourself
1. Name the 3 places the step plugs into the loop, and what each one does.
2. Why is hiding `save_lead` stronger than a prompt line like "only save a lead after you have their email"?
3. Who moves the step: the model or your code? When exactly?
4. What is a signal tool, and why does `start_lead` not save anything?

<details><summary>Answers</summary>

1. **A** before the call: send only this step's tools and this step's prompt. **B** when a tool is asked for: block it
   if it is not allowed in this step. **C** after a tool worked: move the step using `MOVES`.
2. A prompt line is a request; the model can ignore it. A tool that is not sent cannot be chosen from the list,
   and if the model writes its name anyway, the B check blocks it.
3. Your code. Only after a tool ran **and** its result has no `"error"`, and only if `MOVES` has that `(step, tool)` pair.
4. A tool whose only job is to tell your code something, here "this customer looks like a lead". It does not save,
   because at that moment we have no contact details yet. Saving happens later, in `save_lead`, after the details are checked.

</details>

## Sources
- No library docs needed: this section is plain Python on top of the Responses API calls from sections 1-4.
- [OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling):
  `tools` and `instructions` are sent with each call, so both can change from one call to the next.
- Lesson 05, "Where it sits in an agent": the 3 places (A, B, C), and "the step prompt guides, the tool filter enforces".
- Not checked yet: how the model behaves when the tool list changes between rounds of one question. The spec's real run will show it.
