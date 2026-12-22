# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Agent State Machines — Learning Project

This project is for **learning how AI agents work, from a plain Python loop up to
LangChain's `create_agent`, and how a state machine controls an agent**.
The user is the learner and learns by doing. Claude is the instructor: explain each idea simply
before using it, explain the code you write, and suggest small "try it yourself" tasks.
The user starts as a beginner here. Never skip a step because it "looks obvious".

## The four projects

Each project builds the same kind of agent, one layer higher. Comparing them is the lesson.
Each has its own folder in `projects/` and its own specs in `specs/`.
The repo will be published on GitHub, so keep it clean and secret-free.

| Project | Code | Specs | Curriculum part |
|---|---|---|---|
| Vanilla agent | `projects/vanilla_agent/` | `specs/vanilla_agent/` | A + B: the agent loop and a hand-made state machine (sections 1-6) |
| LangGraph agent | `projects/langgraph_agent/` | `specs/langgraph_agent/` | C: `StateGraph`, reducers, `Command` (sections 7-9) |
| LangChain agent | `projects/langchain_agent/` | `specs/langchain_agent/` | D: `create_agent`, middleware, steps (sections 10-12) |
| Persistent agent | `projects/persistent_agent/` | `specs/persistent_agent/` | E: checkpointer, interrupts, capstone (sections 13-15) |

The full curriculum and progress: `progress/course-tracker.md`.

## How the code is laid out

- **The model.** OpenAI's Responses API (`client.responses.create`), model `gpt-6-luna`.
  Settings live in one place: `projects/vanilla_agent/src/vanilla_agent/config.py`. Key: `OPENAI_API_KEY`.
- **One module per spec, kept as a snapshot.** Each spec adds a NEW file. It does not change the
  file before it, so the learner can compare them side by side:
  `s01_chat.py` + `s01_session.py` + `s01_view.py` (001) → `s02_one_tool_call.py` (002) → `s03_agent_loop.py` (003)
  → `s04_guarded_agent.py` (004) → `s05_order_machine.py` (005, a state machine with no AI)
  → `s06_lead_agent.py` (006, a `step` picks the tools; leads saved to `data/leads.jsonl`, which is git-ignored).
  → `s06_support_agent.py` (007, a hub step with two workflows, leads + complaints; look tools in every step;
  complaints saved to `data/complaints.jsonl`).
  New parts are marked with comments like `# GUARD 1`.
  Some code (the tea tools, `INSTRUCTIONS`) is copied on purpose. Don't "clean it up" into a shared module.
- **File names start with the section number.** A new code file is `sNN_<name>.py` (NN = section, two digits),
  and its tests are `tests/test_sNN_<name>.py`. Not `NN_<name>.py`: Python cannot import a name that starts with a digit.
  Shared files keep plain names: `config.py`, `__init__.py`, `conftest.py`. Old specs 001-004 still use the old names (history).
- **The made-up shop.** "Leaf & Kettle", a tea shop. Tools return JSON strings. Prices in GBP.
- **History is the memory.** The code appends every output item (reasoning items too) to `history`,
  then sends the whole list on each call. Tool results go back as `function_call_output` items.
- **Testable `main`.** Scripts take `main(input_fn=input, client=None)`, so tests pass a fake input and a fake client.
- **The fake model** is in `projects/vanilla_agent/tests/conftest.py`, given as pytest fixtures:
  `fake_client`, `make_response`, `make_tool_calls`, `connection_error`, `auth_error`.
  It builds REAL SDK `Response` objects (`Response.model_validate`), so a wrong shape fails at once.
  The fake also records every request in `client.calls`, so a test can check what was sent.
- **langgraph_agent: one folder per topic.** `src/langgraph_agent/workflows/` (7.1) holds one file per workflow shape:
  `s07_sequential.py`, `s07_parallel.py`, `s07_conditional.py`, `s07_loop.py`, `s07_send.py`. No model: every node
  is a plain function. Each file has the same parts in order: prices, state, nodes, routing function, `build_graph()`,
  `run_in_ticks()`, `main()`. Tests mirror the folders: `tests/workflows/test_s07_<shape>.py`.
  Run one: `uv run python -m langgraph_agent.workflows.s07_loop`. Later sections get their own folder next to `workflows`.
- **New project.** Add it to `members` in the root `pyproject.toml`, and to the root `dependencies`
  plus `[tool.uv.sources]`, so `uv run pytest` at the root can import it.

## How we work (from Anthropic's AI-native SDLC playbook)

Every piece of work goes through these steps. Each step writes a file. The user approves each one.

1. **Lesson** → `lessons/NN-<topic>.md` (the idea explained, before any code) — `/lesson`
2. **Intent** → `specs/<project>/NNN-<feature>/intent.md` (what and why, in the user's words) — `/new-spec`
3. **Spec** → `spec.md` in the same folder (how it must behave)
4. **Plan** → `plan.md`, made in **plan mode** (read-only) — `/plan`
5. **Build** → `projects/<project>/` — only while the project has an open plan (Approved or Built)
6. **Test** → run the tests, paste the output into plan.md
7. **Log** → `/log-progress`

Set a status to `Approved` only after the user says yes in the chat. Details: `specs/README.md`.
A small section (for example "one model call") may use a spec folder with only `plan.md`.

## Rules

- **Docs, not memory.** LangChain and LangGraph change fast. Before writing their code, check the
  `langchain-docs` MCP server and the matching skill (`ecosystem-primer`, `langchain-fundamentals`,
  `langchain-middleware`, `langgraph-fundamentals`, `langgraph-persistence`, `langgraph-human-in-the-loop`).
- **By hand first.** Build each idea in plain Python before using the library that does it.
  Then name what the library saved us.
- **Proof before "done".** Run the tests and show the output. A bug fix starts with a failing test.
- **Tests without a model where possible.** Use a fake model for the loop and state logic, so tests are
  free and give the same result every time. Tests that need an API key are skipped (not failed) when it is missing.
- **Git: the user commits, not Claude.** Never run `git commit` or `git push`. At the end of a piece of work,
  give the user a ready-to-copy commit message. Never add `Co-Authored-By` or any Claude/AI attribution.
- **Branches: work directly on `main`.** The user chose this on 2026-12-08. No feature branches and no
  Pull Requests unless the user asks for one. The user commits and pushes to `main`.
- **Secrets.** Never read, print or change `.env`. Code loads it with python-dotenv. New key names go in `.env.example` (empty values).
- **No work code here.** This repo is public. Never copy code, names, prompts or data from the user's
  work projects into it. Use made-up examples.

## Glossary

`GLOSSARY.md` — one file, grouped by topic, A-Z inside each group. Each entry: 2-3 simple lines.
Add terms the user asks for. When a new key term comes up, **suggest** adding it (don't add without asking).

## Commands

- Tests (all): `uv run pytest` · one project: `uv run pytest projects/<project>`
- One test: `uv run pytest projects/vanilla_agent/tests/test_s03_agent_loop.py::<test_name>` (add `-v` to see names)
- Hook tests only: `uv run pytest tests/test_hooks.py`
- Tests that call the real API carry `@pytest.mark.skipif(not API_KEY, ...)`. With no key, `4 skipped` is normal.
- uv workspace: each project is a package listed in the root `pyproject.toml` (`[tool.uv.workspace] members`).
  Add a package to one project: `uv add --package <name> <package>` · root dev tools: `uv add --dev <package>`
- Run a lesson script: `uv run python -m <package>.<module>`

## Hooks (always on, in `.claude/settings.json`)

- `protect_env.py` — blocks any tool or command that touches `.env`.
- `spec_gate.py` — blocks code in `projects/<project>/` unless `specs/<project>/*/plan.md` is Approved or Built.
- Their tests: `tests/test_hooks.py`.
- `spec_gate.py` only watches the file tools (Edit/Write). It does not watch Bash. Don't use Bash to get around it.
- The hooks run with plain `python` (not `uv run`). They use only the standard library, so any Python 3 works.

## Courses and docs

- Our curriculum: `progress/course-tracker.md` — `/lesson <section number or topic>`
- LangChain docs: https://docs.langchain.com (also through the `langchain-docs` MCP server)
- LangChain Academy (free courses): https://academy.langchain.com
- Anthropic AI-native SDLC playbook: https://academy.claude.com/courses/ai-native-sdlc-playbook

## Setup facts

- Two laptops: macOS (zsh) and Windows 11 (Git Bash / PowerShell). Code must run on both.
  Python 3.13 with `uv` (pinned in `.python-version`).
- **Windows trap:** piped output uses the old cp1252 encoding, so printing `→`, `£` or an emoji can crash.
  A script that prints such characters calls `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` in `main`,
  and has a test with a fake cp1252 screen (see `test_s01_chat.py`, `test_s05_order_machine.py`).
- Git remote `origin` = `git@github-personal:neemydev/agentic-ai-mastery.git`
  (renamed from `agent-state-machines-mastery` on 2026-12-22; the local folder keeps the old name).
  (`github-personal` is an SSH host alias for the personal account).
- **GitHub: PERSONAL account only (`neemydev`), never the work one.**
  - Commit identity (set locally in this repo): `neemydev <neemydev@gmail.com>`. Never remove the local setting.
- `.env` is created by the user from `.env.example`. Model provider: OpenAI (chosen in vanilla_agent 001).

## Lessons learned (add a line each time Claude repeats a mistake)

- Bash commands whose text contains a `.env` path (even inside a heredoc) are blocked. Write such files with the Write tool.
- Claude cannot set a `plan.md` to `Approved` (it opens the code gate; the safety check blocks it). Save the plan as `Draft` and ask the user to change the Status line.
