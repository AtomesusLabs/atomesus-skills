---
name: git-commits-prs
description: Writes clear commit messages, splits work into logical commits, prepares branches and writes pull request titles and descriptions that reviewers can act on. Use when the user asks to commit, write a commit message, clean up history, open or describe a PR, write release notes from commits, or follow Conventional Commits.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Commits and pull requests

A good history explains why the code changed. A good PR lets a reviewer understand the change in two minutes and know exactly what to check.

## Workflow: committing

1. **Check the rules.** Read `.atomesusrules` / `AGENTS.md` and look at recent history (`git log --oneline -20`) to match the existing message style (Conventional Commits, ticket prefixes, tense).
2. **Look at what changed:** `git status` and `git diff` (and `git diff --staged`).
3. **Group into logical commits.** One purpose per commit: a feature, a fix, a refactor, a dependency bump. Do not mix formatting with logic. Stage by file or by hunk (`git add -p`) to split.
4. **Check before committing:**
   - No secrets, `.env` files, credentials, large binaries or build output in the staged set.
   - No debug prints or commented-out code you added.
   - Tests and lint pass if the project has a fast command for them.
5. **Write the message** (format below) and commit. Ask permission before running the git commands, as usual.
6. **Never** rewrite published history (`push --force`, rebase of a shared branch) or commit directly to the default branch unless the user explicitly asks. Prefer `--force-with-lease` when a force push is requested.

## Commit message format

```
<type>(<optional scope>): <summary in imperative mood, <= 72 chars>

<body: why the change was needed and what approach was taken.
Wrap at 72 chars. Mention trade-offs and anything surprising.>

<footer: Refs #123 / Fixes #123 / BREAKING CHANGE: ...>
```

Types: `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `ci`, `chore`, `revert`.

Rules for the summary line:
- Imperative: "Add retry to webhook sender", not "Added" or "Adds".
- Specific: "Fix off-by-one in invoice pagination", not "Fix bug".
- No trailing period.

Use the body whenever the "why" is not obvious from the summary. Skip it for trivial changes.

If the project does not use Conventional Commits, drop the `type(scope):` prefix and keep the rest.

## Workflow: pull request

1. Make sure the branch is up to date with the base branch and the commits are clean.
2. Read the full diff against the base (`git diff <base>...HEAD`) so the description matches what is actually in it.
3. Write the title and description using the template below. Fill every section or delete it; never leave placeholder text.
4. If the repo has a PR template (`.github/pull_request_template.md`, `.gitlab/merge_request_templates/`), use it instead and fill it the same way.
5. If the user wants the PR opened from the terminal and the GitHub CLI is installed and signed in, `gh pr create --title ... --body-file ...` works; otherwise give them the text to paste.

## PR template

```
## What
<2-4 sentences: what this changes, from the user's or system's point of view>

## Why
<the problem, ticket or decision that motivated it>

## How
<key implementation choices; anything a reviewer might find surprising>

## Testing
- [ ] <command run and result>
- [ ] <manual check, with steps>

## Risk and rollout
<what could break, migrations, feature flags, how to roll back>

## Screenshots
<for UI changes; before and after>
```

Keep PRs small: aim for under ~400 changed lines. If a change is bigger, suggest splitting it (preparatory refactor first, then the feature).

## Release notes from history

1. `git log --no-merges --pretty=format:"%s" <last-tag>..HEAD`
2. Group by type (Features, Fixes, Performance, Breaking changes), rewrite each line for end users, drop internal-only items (`chore`, `ci`, `test`) unless relevant.
3. Put breaking changes and required actions at the top.

## Pitfalls

- "WIP", "fix", "update" messages that tell nobody anything.
- A PR description that describes an earlier version of the branch.
- Committing a lockfile change you did not intend, or missing the lockfile when you did change dependencies.
- Adding tool or assistant signatures to messages; keep commits authored by the user and free of generated-by footers unless the team asks for them.
