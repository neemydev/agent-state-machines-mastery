# Curriculum Tracker

Our own curriculum: from one model call to a state machine that controls an agent.
Each section has a lesson note in `lessons/` and, when it builds code, a spec in `specs/`.

Mark `[x]` when a section is done. Add the spec number we built for it, if any.
Mark a section "(in progress)" while we work on it.

```text
Layer 4  Business steps        a step field + rules that change the prompt and tools   (sections 6, 12)
Layer 3  create_agent          a ready-made graph + middleware hooks                    (sections 10-12)
Layer 2  LangGraph StateGraph  a library for state machines: nodes, edges, state        (sections 7-9)
Layer 1  A plain Python loop   while the model asks for a tool: run it, send it back    (sections 3-4)
Layer 0  The model API         messages in, one message out                            (sections 1-2)
```

## Part A — What an agent is (no frameworks) · project `vanilla_agent`

- [X] 1. One model call — messages in, one message out. The model remembers nothing; you keep the history. · spec `vanilla_agent/001-one-model-call`
- [X] 2. One tool call — the model asks for a tool; your code runs it and sends the result back. · spec `vanilla_agent/002-one-tool-call`
- [X] 3. The agent loop — step 2 inside a `while` loop. This is an agent. · spec `vanilla_agent/003-agent-loop`
- [X] 4. Where the loop hurts — step limits, tool errors, more tools. Why frameworks exist. · spec `vanilla_agent/004-loop-guards`

## Part B — What a state machine is · project `vanilla_agent`

- [X] 5. State machine basics — states, events, transitions. Example: an order goes `placed → paid → shipped`. · spec `vanilla_agent/005-order-state-machine`
- [X] 6. A state machine that controls an agent — a `step` field picks the prompt and the tools; tools move the step. · spec `vanilla_agent/006-lead-capture-agent` · spec `vanilla_agent/007-leads-and-complaints`

## Part C — LangGraph, the state machine library · project `langgraph_agent`

- [X] 7.0 LangGraph: the big picture (mini lesson, no code) — what LangGraph is, why we use it instead of only LangChain, and all its main parts: state, nodes, edges, reducers, `Command`, checkpointers, interrupts, and more.
- [X] 7.1 Workflows in LangGraph (code) — build the basic shapes as small graphs: sequential, parallel, conditional, loop (and a taste of `Send`). Tea shop examples. · spec `langgraph_agent/001-workflow-shapes`
- [ ] 7.2 `StateGraph` from scratch — the Part A agent as a graph: a model node, a tools node, a conditional edge.
- [ ] 8. State and reducers — how nodes return updates; `MessagesState`; append vs replace.
  - Carried over from spec 007 (lesson 06, Findings 6-7): keep half-collected details (the lead, the complaint) in the state as custom fields, so leaving a step loses nothing.
- [ ] 9. `Command` — a tool that changes state, not only returns text.
  - Carried over from spec 007 (lesson 06, Findings 7 and 9): the step machine comes back; sharper `go_back` wording; a `check_complaint` look tool.

## Part D — `create_agent` · project `langchain_agent`

- [ ] 10. `create_agent` basics — the same agent in a few lines, and what it builds underneath.
- [ ] 11. Middleware — `before_model`, `after_model`, `wrap_model_call`.
- [ ] 12. A step machine inside `create_agent` — a custom state field, `wrap_model_call` picks the tools, tools return `Command`.

## Part E — State across turns · project `persistent_agent`

- [ ] 13. Checkpointer and `thread_id` — how the agent remembers between user messages.
- [ ] 14. Interrupts — pause the graph, ask a human, resume.
- [ ] 15. Capstone — design and build a support agent whose steps decide when it may file a lead or a complaint.

## Running example

All four projects build the same kind of agent: a support agent for a made-up shop.
It can answer questions with a fake catalog tool, and later file a complaint or a lead.
The same agent, one layer higher each time, makes the comparison clear. We pick the shop in the first intent.

---

# Side tasks

- [ ] Streaming status messages — after section 3. Stream the agent loop and show live status in the terminal
  ("Checking the tea catalog...") from `response.output_item.added` events, and the answer word by word
  from `response.output_text.delta`. Spec: `vanilla_agent/00X-streaming-status`.

---

# Side courses and docs

## LangChain docs and Academy

Docs: https://docs.langchain.com · Academy (free): https://academy.langchain.com
Read the matching page with each section (use `/lesson`, which checks the `langchain-docs` MCP server).

- [ ] LangGraph: Graph API (state, nodes, edges, reducers) — with sections 7-8
- [ ] LangGraph: `Command` — with section 9
- [ ] LangChain: Agents (`create_agent`) — with section 10
- [ ] LangChain: Middleware — with section 11
- [ ] LangChain: Multi-agent handoffs ("single agent with middleware") — with section 12
- [ ] LangGraph: Persistence (checkpointers, threads) — with section 13
- [ ] LangGraph: Interrupts (human-in-the-loop) — with section 14
- [ ] LangChain Academy: Introduction to LangGraph — after Part C

## Anthropic — The AI-native SDLC playbook

Course: https://academy.claude.com/courses/ai-native-sdlc-playbook
Article: https://claude.com/resources/articles/the-ai-native-sdlc-playbook
This is the workflow this project uses (see `specs/README.md`).

- [X] Adopted in this project: lesson → intent → spec → plan, plan mode, hooks as gates (2026-11-23)
- [ ] Read the whole playbook
- [ ] Later: continuous evals for the capstone agent
