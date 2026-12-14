---
name: code-review
description: Reviews a diff, branch, pull request or set of files and reports bugs, risky patterns and maintainability issues, ranked by severity with file:line references and concrete fixes. Use when the user asks to review code, check a PR, look over staged changes, or asks "is this ready to merge?".
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Code review

Find the problems that matter before they reach main. Correctness first, then risk, then readability. A short review with three real bugs beats a long one with thirty style notes.

## Workflow

1. **Read the project rules.** Open `.atomesusrules` or `AGENTS.md` if present. Their conventions override the generic advice below.
2. **Get the change set.** Pick the narrowest source that matches the request:
   - Staged changes: `git diff --staged`
   - Working tree: `git diff`
   - Branch vs main: `git diff main...HEAD` (three dots, so only this branch's commits)
   - A PR: check out its branch, or read the files the user attached with `@`.
   Ask permission before running the command, as usual.
3. **Understand intent.** Read the commit messages, PR description or the user's words. Write one sentence for yourself: "This change is meant to ___." Review against that goal.
4. **Read context, not just the hunk.** For every changed function, open the full function and its callers. Many bugs live in the line that did not change (a caller that now passes the wrong type, a branch that is now unreachable).
5. **Run what is cheap.** If the project has a fast lint, type check or unit test command (see the rules file, `package.json` scripts, `Makefile`, `pyproject.toml`), offer to run it. Treat tool output as evidence, not as the review.
6. **Go through the checklist** below, file by file.
7. **Write the report** in the output format. Stop there unless the user asked you to fix things too.

## Checklist

**Correctness**
- Off-by-one, wrong comparison operator, inverted condition, wrong default.
- Null / undefined / None / empty collection paths. What happens on an empty list, a missing key, a zero?
- Error handling: swallowed exceptions, `catch` that logs and continues in a broken state, promises without `await` or `.catch`, Go errors assigned to `_`.
- Concurrency: shared mutable state, missing locks, check-then-act races, async code that assumes ordering.
- Resource handling: files, connections, result sets, timers or subscriptions that are opened and never closed.
- Time and money: time zones, DST, floating point for currency, integer overflow.
- Behaviour changes for existing callers: renamed fields, changed return shapes, new required params.

**Security** (flag, then suggest running the `security-audit` skill for anything deeper)
- User input reaching SQL, shell, file paths, templates, redirects or `eval` without validation or parameterisation.
- Missing authorization check on a new endpoint or action.
- Secrets, tokens or personal data in code, logs or error messages.

**Tests**
- Does the change come with tests that would fail without it?
- Are edge cases from the correctness list covered?
- Are tests deterministic (no real clock, network or random seed without control)?

**Design and maintainability**
- Duplicated logic that already exists elsewhere in the codebase (search for it).
- A function doing several unrelated things; a name that no longer matches what the code does.
- Dead code, commented-out code, leftover debug prints and TODOs without an owner.
- Public API or schema changes without a migration or changelog note.

**Performance** (only when it is plausible at real data sizes)
- Queries or network calls inside loops (N+1).
- Loading a whole table or file into memory when streaming would do.
- Work repeated on every render or request that could be computed once.

## Severity

| Level | Meaning |
|---|---|
| **Blocker** | Wrong result, data loss, security hole, crash on a normal path. Must fix before merge. |
| **Major** | Bug on an edge path, missing test for risky logic, breaking change without migration. Should fix before merge. |
| **Minor** | Readability, naming, small duplication. Fix if cheap. |
| **Nit** | Taste. Mention at most three. |

## Output format

```
## Review: <one-line summary of the change>

Verdict: <Ready to merge | Merge after fixes | Needs rework>

### Blockers
1. path/to/file.ts:42 — <what is wrong, in one sentence>.
   Why it matters: <the failure a user would see>.
   Fix: <concrete change, with a short code snippet if useful>.

### Major
...

### Minor
...

### Nits
...

### What is good
- <one or two specific things done well>

### Not checked
- <anything you could not verify, e.g. "did not run integration tests">
```

Omit empty sections. Put the most severe item first. Every item needs a file:line.

## Rules

- Only report what you can point to in the code. If you suspect something but cannot confirm it, say "Needs verification" and explain what would confirm it.
- Do not restate what the diff does line by line. The author knows.
- Do not rewrite the author's code in your preferred style unless it fixes a real issue.
- If the change is large (over ~800 changed lines), say so, review the riskiest files first and list what you skipped.
- If the user asks you to apply fixes, make them as separate, reviewable edits and re-run the checks.

## Pitfalls

- Reviewing only the green lines. Removed lines can remove a guard, a log or a permission check.
- Trusting the test suite because it passes. Check that the new tests actually exercise the new branch.
- Flooding the report with nits so the one blocker gets lost.
