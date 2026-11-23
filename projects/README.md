# Projects

Four projects build the same support agent, one layer higher each time.

| Project | Builds with | Sections |
|---|---|---|
| `vanilla_agent/` | plain Python + the model provider's SDK | 1-6 |
| `langgraph_agent/` | LangGraph `StateGraph` | 7-9 |
| `langchain_agent/` | LangChain `create_agent` + middleware | 10-12 |
| `persistent_agent/` | checkpointer, interrupts | 13-15 |

Each project is a uv workspace package with its own `pyproject.toml`, `src/` and `tests/`.
Code goes in a project folder only while that project has an open plan (see `specs/README.md`).
