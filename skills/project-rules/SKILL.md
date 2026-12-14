---
name: project-rules
description: Creates or updates a project's .atomesusrules or AGENTS.md file by inspecting the repository - stack, commands, layout, conventions and no-go areas - so the agent works the way the team does in every chat. Use when the user asks to set up project rules, create .atomesusrules or AGENTS.md, onboard the agent to a repo, or when the agent keeps making the same project-specific mistake.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Project rules

Atomesus CODE reads `.atomesusrules` or `AGENTS.md` from the workspace root at the start of every chat. This skill writes that file so it is short, accurate and full of things the agent could not guess.

## Workflow

1. **Check what exists.** If `.atomesusrules` or `AGENTS.md` is already there, read it and update it in place. If both exist, ask which one the team wants to keep as the source of truth. If neither exists, ask which name to use; default to `.atomesusrules`, and suggest `AGENTS.md` if the team also uses other tools that read it.
2. **Inspect the repo.** Read, do not guess:
   - Languages, frameworks and versions: manifest files, lockfiles, `Dockerfile`, `.tool-versions`, `.nvmrc`.
   - Commands: package scripts, `Makefile`, CI workflows. Note the exact commands for install, dev server, test (all and single), lint, format, type check, build, migrations.
   - Layout: top-level folders and what lives in each; generated or vendored folders.
   - Conventions: formatter and linter configs, naming patterns visible in the code, test file naming, import style, error handling style, state management, API patterns.
   - Sensitive areas: migrations, generated code, secrets handling, infrastructure folders, public API contracts.
3. **Ask the user for what the code cannot tell you** (keep it to three questions at most): things the agent must never do, review or PR conventions, and any domain terms with special meaning.
4. **Write the file** using the template. Keep it under about 100 lines.
5. **Show the result** and suggest the user commits it, so the whole team and every chat share it.

## Template

```markdown
# Project rules

## Overview
<One or two sentences: what this project is and the main stack, with versions.>

## Commands
- Install: `<cmd>`
- Dev server: `<cmd>`
- Test all: `<cmd>`
- Test one file: `<cmd>`
- Lint / format: `<cmd>`
- Type check: `<cmd>`
- Build: `<cmd>`

## Layout
- `src/...` - <what lives here>
- `tests/...` - <test layout and naming>
- `<generated dir>` - generated, never edit by hand

## Conventions
- <Concrete, checkable rules, e.g. "Use named exports only", "Money is integer cents", "All DB access goes through repositories in src/db/">

## Do not
- <Hard limits, e.g. "Never edit files in /generated", "Do not add dependencies without asking", "Do not run migrations against any non-local database">

## Before you finish a task
- <e.g. "Run lint and the tests for the files you changed", "Update CHANGELOG.md for user-facing changes">
```

## What makes a good rule

- **Specific and checkable:** "Use `zod` schemas in `src/schemas/` for all request validation" beats "Validate input properly".
- **Non-obvious:** skip what any competent developer or the linter already enforces. Spend lines on the project's quirks.
- **Has a reason when it is surprising:** "Do not use `Date` directly; use `clock.now()` so tests can freeze time."
- **Current:** every command in the file must work today. Remove rules for tools the project no longer uses.

## Maintaining the file

- When the agent repeats a project-specific mistake, add one rule that prevents it, in the right section.
- When a rule would need more than a few lines of explanation, turn it into a project skill in `.atomesus/skills/<name>/SKILL.md` (see the `skill-authoring` skill) and leave a one-line pointer in the rules file.
- Prompts the team types often belong in `.atomesus/commands/<name>.md` as slash commands, not in the rules.

## Pitfalls

- Pasting the whole README into the rules file. Link to it instead.
- Vague values ("write clean code") that change nothing.
- Secrets, tokens or internal URLs that should not be committed.
