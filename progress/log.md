# Progress Log

Newest entry at the top. Each entry: what we did, what we learned, what is next.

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
