# Specs

Every piece of work gets a spec folder here, written **before** any code.
This follows Anthropic's "AI-native SDLC playbook": each stage writes a small
file, the next stage reads it, and a human approves at each step.

## Grouped by project

Each of the four projects has its own folder. Inside, one numbered folder per feature:

```text
specs/
  vanilla_agent/
    001-one-call/
      plan.md     a small section: only a plan
    003-agent-loop/
      intent.md   Stage 1 - what and why, in your own words
      spec.md     Stage 2 - how it must behave
      plan.md     Stage 3 - which files, what order, how we prove it works
  langgraph_agent/
    001-first-graph/
```

The project name matches the code folder: `specs/vanilla_agent/` goes with `projects/vanilla_agent/`.
Small sections and small fixes may use a folder with only `plan.md`.

## The steps and the gates

| Step | File | Who writes | Gate (who says yes) |
|---|---|---|---|
| 0. Learn | lessons/NN-topic.md | Claude teaches, saves the note | You understand it |
| 1. Plan | intent.md | Claude asks questions, drafts | You approve |
| 2. Design | spec.md | Claude, using the docs | You approve |
| 3. Build plan | plan.md | Claude, in plan mode (read-only) | You approve |
| 4. Build | projects/PROJECT/ | Claude | The hook checks for an open plan |
| 5. Test | test output in plan.md | Claude runs the tests | You check the proof |

Templates are in `_templates/`. Shortcuts: `/lesson` (step 0), `/new-spec` (steps 1-2), `/plan` (step 3 onwards).

## Branches

Each feature gets its own git branch, named like its spec folder. No `develop` branch.
`main` always holds finished, working code.

```bash
# Start (before /new-spec writes anything)
git switch main
git pull
git switch -c vanilla_agent/003-agent-loop

# Work: intent → spec → plan → build → test. Commit on this branch.

# Finish (after plan.md is Tested)
git push -u origin vanilla_agent/003-agent-loop
#   → on GitHub: open a Pull Request, read the changes, click "Merge"
git switch main
git pull
git branch -d vanilla_agent/003-agent-loop
```

Until the repo has a GitHub remote, skip `git pull` and `git push`, and merge locally instead:
`git switch main` then `git merge --no-ff vanilla_agent/003-agent-loop`.

You make the commits, push, and merge. Claude reminds you of these steps.

## Status words

- intent.md and spec.md: `Draft` → `Approved`
- plan.md: `Draft` → `Approved` → `Built` → `Tested`

A plan is **open** while it is `Approved` or `Built`. The hook only lets code into
`projects/PROJECT/` while that project has an open plan. `Tested` closes it.

Claude may change intent.md and spec.md to `Approved` only after you say yes in the chat.
For **plan.md, you change the Status to `Approved` yourself**: that status opens the code gate,
so a human turns the key (Claude's safety check blocks Claude from doing it).
