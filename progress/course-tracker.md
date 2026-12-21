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
- [ ] 7.2 `StateGraph` from scratch (in progress) — the Part A agent as a graph: a model node, a tools node, a conditional edge. · lesson `lessons/07-2-stategraph-from-scratch.md`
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

# Part F — NVIDIA Agentic AI Professional (NCP-AAI), from scratch

**Start only after Parts A-E are done.** We learn everything again from zero, in a new project
(working name `ncp_aai`), with a new running example picked in its first intent. Nothing is reused from Parts A-E.

Full plan, exam facts and every reading: `progress/ncp-aai-roadmap.md`.
The numbers in brackets are the exam objectives a section covers (for example `2.4`).
A section is done only after: lesson, reading, build (or reading-only, where marked), **5 practice questions**, log.

## F0 — Start

- [ ] 16. Orientation and setup — the exam, the 53 objectives as a checklist, free NVIDIA API key, first Nemotron call.

## F1 — Agent architecture and design (Domain 1, 15%)

- [ ] 17. What an agent is, from zero — agent types; reactive vs deliberative vs hybrid. (1.8)
- [ ] 18. ReAct — reason, then act; by hand, then with LangGraph. (1.2)
- [ ] 19. Workflow patterns — prompt chains, routing, parallel, orchestrator-workers, stateful orchestration. (1.6)
- [ ] 20. Multi-agent systems — supervisor, network, hierarchy, handoffs. (1.5)
- [ ] 21. A2A and MCP — how agents talk to tools and to other agents. (1.3)
- [ ] 22. Knowledge graphs and GraphRAG. (1.7)
- [ ] 23. Designing for change and growth — modular, swappable, scalable. (1.8)

## F2 — Cognition, planning and memory (Domain 5, 10%)

- [ ] 24. Reasoning — chain-of-thought, self-consistency, tree of thoughts. (5.2)
- [ ] 25. Planning — plan-and-solve, plan-and-execute, re-planning. (5.3)
- [ ] 26. Memory — short-term vs long-term; episodic, semantic, procedural. (1.4, 5.1)
- [ ] 27. Stateful orchestration — long tasks, checkpoints, pause and resume. (5.4)
- [ ] 28. Learning from experience — Reflexion, Self-Refine. (5.5)

## F3 — Agent development (Domain 2, 15%)

- [ ] 29. Prompt engineering and dynamic prompt chains. (2.1)
- [ ] 30. Tools, APIs and structured output. (2.3)
- [ ] 31. Error handling — retry, backoff, circuit breaker, fallback. (2.4)
- [ ] 32. Multimodal models — text, image, audio. (2.2)
- [ ] 33. Streaming and conversation flow with feedback. (2.5)
- [ ] 34. Judging the agent's decisions. (2.6)

## F4 — Knowledge and data (Domain 6, 10%)

- [ ] 35. Embeddings and semantic search, from zero. (6.1)
- [ ] 36. RAG — chunking, retrieval, reranking, hybrid search. (6.1)
- [ ] 37. Vector databases — FAISS, Milvus, index types. (6.2)
- [ ] 38. ETL and data quality — documents in, clean data out. (6.3, 6.4)
- [ ] 39. Structured and unstructured data together; agentic RAG. (6.5)
- [ ] 40. RAG or fine-tuning? (6.5)

## F5 — Evaluation and tuning (Domain 3, 13%)

- [ ] 41. Evaluation basics — test sets, metrics, LLM-as-a-judge. (3.1)
- [ ] 42. Evaluating RAG — RAGAS. (3.1, 3.2)
- [ ] 43. Evaluating agents and benchmarks. (3.2)
- [ ] 44. User feedback and the data flywheel. (3.3)
- [ ] 45. Tuning — accuracy vs speed vs cost. (3.4)
- [ ] 46. From results to fixes — NeMo Helix. (3.5)

## F6 — Humans and agents (Domain 10, 5%)

- [ ] 47. User interfaces for agents. (1.1, 10.1)
- [ ] 48. Human-in-the-loop and escalation. (10.4)
- [ ] 49. Transparency and feedback loops. (10.2, 10.3)

## F7 — Safety, ethics and compliance (Domain 9, 5%)

- [ ] 50. Threats and audit trails — OWASP LLM and Agentic Top 10. (9.1)
- [ ] 51. Guardrails in layers, with NeMo Guardrails. (7.1, 9.2, 9.4)
- [ ] 52. Bias, toxicity and privacy. (9.2, 9.3)
- [ ] 53. Laws, standards and licences — EU AI Act, NIST AI RMF. (9.5)

## F8 — The NVIDIA platform (Domain 7, 7%)

- [ ] 54. Map of the NVIDIA stack (reading only).
- [ ] 55. NIM microservices. (7.2)
- [ ] 56. NeMo Agent Toolkit and what replaced it (Relay, Fabric, Helix). (7.3)
- [ ] 57. Fast inference — TensorRT-LLM and Dynamo-Triton (mostly reading). (7.4)
- [ ] 58. Multimodal pipelines on NVIDIA. (7.5)

## F9 — Deployment and scaling (Domain 4, 13%)

- [ ] 59. Docker from zero. (4.4)
- [ ] 60. Kubernetes from zero — load balancing, autoscaling. (4.1, 4.4)
- [ ] 61. MLOps and CI/CD. (4.2)
- [ ] 62. Load testing and profiling. (4.1, 4.3)
- [ ] 63. Cost and high availability. (4.5)

## F10 — Run, monitor, maintain (Domain 8, 7%)

- [ ] 64. Observability — logs, traces, metrics. (8.1, 8.2)
- [ ] 65. Dashboards and GPU metrics. (8.1)
- [ ] 66. Comparing versions and retraining. (8.3, 8.4)
- [ ] 67. Uptime and trust. (8.5)

## F11 — Capstone and exam

- [ ] 68. Capstone — one production-shaped multi-agent system that uses every module.
- [ ] 69. Exam prep — all practice questions again, two timed mock exams, then book the exam.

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
