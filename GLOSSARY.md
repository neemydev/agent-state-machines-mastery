# Glossary

Short, simple explanations of the terms, features and ideas used in this project.
Each entry is 2-3 lines. Grouped by topic, A-Z inside each group.

**Contents:** [Model calls](#model-calls) · [Agents](#agents) · [State machines](#state-machines) · [LangGraph](#langgraph) · [LangChain](#langchain) · [How we work (SDLC)](#how-we-work-sdlc) · [Claude Code](#claude-code)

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

### Agent
A program that lets a model decide what to do next, in a loop: call a tool, read the result, decide again.
It stops when the model writes a reply instead of asking for a tool.

### Agent loop
The `while` loop at the heart of every agent: send messages to the model; if it asks for a tool,
run the tool, add the result to the messages, and go again. If not, return its reply.

### Message history
The list of all messages so far (user, model, tool results). The model remembers nothing between calls,
so your code sends the whole list every time.

### Tool (tool call)
A function your code offers the model, described by a [tool schema](#tool-schema).
The model never runs it. It returns a [function call item](#function-call-item) like
`look_up_tea` `'{"tea": "oolong"}'`. Your code runs it and sends back a [function call output](#function-call-output).

## State machines

### State
Where the system is right now, from a fixed list. Example: an order is `placed`, `paid` or `shipped`.

### State machine
A set of states and the allowed moves between them. Anything not in the list of moves cannot happen.
Example: an order cannot go from `placed` to `shipped` without `paid`.

### Transition
One allowed move from one state to another, caused by an event.
Example: the event "payment received" moves an order from `placed` to `paid`.

## LangGraph

### Edge
A link that says which node runs next. A conditional edge picks the next node from the state,
for example "if the model asked for a tool, go to `tools`; else stop".

### Node
One step of work in a graph: a function that reads the state and returns an update to it.
Example: the `model` node calls the model; the `tools` node runs the tools it asked for.

### StateGraph
LangGraph's class for building a state machine: you add nodes, edges and a state shape, then compile it.
The compiled graph runs the loop for you.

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
