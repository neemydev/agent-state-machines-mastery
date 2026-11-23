# Plan: <short name>

**Status:** Draft  <!-- Draft → Approved → Built → Tested -->
**Date:** YYYY-MM-DD
**Project:** <project>
**Built from:** spec.md (must be Approved first; a small section may have only this plan)

> Stage 3 — BUILD PLAN. Made in plan mode. The spec_gate hook blocks code in
> projects/<project>/ unless a plan for that project is Approved or Built.

## Files that change
| File | New or changed | What it does |
|---|---|---|
| projects/<project>/... | new | |
| projects/<project>/tests/... | new | |

## Order of work
1. Write the tests first and show them fail.
2.

## Risks
What could go wrong, and what we do about it.

## Proof (how we know it works)
- Command: `uv run pytest projects/<project>`
- Tests (a fake model where possible, so they are free and repeatable):
  - [ ]
- Manual check: <for example, run the script and read the printed messages>

## After building (filled in at the end)
- Test output:
- What we changed from the plan, and why:
