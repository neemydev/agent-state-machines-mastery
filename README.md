<div align="center">

# Agentic AI Mastery

**Learning how AI agents work — from a plain Python loop to LangChain's `create_agent` —
and how a state machine controls what an agent may do.
Then, from scratch, everything the NVIDIA Agentic AI Professional (NCP-AAI) exam covers.**

[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-state%20machines-1C3C3C)](https://docs.langchain.com)
[![LangChain](https://img.shields.io/badge/LangChain-create__agent-1C3C3C)](https://docs.langchain.com)
[![uv](https://img.shields.io/badge/uv-package%20manager-DE5FE9)](https://docs.astral.sh/uv/)
[![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)](tests/)

[Projects](#-the-four-projects) ·
[The layers](#-the-layers) ·
[Quick start](#-quick-start) ·
[How this repo is built](#-how-this-repo-is-built) ·
[Learning notes](#-learning-notes)

<sub>A personal learning project.</sub>

</div>

---

## 🎯 The four projects

The same support agent, built four times, one layer higher each time. Comparing them is the lesson.

| | Project | What it builds | Status |
|:---:|---|---|:---:|
| 🧱 | `projects/vanilla_agent/` | The agent loop and a step machine in plain Python | 🟡 Sections 1-6 |
| 🕸️ | `projects/langgraph_agent/` | The same agent as a LangGraph `StateGraph` | 🟡 Section 7.1 |
| 🧩 | `projects/langchain_agent/` | The same agent with `create_agent` and middleware | ⏳ Planned |
| 💾 | `projects/persistent_agent/` | Memory across turns, pauses for a human, capstone | ⏳ Planned |

### 🧱 vanilla_agent, section by section

Each code file starts with its section number (`s01_`, `s02_`, ...), so the files sort in the order they were learned.
Run any of them with `uv run python -m vanilla_agent.<file name without .py>`.

| # | Section | Lesson | Spec | Code |
|:---:|---|---|---|---|
| 1 | One model call | [01](lessons/01-one-model-call.md) | [001](specs/vanilla_agent/001-one-model-call/) | [s01_chat.py](projects/vanilla_agent/src/vanilla_agent/s01_chat.py) · [s01_session.py](projects/vanilla_agent/src/vanilla_agent/s01_session.py) · [s01_view.py](projects/vanilla_agent/src/vanilla_agent/s01_view.py) |
| 2 | One tool call | [02](lessons/02-one-tool-call.md) | [002](specs/vanilla_agent/002-one-tool-call/) | [s02_one_tool_call.py](projects/vanilla_agent/src/vanilla_agent/s02_one_tool_call.py) |
| 3 | The agent loop | [03](lessons/03-agent-loop.md) | [003](specs/vanilla_agent/003-agent-loop/) | [s03_agent_loop.py](projects/vanilla_agent/src/vanilla_agent/s03_agent_loop.py) |
| 4 | Where the loop hurts (guards) | [04](lessons/04-where-the-loop-hurts.md) | [004](specs/vanilla_agent/004-loop-guards/) | [s04_guarded_agent.py](projects/vanilla_agent/src/vanilla_agent/s04_guarded_agent.py) |
| 5 | State machine basics | [05](lessons/05-state-machine-basics.md) | [005](specs/vanilla_agent/005-order-state-machine/) | [s05_order_machine.py](projects/vanilla_agent/src/vanilla_agent/s05_order_machine.py) |
| 6 | A state machine controls an agent | [06](lessons/06-state-machine-controls-an-agent.md) | [006](specs/vanilla_agent/006-lead-capture-agent/) · [007](specs/vanilla_agent/007-leads-and-complaints/) | [s06_lead_agent.py](projects/vanilla_agent/src/vanilla_agent/s06_lead_agent.py) · [s06_support_agent.py](projects/vanilla_agent/src/vanilla_agent/s06_support_agent.py) |

### 🕸️ langgraph_agent, section by section

One folder per topic. Run any file with `uv run python -m langgraph_agent.<folder>.<file name without .py>`,
for example `uv run python -m langgraph_agent.workflows.s07_loop`.

| # | Section | Lesson | Spec | Code |
|:---:|---|---|---|---|
| 7.0 | LangGraph: the big picture (no code) | [07.0](lessons/07-0-langgraph-big-picture.md) | — | — |
| 7.1 | Workflows in LangGraph (no model) | [07.1](lessons/07-1-workflows-in-langgraph.md) | [001](specs/langgraph_agent/001-workflow-shapes/) | [workflows/](projects/langgraph_agent/src/langgraph_agent/workflows/): [s07_sequential.py](projects/langgraph_agent/src/langgraph_agent/workflows/s07_sequential.py) · [s07_parallel.py](projects/langgraph_agent/src/langgraph_agent/workflows/s07_parallel.py) · [s07_conditional.py](projects/langgraph_agent/src/langgraph_agent/workflows/s07_conditional.py) · [s07_loop.py](projects/langgraph_agent/src/langgraph_agent/workflows/s07_loop.py) · [s07_send.py](projects/langgraph_agent/src/langgraph_agent/workflows/s07_send.py) |

## 🧭 The layers

```text
Layer 4  Business steps        idle → complaint_filed → ...  (a field in the state + rules)
            ▲ lives inside
Layer 3  create_agent          a ready-made graph: model → tools → model → ... → reply
            ▲ built with
Layer 2  LangGraph StateGraph  nodes (do work), edges (what runs next), state (shared data)
            ▲ automates
Layer 1  A plain Python loop   while the model asks for a tool: run it, send the result back
            ▲ calls
Layer 0  The model API         messages in, one message out. No memory, no tools run.
```

The full 15-section curriculum: [`progress/course-tracker.md`](progress/course-tracker.md).
New to these words? See the [glossary](GLOSSARY.md).

## 🚀 Quick start

You need: **Python 3.13** and **[uv](https://docs.astral.sh/uv/)**.

```bash
git clone <this repo>
cd agentic-ai-mastery

cp .env.example .env      # then fill in your own key
uv sync                   # install dependencies
uv run pytest             # run the tests
```

## 🛠️ How this repo is built

Every feature is learned, then planned, then coded, following Anthropic's
[AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook).
Each step writes a file, and each file is approved before the next step starts.

```text
lesson  →  intent.md  →  spec.md  →  plan.md  →  build  →  tested
 learn      what/why     behavior    files+proof   code     proof in plan.md
```

```text
.
├── projects/            # the four agent projects
├── lessons/             # one lesson note per curriculum section
├── specs/               # intent → spec → plan for every feature
├── tests/               # repo-level tests (the hooks)
├── progress/            # learning diary and curriculum tracker
└── GLOSSARY.md          # every key term, in 2-3 simple lines
```

## 📚 Learning notes

| | |
|---|---|
| 📘 Curriculum | [`progress/course-tracker.md`](progress/course-tracker.md) |
| 📝 Lesson notes | [`lessons/`](lessons/) |
| 📖 Glossary | [`GLOSSARY.md`](GLOSSARY.md) |
| 📅 Learning diary | [`progress/log.md`](progress/log.md) |
| 🔎 Docs | [LangChain docs](https://docs.langchain.com) · [LangChain Academy](https://academy.langchain.com) |
| 🧪 How we work | [AI-native SDLC playbook](https://academy.claude.com/courses/ai-native-sdlc-playbook) |

---

<div align="center">
<sub>Built while learning, by <a href="https://github.com/neemydev">neemydev</a>.</sub>
</div>
