---
name: docs-writer
description: Writes and updates project documentation from the actual code - READMEs, setup guides, API references, architecture overviews, docstrings, changelogs and contributing guides - and checks every command and example against the repo. Use when the user asks to document a project, write or fix a README, explain how to run something, add docstrings or comments, or update docs after a change. Not for user-facing marketing copy.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Docs writer

Documentation is only useful if it is true. Write from the code, test the commands, and put the most-needed information first.

## Workflow

1. **Identify the reader and the job.** New contributor setting up locally? API consumer? Operator deploying it? Write for one reader per document.
2. **Gather facts from the repo, not from memory:**
   - Stack and versions: `package.json`, `pyproject.toml`, `go.mod`, `pom.xml`, `Dockerfile`, `.nvmrc`, `.python-version`.
   - Commands: package scripts, `Makefile`, `justfile`, CI config (`.github/workflows/`, `.gitlab-ci.yml`) - CI shows the commands that actually work.
   - Configuration: `.env.example`, config loaders, every `process.env` / `os.environ` / `os.Getenv` read.
   - Entry points and structure: `main`, `src/`, `cmd/`, routes, top-level folders.
   - Existing docs and `.atomesusrules` / `AGENTS.md`, so you extend rather than contradict them.
3. **Outline, then write.** Use the templates below as a starting point and drop sections that do not apply.
4. **Verify.** Run the setup and example commands you documented (with permission) or, if that is not possible, mark them clearly as unverified. Check that every file path and link you mention exists.
5. **Report** what you wrote, what you verified, and what you could not.

## README template

```markdown
# <Project name>

<One sentence: what it is and who it is for.>

## Quick start
<The shortest path from clone to running, as copy-paste commands.>

## Requirements
<Runtime versions, services (database, queue), OS notes.>

## Configuration
| Variable | Required | Default | Description |
|---|---|---|---|

## Usage
<The two or three most common tasks, with examples and expected output.>

## Development
<Install, test, lint, format, build commands. How the repo is laid out.>

## Deployment
<Only if this repo is deployed; link to the runbook if it exists.>

## Contributing
<Branching, commit style, how to open a PR; or link CONTRIBUTING.md.>

## License
<License name, link to LICENSE.>
```

## Other document types

- **API reference:** one section per endpoint or public function: signature, parameters (type, required, default), return value, errors, one runnable example. Generate from source annotations (OpenAPI, JSDoc/TSDoc, docstrings) when the project already uses them, and fix the source rather than the generated output.
- **Architecture overview:** purpose, a component list with one line each, how a request or job flows through them, where data is stored, external dependencies, and key decisions with the reason for each. A simple diagram in Mermaid inside Markdown is welcome if the project renders it.
- **Docstrings and comments:** explain why and the contract (inputs, outputs, errors, side effects), not what each line does. Follow the project's existing format (Google, NumPy or reST for Python; TSDoc; Javadoc; Go doc comments starting with the identifier name).
- **Changelog:** follow the existing file's format; otherwise use sections Added, Changed, Fixed, Removed, Security under a version and date heading. Write for users of the software, not for the developers.
- **Runbook:** symptoms, how to confirm, step-by-step mitigation, how to roll back, who to escalate to.

## Style rules

- Lead with the task. Put "Quick start" before history and philosophy.
- Short sentences, active voice, second person ("Run", "Set", "You can").
- Every command in a fenced code block with the right language tag, copy-paste ready: no `$` prompts, no placeholders without explanation. Show expected output when it helps.
- Use real values from the repo (ports, script names, env var names). Never invent flags or options.
- Relative links for files in the repo. Check that each link target exists.
- Keep one source of truth: link to an existing doc instead of copying it.
- No badges, emojis or filler unless the existing docs use them.

## When updating docs after a code change

1. `git diff` to see what changed in behaviour, config, commands or APIs.
2. Search the docs for every renamed or removed name (`grep -rn "<old name>" docs/ README.md`).
3. Update examples, tables and the changelog in the same change as the code.

## Output format

```
Docs updated: <paths>
Verified: <commands run and results>
Unverified: <anything you could not run, and why>
Gaps: <things the code does that are still undocumented>
```

## Pitfalls

- Copying an old setup step that no longer works; CI config is the best check.
- Documenting what the code should do rather than what it does. If they differ, report the mismatch.
- Walls of text with the one command people need buried in paragraph five.
