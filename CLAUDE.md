# Agent State Machines — Learning Project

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
- **Branches: one per feature, no `develop`.** Each spec gets a branch named like its folder,
  e.g. `vanilla_agent/003-agent-loop`, made from the latest `main`. Never build on `main`.
  Finished work goes to `main` through a Pull Request that the user merges. Steps: `specs/README.md`.
- **Secrets.** Never read, print or change `.env`. Code loads it with python-dotenv. New key names go in `.env.example` (empty values).
- **No work code here.** This repo is public. Never copy code, names, prompts or data from the user's
  work projects into it. Use made-up examples.

## Glossary

`GLOSSARY.md` — one file, grouped by topic, A-Z inside each group. Each entry: 2-3 simple lines.
Add terms the user asks for. When a new key term comes up, **suggest** adding it (don't add without asking).

## Commands

- Tests (all): `uv run pytest` · one project: `uv run pytest projects/<project>`
- uv workspace: each project is a package listed in the root `pyproject.toml` (`[tool.uv.workspace] members`).
  Add a package to one project: `uv add --package <name> <package>` · root dev tools: `uv add --dev <package>`
- Run a lesson script: `uv run python -m <package>.<module>`

## Hooks (always on, in `.claude/settings.json`)

- `protect_env.py` — blocks any tool or command that touches `.env`.
- `spec_gate.py` — blocks code in `projects/<project>/` unless `specs/<project>/*/plan.md` is Approved or Built.
- Their tests: `tests/test_hooks.py`.

## Courses and docs

- Our curriculum: `progress/course-tracker.md` — `/lesson <section number or topic>`
- LangChain docs: https://docs.langchain.com (also through the `langchain-docs` MCP server)
- LangChain Academy (free courses): https://academy.langchain.com
- Anthropic AI-native SDLC playbook: https://academy.claude.com/courses/ai-native-sdlc-playbook

## Setup facts

- Windows 11. Claude Code runs commands in Git Bash. Python 3.13 with `uv` (pinned in `.python-version`).
- Git repo on branch `main`. No remote yet.
- **GitHub: PERSONAL account only (`neemydev`), never the work one.**
  - Commit identity (set locally in this repo): `neemydev <neemydev@gmail.com>`. Never remove the local setting.
- `.env` is created by the user from `.env.example`. The model provider is chosen in the first intent.

## Lessons learned (add a line each time Claude repeats a mistake)

- Bash commands whose text contains a `.env` path (even inside a heredoc) are blocked. Write such files with the Write tool.
- Claude cannot set a `plan.md` to `Approved` (it opens the code gate; the safety check blocks it). Save the plan as `Draft` and ask the user to change the Status line.
