---
name: refactoring
description: Restructures existing code to make it clearer, smaller or easier to change without changing its behaviour, in small verified steps with tests as a safety net. Use when the user asks to refactor, clean up, simplify, split a large file or function, remove duplication, rename across the codebase, or modernise old code.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Refactoring

Change the shape of the code, not what it does. Every step should leave the code working, so you can stop at any point.

## Workflow

1. **Agree on the goal.** Write one sentence: "After this, ___ will be easier because ___." If the request is vague ("clean this up"), propose two or three concrete targets and pick the highest value one.
2. **Read the project rules** (`.atomesusrules` / `AGENTS.md`) for conventions and commands.
3. **Build the safety net.**
   - Find the tests that cover the code. Run them and note the result.
   - If coverage is thin, add characterisation tests first: tests that pin down the current behaviour, including odd behaviour you do not plan to change. Use the `test-writing` skill.
4. **Plan the steps.** For anything larger than one file, switch to Plan mode so the plan is saved in `.atomesus/plans/` and the user can edit it before you build. Order steps so each one is small and independently verifiable.
5. **Do one step at a time.** After each step run the relevant tests (and the type checker / linter if the project has them). If something breaks, fix it or revert that step before moving on.
6. **Finish.** Run the wider test suite, remove now-unused code and imports, and report.

## Common moves

| Smell | Move |
|---|---|
| Long function | Extract well-named functions for each step; keep the original as a short coordinator |
| Duplicate blocks | Extract one shared function; parametrise the differences |
| Long parameter list | Group related params into an object / dataclass / struct |
| Deep nesting | Guard clauses and early returns |
| Boolean flag parameter | Split into two functions with clear names |
| Large class or file | Split by responsibility; move code with its tests |
| Magic numbers and strings | Named constants or an enum |
| Primitive obsession | Small value types (Email, Money) with validation in one place |
| Callback pyramids | async/await or promise chains |
| Scattered config reads | One config module, injected where needed |

## Rules

- **No behaviour changes in a refactor.** If you spot a bug, note it and fix it in a separate, clearly labelled step (or ask first).
- **Keep public APIs stable** unless the user asked to change them. When you must, update every caller in the same step and search for string references (routes, reflection, templates, config, docs).
- **Use tools for mechanical changes** when available: the editor's rename symbol, language server refactors, or codemods (`jscodeshift`, `ts-morph`, `libcst`, `gofmt -r`, `go fix`). They are safer than text replace.
- **Search before deleting.** Grep the whole repo (including tests, scripts and config) before removing a function, file or export.
- **Small diffs.** Prefer several reviewable edits over one huge rewrite. Never rewrite a module from scratch when incremental steps will do.
- Do not mix formatting-only changes with logic moves in the same step; it hides the real change in review.
- Do not introduce a new abstraction until there are at least two real users of it.

## Output format

```
## Refactor: <goal>

Steps done:
1. <step> — tests: pass
2. <step> — tests: pass

Behaviour: unchanged (evidence: <test command and result>)
Public API changes: <none | list with migration notes>
Noticed but not changed: <bugs or follow-ups>
```

## Pitfalls

- Starting without tests, then not knowing which step broke something.
- Renaming with find-and-replace and hitting unrelated matches in strings or other modules.
- "While I'm here" changes that balloon the diff and the review.
- Generalising too early: an interface with one implementation, a config option nobody sets.
