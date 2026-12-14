<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.webp">
  <img src="assets/banner-light.webp" alt="Atomesus Research Labs - open-source tools for people who build" width="100%">
</picture>

# Atomesus Skills

Ready-to-use skills for the agent in [Atomesus CODE](https://www.atomesus.com/code). A skill is a folder of know-how the agent loads when a task needs it: how to review a pull request, chase down a flaky test, audit for injection bugs or build a spreadsheet with working formulas.

Each skill is plain Markdown with optional helper scripts, so you can read it, change it and make it your own.

## Skills

### Core coding workflow
| Skill | What it does |
|---|---|
| [code-review](skills/code-review/SKILL.md) | Reviews diffs and PRs; ranks findings by severity with file:line and fixes |
| [debugging](skills/debugging/SKILL.md) | Reproduces, isolates and fixes bugs at the root cause, with a regression test |
| [test-writing](skills/test-writing/SKILL.md) | Writes deterministic unit, integration and end-to-end tests in your existing framework |
| [refactoring](skills/refactoring/SKILL.md) | Restructures code in small verified steps without changing behaviour |
| [git-commits-prs](skills/git-commits-prs/SKILL.md) | Clean commits, useful PR descriptions and release notes |

### Quality and security
| Skill | What it does |
|---|---|
| [security-audit](skills/security-audit/SKILL.md) | Traces untrusted input to dangerous sinks; severity-ranked report with exploit scenarios |
| [performance](skills/performance/SKILL.md) | Measures, profiles, fixes the hot path and proves the gain with numbers |
| [dependency-upgrades](skills/dependency-upgrades/SKILL.md) | Upgrades packages one safe step at a time with changelog review and rollback points |

### Docs and project setup
| Skill | What it does |
|---|---|
| [docs-writer](skills/docs-writer/SKILL.md) | READMEs, API references and guides written from the real code, with tested commands |
| [project-rules](skills/project-rules/SKILL.md) | Generates a `.atomesusrules` or `AGENTS.md` file from your repository |
| [skill-authoring](skills/skill-authoring/SKILL.md) | Designs, writes and tests new skills that trigger reliably |

### Documents and data
| Skill | What it does |
|---|---|
| [pdf-files](skills/pdf-files/SKILL.md) | Creates, merges, splits and extracts PDFs |
| [word-files](skills/word-files/SKILL.md) | Creates and edits `.docx` files while keeping formatting intact |
| [excel-files](skills/excel-files/SKILL.md) | Builds `.xlsx` workbooks with real formulas, then recalculates and checks for errors |
| [powerpoint-files](skills/powerpoint-files/SKILL.md) | Builds `.pptx` decks from layouts, with charts, notes and a visual check |

## Install

**All skills, for every project:**

```bash
git clone https://github.com/AtomesusLabs/atomesus-skills.git
mkdir -p ~/.atomesus/skills
cp -r atomesus-skills/skills/* ~/.atomesus/skills/
```

On Windows (PowerShell):

```powershell
git clone https://github.com/AtomesusLabs/atomesus-skills.git
New-Item -ItemType Directory -Force "$HOME\.atomesus\skills" | Out-Null
Copy-Item -Recurse atomesus-skills\skills\* "$HOME\.atomesus\skills\"
```

**One skill, for one project:** copy its folder into `.atomesus/skills/` at the root of the project. A project skill overrides a user skill with the same name.

**Slash commands:** copy files from [`commands/`](commands) into `~/.atomesus/commands/` or `.atomesus/commands/`, then type `/review`, `/commit` or `/audit` in a chat.

## Use

- Type `/` in the agent chat and pick a skill, for example `/code-review`.
- Or just describe the task ("why is this test flaky?") and the agent loads the matching skill by itself.

The document skills use Python libraries such as `reportlab`, `pypdf`, `python-docx`, `openpyxl` and `python-pptx`. The agent installs what it needs and asks before running any command. LibreOffice is optional and is used to recalculate spreadsheets and convert files to PDF for checking.

## Skill format

```
skills/<name>/
  SKILL.md        instructions with name and description at the top
  scripts/        optional helpers the agent can run
  references/     optional detail the agent reads only when needed
```

See [skill-authoring](skills/skill-authoring/SKILL.md) to write your own.

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first, and please follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## License

[Apache-2.0](LICENSE). Copyright 2026 Atomesus Research Labs.
