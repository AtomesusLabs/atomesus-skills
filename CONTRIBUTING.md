# Contributing

Thanks for helping improve Atomesus Skills.

## Ways to help

- **Report a problem:** open an issue with the skill name, what you asked the agent, what happened and what you expected.
- **Improve a skill:** fix a wrong command, add a missing pitfall or tighten a description that does not trigger well.
- **Add a skill:** open an issue first to describe the job it does, so we can agree it fits before you write it.

## Guidelines for skills

- One skill, one job. The folder name and the `name` field must match, using lowercase letters, digits and hyphens.
- The `description` says what the skill does and when to use it, with the words a user would actually type.
- Keep `SKILL.md` under about 250 lines. Move long reference material to `references/` and helpers to `scripts/`.
- Every command and code example must work. Test scripts on a small sample and include a clear error message for bad input.
- Write in plain, direct English. No marketing language and no emojis.

See [skills/skill-authoring/SKILL.md](skills/skill-authoring/SKILL.md) for the full guide.

## Pull requests

1. Fork the repo and create a branch from `main`.
2. Make your change, keeping it focused on one skill or one fix.
3. Explain what changed and how you tested it in the pull request description.

By contributing, you agree that your contributions are licensed under the [Apache-2.0 License](LICENSE).
