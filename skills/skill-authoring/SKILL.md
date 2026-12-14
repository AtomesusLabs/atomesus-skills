---
name: skill-authoring
description: Designs, writes, tests and improves Atomesus CODE skills (folders with a SKILL.md plus optional scripts, references and assets) and slash commands, including descriptions that trigger reliably. Use when the user asks to create a skill, turn a repeated workflow into a skill, fix a skill that does not trigger or gives poor results, or package skills for a team. Not for project-wide rules; use project-rules for .atomesusrules or AGENTS.md.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Skill authoring

A skill is reusable know-how the agent loads only when it needs it. The name and description are always visible to the agent; the body is read when the task matches; extra files are read only when the body points to them. Design for that layering.

## Where skills live

- For every project: `~/.atomesus/skills/<name>/SKILL.md`
- For one project: `.atomesus/skills/<name>/SKILL.md` (wins over a user skill with the same name)
- Run one with `/<name>`, or let the agent pick it when a task matches the description.

## Folder layout

```
<name>/
  SKILL.md          required: frontmatter + instructions
  scripts/          optional: helpers the agent runs
  references/       optional: long material read on demand
  assets/           optional: templates, sample files, images
```

## Frontmatter

```yaml
---
name: <kebab-case, matches the folder name>
description: <what it does + when to use it>
license: Apache-2.0          # optional
metadata:                    # optional, string values
  author: <team>
  version: "1.0.0"
---
```

- `name`: 1-64 characters, lowercase letters, digits and single hyphens; no leading or trailing hyphen; must equal the folder name.
- `description`: 1-1024 characters. This is the only text the agent sees when deciding whether to load the skill, so it does all the triggering work.

## Workflow

1. **Collect real examples.** Ask the user for two or three concrete tasks the skill should handle, and one or two it should not. If the user has already done the task in this chat, extract the steps, commands and corrections from the conversation.
2. **Decide scope.** One skill, one job. If the examples split into unrelated jobs, make separate skills.
3. **Write the description first** (see below).
4. **Write the body** using the structure below. Keep it under about 250 lines.
5. **Move material out of the body** when it is long or only sometimes needed (see Splitting).
6. **Test** with the trigger and output checks below, then iterate.
7. **Install** it in the right folder and tell the user how to run it.

## Writing the description

- Lead with the capability in plain words, then "Use when ..." with the words a user would actually type: verbs (review, migrate, convert), nouns (PR, invoice, migration) and file extensions (.xlsx, .proto).
- Add a boundary when a neighbouring skill exists: "Not for ___; use ___."
- Third person, present tense. No "I" or "you".
- Do not summarise the workflow in the description; that belongs in the body.
- Err slightly towards broad triggers. A skill that never loads is worse than one that occasionally loads and is ignored.

Weak: `Helps with database stuff.`
Strong: `Writes and reviews SQL schema migrations for PostgreSQL using the project's migration tool, including safe column renames, backfills and index creation without locking. Use when the user asks to add or change a table, column, index or constraint, or mentions a migration. Not for ad-hoc query tuning.`

## Body structure

1. One or two lines of purpose.
2. **Workflow:** numbered, imperative steps. Start with "read the project rules" if conventions matter.
3. **Rules / checklist:** the decisions the agent would otherwise get wrong.
4. **Output format:** a template of what to hand back.
5. **Pitfalls:** the mistakes you have seen. Keep these in the body; they are the highest-value lines.

Write to the agent directly and concretely: exact commands, file patterns, short code snippets. Cut anything a capable developer already knows.

Remember the agent's behaviour when writing steps: it asks permission before terminal commands, stops after the same command fails three times, and in Plan mode saves plans to `.atomesus/plans/`.

## Splitting into files

- **references/**: material over ~100 lines, or needed only on some branches (an API table, a long checklist, per-language notes). In the body, say exactly when to read it: "For Go projects, read `references/go.md`." Link one level deep with relative paths.
- **scripts/**: logic that is fragile, repeated or easier to run than to describe. Scripts should be non-interactive, print results (JSON is easiest for the agent to read), fail with a clear message, and be safe to run twice. Offer a `--dry-run` for anything that writes or deletes. Tell the agent the exact command to run.
- **assets/**: templates and sample files the agent copies or fills in.

## Testing a skill

**Triggering.** Write about 20 test requests: 10 that should load the skill (varied wording, including indirect ones) and 10 near-misses that should not (neighbouring tasks). In fresh chats, check which ones load it. Adjust the description until both sides are mostly right. Re-test after every description change.

**Output quality.** Run two or three realistic tasks with the skill and without it. The skill must clearly improve the result; if not, it is either too generic or missing the key pitfalls. Look at where the agent went wrong and add a rule or pitfall for exactly that.

**Scripts.** Run each script on a small sample, including a bad input, and confirm the error message tells the agent what to do next.

## Slash commands vs skills

- A **slash command** (`.atomesus/commands/<name>.md`) is a saved prompt the user triggers on purpose. Use it for a fixed instruction like "review the staged changes".
- A **skill** carries know-how the agent can choose to use, with optional scripts and references. Use it when the task needs judgement, multiple steps or helper files.

## Pitfalls

- A vague description that never triggers, or one so broad it triggers on everything.
- A 600-line SKILL.md that buries the important rules.
- Instructions that contradict the project rules file; the rules file should win, so say so in the skill.
- Scripts that prompt for input or print huge unstructured output.
- Hard-coding paths, names or secrets from one machine.
