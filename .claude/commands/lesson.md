---
description: Teach one curriculum section and save it as a lesson note
argument-hint: <section number or topic, e.g. 3 or "agent loop">
---

The user wants to learn: $ARGUMENTS

1. Find the section in `progress/course-tracker.md`. If it is not clear which one, ask.
2. Check the facts first. For LangChain or LangGraph topics, search the `langchain-docs` MCP server and
   load the matching skill (see CLAUDE.md). For plain Python topics, no docs are needed.
3. Teach it as an instructor, for a beginner, in simple words:
   - the main idea in 2-3 lines,
   - why it matters (what breaks without it),
   - a small real example, step by step, with a diagram if it helps,
   - how it connects to the sections before it.
4. Save the lesson as `lessons/NN-<topic>.md` (NN = section number), using the shape in `lessons/README.md`.
5. Suggest one small "try it yourself" task, and the spec it leads to (`/new-spec <project> <idea>`).
6. Suggest glossary terms that came up. Add them only if the user says yes.
7. Mark the section "in progress" in `progress/course-tracker.md`.
