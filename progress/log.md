# Progress Log

Newest entry at the top. Each entry: what we did, what we learned, what is next.

---

## 2026-12-17 — Section 7.1: workflows in LangGraph

**Done**
- Lesson 7.1 (`lessons/07-1-workflows-in-langgraph.md`): five workflow shapes and three traps.
- New project `langgraph_agent` with five small demos in `workflows/`: sequential, parallel, conditional, loop, `Send`. No model, so $0.
- 43 new tests. Whole repo: 236 passed.
- Added 5 glossary terms: Conditional edge, Reducer, Send, Super-step (tick), Workflow.
- Spec `langgraph_agent/001-workflow-shapes` is now `Tested`. Section 7.1 is ticked.

**Learned**
- Parallel steps run in the same tick. Their updates are merged when the tick ends.
- Two steps that write the same key need a reducer (`Annotated[list, operator.add]`). Without one you get `InvalidUpdateError`.
- A loop needs an exit, and `recursion_limit` is the safety net. It counts one more tick than the node runs you see.
- `invoke` returns only the final state. `stream` gives a piece after each tick. We use `stream` in the demos to show every tick.
- `StateGraph(OrderState)` gets only the shape of the state. The data goes in at `invoke` or `stream`.

**Next**
- Section 7.2: the Part A agent as a `StateGraph`, with the model inside a node.
- Maybe add glossary terms: stream mode, `invoke` / `stream`.

---

## 2026-11-23 — Project set up

**Done**
- Created this repo with the same learning setup as `livekit-voice-agents-mastery`:
  lesson → intent → spec → plan → build → test → log.
- Two hooks: `protect_env` (keys stay private) and `spec_gate` (no code without an approved plan), with tests.
- Wrote the 15-section curriculum in `progress/course-tracker.md`, from one model call to a step machine in `create_agent`.

**Learned**
- `create_agent` is not separate from a state machine. LangGraph is a library for state machines,
  and `create_agent` is a ready-made one built with it.
- A business "step" (like `complaint_filed`) is a smaller state machine inside the agent's state.

**Next**
- Choose the model provider (OpenAI or Anthropic) and the made-up shop.
- `/lesson 1` — one model call.
