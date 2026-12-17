# Glossary

Short, simple explanations of the terms, features and ideas used in this project.
Each entry is 2-3 lines. Grouped by topic, A-Z inside each group.

**Contents:** [Model calls](#model-calls) · [Agents](#agents) · [State machines](#state-machines) · [The agent stack](#the-agent-stack) · [LangGraph](#langgraph) · [LangChain](#langchain) · [How we work (SDLC)](#how-we-work-sdlc) · [Claude Code](#claude-code)

---

## Model calls

### call_id
The ID that links a tool request to its result, e.g. `"call_1"`. The model puts it on each `function_call` item.
Your `function_call_output` must use the same `call_id`, so the model knows which result answers which request.

### Function call item
An output item where the model asks your code to run a tool, instead of answering.
It has `type: "function_call"`, a `name`, a `call_id`, and `arguments` as a JSON **string**, e.g. `'{"tea": "oolong"}'`.

### Function call output
The item your code adds to the history after running a tool:
`{"type": "function_call_output", "call_id": "call_1", "output": '{"price": 12.0, "in_stock": 0}'}`. The output is a string.

### Instructions
Standing guidance sent with every model call, separate from the chat. Often called the "system prompt".
In OpenAI's Responses API it is the `instructions=` parameter, e.g. `"You are a support agent for a tea shop."`

### Output item
One piece of a model's reply. In the Responses API, `response.output` is a list of items, each with a `type`:
`"reasoning"`, `"message"` or `"function_call"`. The answer text is in the `"message"` item.

### Parallel tool calls
Several `function_call` items in one model reply. Example: "How much is black and green?" gives two
`look_up_tea` requests at once. Your code runs each one and sends back each result with its own `call_id`.

### Reasoning tokens
Hidden "thinking" the model does before it answers. You never see the text, but you pay for it as output tokens.
They also count toward `max_output_tokens`. Shown in `usage.output_tokens_details.reasoning_tokens`.

### Role
Who said a message in the chat history: `user` (the person, or your code) or `assistant` (the model).
Example: `{"role": "user", "content": "Do you sell green tea?"}`.

### Stateless
Keeps nothing between calls. The model API is stateless: each call starts from zero,
so your code must send the whole message history every time.

### Strict mode
`"strict": True` on a tool. The model's arguments then always match your schema exactly.
It needs `"additionalProperties": False`, and every property listed in `required`.

### Token
A small piece of text, about 3-4 characters of English. Models read and write in tokens,
and you pay per token, for input and output. Limits like `max_output_tokens` are counted in tokens.

### Tool schema
The description of a tool that you send to the model in `tools=`: its `name`, a `description`, and its
`parameters` (a JSON schema). The model reads only this, never your Python function.

## Agents

### Action tool
A tool that changes something: it saves, sends, files or pays. A wrong call can do harm, so a step machine
allows it only in its own step. Example: `save_lead`, `file_complaint`. The opposite of a look tool.

### Agent
A program that lets a model decide what to do next, in a loop: call a tool, read the result, decide again.
It stops when the model writes a reply instead of asking for a tool.

### Agent loop
The `while` loop at the heart of every agent: send messages to the model; if it asks for a tool,
run the tool, add the result to the messages, and go again. If not, return its reply.

### Agent state
The dict that holds everything the chat keeps between messages: `{"step": "browsing", "history": [...]}`.
In section 7, LangGraph calls this the graph's state.

### Error as a tool result
Sending a tool's error back to the model as a normal `function_call_output`, instead of crashing.
Example: `{"error": "We do not sell jasmine. Call list_teas for the names."}`. The model reads it and recovers.

### Guard
A check in your code that stops a bad outcome, whatever the model does.
Examples: a round limit, or a `try/except` around every tool run.

### Hub step
The "home" step of a step machine. Every workflow starts from it and comes back to it, so the customer can
change their mind. Example: `browsing` in `s06_support_agent.py`. Adding a workflow adds one spoke, not new links everywhere.

### Lead
A customer who wants to buy, especially in bulk, whose contact details we save for the sales team.
Example: `{"name": "Sam", "email": "sam@example.com", "quantity": "20 kg green"}`. It is personal data: never commit it.

### Look tool (read-only tool)
A tool that only reads and changes nothing. A wrong call does no harm, so it can be in every step.
Example: `list_teas`, `look_up_tea`, a knowledge-base search. In code: `ALWAYS_TOOLS`.

### Message history
The list of all messages so far (user, model, tool results). The model remembers nothing between calls,
so your code sends the whole list every time.

### Round (tool round)
One trip around the agent loop: one model call, plus running the tools it asked for.
"What's your cheapest tea in stock?" may take 3 rounds: list the teas, look them up, answer.

### Round limit (step limit)
The most rounds the agent loop may run before it gives up, e.g. `MAX_ROUNDS = 5`.
`for rounds in range(1, MAX_ROUNDS + 1)` always ends; `while True` can run forever.

### Signal tool
A tool that does no real work. It only tells your code something, so your code can act on it.
Example: `start_lead` saves nothing; it tells the code "this customer looks like a lead", and the code moves the step.

### Step (agent step)
The agent's current state, like `browsing` or `collecting_lead`. It picks the tools and the step prompt.
Only your code moves it, after a tool worked. (Not the same as a "step limit", which counts rounds.)

### Step prompt
Extra instructions for the current step only, added to the main instructions on each call.
Example: "Ask for their name, email and how much tea they need." It is not saved in the history.

### Stop condition
The rule that ends the agent loop. Ours: the model's reply has **no** `function_call` items.
Some text in the reply is not enough. "Let me check..." plus a tool request means keep going.

### Tool (tool call)
A function your code offers the model, described by a [tool schema](#tool-schema).
The model never runs it. It returns a [function call item](#function-call-item) like
`look_up_tea` `'{"tea": "oolong"}'`. Your code runs it and sends back a [function call output](#function-call-output).

### Tool dispatch
Picking the right function from the tool name the model sent. The simplest way is a dict:
`TOOL_FUNCTIONS = {"list_teas": list_teas, "look_up_tea": look_up_tea}`, then `TOOL_FUNCTIONS[call.name]`.

### Tool filter
Sending the model only the tools the current step allows. A tool that is not sent cannot be chosen.

### Workflow
A plan of steps that you draw in advance. You decide the path, not the model (in an agent, the model decides).
Example: find the price → add postage → write the receipt. In LangGraph, a workflow is a graph.
Example: in `browsing` the model gets `list_teas`, `look_up_tea` and `start_lead`, but not `save_lead`.

## State machines

### Event
Something that happens and may move the machine to a new state. Events are actions (verbs).
Example: `pay`, `ship`, `cancel`. If the current state has no rule for the event, it is refused.

### Final state
A state with no moves out. The story ends there.
Example: a tea order that is `cancelled` or `refunded`.

### Start state
The state every new thing begins in.
Example: every new tea order starts as `placed`.

### State
Where the system is right now, from a fixed list. Example: an order is `placed`, `paid` or `shipped`.

### State machine
A set of states and the allowed moves between them. Anything not in the list of moves cannot happen.
Example: an order cannot go from `placed` to `shipped` without `paid`.

### Transition
One allowed move from one state to another, caused by an event.
Example: the event "payment received" moves an order from `placed` to `paid`.

### Transition table
All the allowed moves of a state machine, written as data in one place.
Example: `{("placed", "pay"): "paid", ...}`. Any move not in the table is forbidden by default.

## The agent stack

### Framework (agent framework)
Ready-made building blocks for agents (models, tools, the agent loop), so you write less code.
Example: LangChain and its `create_agent`. Frameworks usually run on top of a runtime.

### Harness (agent harness)
A complete, ready-made agent with tools already included (planning, files, helpers). You mostly configure it.
Example: Deep Agents, Claude Agent SDK.

### Runtime (agent runtime)
The part that runs your steps and looks after them: keeps the state, saves progress, pauses, recovers after a crash.
Example: LangGraph. A recipe lists the steps; the runtime is the kitchen manager who runs them.

## LangGraph

### Conditional edge (routing function)
An arrow that picks the next node. A small routing function reads the state and returns the next node's name.
It changes nothing; it only points. Example: `"complaint_flow"` if `kind` is `"complaint"`, else `"sales_flow"`.

### Edge
A link that says which node runs next. A conditional edge picks the next node from the state,
for example "if the model asked for a tool, go to `tools`; else stop".

### Node
One step of work in a graph: a function that reads the state and returns an update to it.
Example: the `model` node calls the model; the `tools` node runs the tools it asked for.

### Recursion limit
LangGraph's round limit: the most steps one run may take. Past it, LangGraph raises `GraphRecursionError`.
Set it with `{"recursion_limit": 10}` in the config. The Python default is very high (10,007 since 1.1.4).

### Reducer
The rule for how an update joins the state: replace the old value (the default), or add to it.
`Annotated[list, operator.add]` means "add new items to the list". Needed when parallel nodes write the same key.

### Send
Run one node many times in parallel, each time with its own small input. You use it when the number is only known
while the graph runs. Example: `Send("price_item", {"tea": "green"})`, once for each tea in the basket.

### StateGraph
LangGraph's class for building a state machine: you add nodes, edges and a state shape, then compile it.
The compiled graph runs the loop for you.

### Super-step (tick)
One round of the graph. Nodes that run in parallel share the same tick: they all start from the same state,
and their updates are merged when they all finish. The recursion limit counts ticks.

## LangChain

### create_agent
LangChain's ready-made agent (`from langchain.agents import create_agent`). It builds a LangGraph graph
for you: model node, tools node, and the loop between them.

### Middleware
Hooks that run around each step of `create_agent`, such as before or around every model call.
Example: `wrap_model_call` can change the prompt and the tools for the current step.

## How we work (SDLC)

### Hook (Claude Code hook)
A script Claude Code runs before a tool call. It can block the call.
Here: `protect_env` keeps `.env` private, and `spec_gate` blocks code without an approved plan.

### Intent, spec, plan
The three files written before code. Intent = what and why, in your words. Spec = how it must behave.
Plan = which files change, in what order, and how we prove it works.

### Plan mode
A read-only mode of Claude Code: it can read and think, but not change files.
We use it to make the build plan before any code is written.

## Claude Code

### Slash command
A saved prompt you run by typing `/name`. Here: `/lesson`, `/new-spec`, `/plan`, `/log-progress`.
They live in `.claude/commands/`.
