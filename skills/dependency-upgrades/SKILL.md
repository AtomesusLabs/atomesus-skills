---
name: dependency-upgrades
description: Plans and carries out dependency upgrades safely, one step at a time, with changelog review, lockfile hygiene, tests after each step, a rollback point and a summary table of what changed. Use when the user asks to "upgrade dependencies", "update packages", "bump versions", "migrate to v<N>", "fix outdated packages", "npm outdated", "update the lockfile", "upgrade the framework", or needs to resolve a deprecation or a vulnerable version.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Dependency upgrades

Move a project to newer dependency versions without breaking it. Work in small, verified, individually revertible steps, and leave a record of what changed and why.

## Workflow

1. **Read project rules.** Check `.atomesusrules` and `AGENTS.md` for the package manager, pinned versions that must not move, supported runtime versions, and the test and build commands. They override this skill.

2. **Establish a clean, green starting point.**
   - `git status` must be clean. If not, ask the user to commit or stash first.
   - Create a branch, for example `chore/deps-<date>`.
   - Identify the package manager from the lockfile (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `bun.lock`, `poetry.lock`, `uv.lock`, `requirements*.txt`, `go.sum`, `pom.xml`, `build.gradle*`). Use that one only.
   - Run the install, test, build, lint and type-check commands and record the results. If the baseline already fails, stop and tell the user: failures after the upgrade must be distinguishable from failures before it.

3. **Inventory what is outdated.** Ask permission, then run the command for the stack:

   | Stack | Command |
   |---|---|
   | JS/TS (npm) | `npm outdated` (`pnpm outdated`, `yarn outdated` / `yarn upgrade-interactive`) |
   | Python | `pip list --outdated` (`poetry show --outdated`, `uv pip list --outdated`) |
   | Go | `go list -u -m all` (direct only: `go list -u -m -f '{{if not .Indirect}}{{.}}{{end}}' all`) |
   | Java (Maven) | `mvn versions:display-dependency-updates` (plugins: `versions:display-plugin-updates`) |
   | Java (Gradle) | `./gradlew dependencyUpdates` if the versions plugin is applied |

   For each outdated package record: current, target, jump type (patch, minor, major), direct or transitive, runtime or dev-only.

4. **Classify and order.**
   - Group A: patch and minor updates of direct dependencies. Low risk; batch by area (test tooling, lint tooling, runtime libraries).
   - Group B: major updates. One package, or one tightly coupled family (a framework and its official plugins, a pair with peer constraints), per step.
   - Group C: runtime or toolchain bumps (Node, Python, Go, JDK, compiler, bundler). Do these alone, and before libraries that require the newer runtime.
   - Order: security fixes first, then Group A, then Group C if needed, then Group B from fewest dependents to most. Upgrade test and type tooling early so it can verify later steps.
   - Set aside anything blocked (peer conflict, unsupported runtime, abandoned package) with the reason.

5. **Research every major before touching it.** Read the changelog, release notes or migration guide for every major version between current and target, not only the latest. Extract: removed and renamed APIs, changed defaults, new minimum runtime, new peer requirements, available codemods. Then search the codebase for each affected API and list the call sites. If the notes are unavailable, say so and treat the step as higher risk.

6. **Write the plan and get approval.** Present the ordered steps, expected code changes per major, the verification commands and the rollback method. In Plan mode save it to `.atomesus/plans/`. Do not start changing versions until the user agrees to the scope.

7. **Execute one step at a time.** For each step:
   1. Change the version with the package manager, not by hand-editing the lockfile:
      - npm: `npm install <pkg>@<version>` (pnpm/yarn: `add` / `up`)
      - Python: edit the constraint, then `poetry update <pkg>`, `uv lock --upgrade-package <pkg>`, or `pip install -U <pkg>` followed by regenerating pinned requirements (`pip-compile`)
      - Go: `go get <module>@<version>` then `go mod tidy`
      - Maven: `mvn versions:use-dep-version -Dincludes=<group>:<artifact> -DdepVersion=<version>` or edit the property in `pom.xml`
   2. Run a codemod if the maintainers provide one (see "Codemods"). Review its diff; codemods miss dynamic usage.
   3. Fix remaining breakages by hand, guided by the migration notes and compiler or type errors.
   4. Verify: install from the lockfile, type-check, lint, tests, build. Use the same commands as the baseline.
   5. Check the lockfile diff: only the intended package and its transitive dependencies should have moved.
   6. Commit manifest, lockfile and code changes together: `chore(deps): bump <pkg> from <a> to <b>`. One step, one commit.

8. **When a step fails.** Read the error; map it to a breaking change from the notes; fix the code. If the same command fails three times the agent stops retrying it: do not loop. Revert the step (`git restore .` back to the last commit, then reinstall from the lockfile), record the package as deferred with the error, and continue with independent steps or ask the user.

9. **Final verification.** After the last step: remove installed dependencies and do a clean install from the lockfile (`npm ci`, `pnpm install --frozen-lockfile`, `poetry install --sync`, `uv sync --frozen`, `go mod verify`, `mvn -U verify`), then run the full test suite and production build. Re-run the outdated command and a vulnerability check (`npm audit`, `pip-audit`, `govulncheck ./...`) to confirm the end state.

10. **Report** using the output format below.

## Codemods

Check the migration guide for an official automated transform before editing call sites by hand. Common forms:

- JS/TS: a package-specific command run with `npx` (many frameworks ship `npx <pkg>-codemod <transform> <path>` or an `upgrade` command); generic transforms with `jscodeshift`.
- Python: `pyupgrade --py<ver>-plus` for syntax; framework-specific upgrade tools; linters with autofix rules for deprecated APIs.
- Go: `go fix ./...`; `gofmt -r 'old -> new'` for simple renames.
- Java: OpenRewrite recipes (`mvn rewrite:run` with the recipe for the target version).

Run a codemod on a clean tree so its diff is isolated, commit or review it separately from manual fixes, and run the formatter afterwards.

## Lockfile hygiene

- Always commit the lockfile together with the manifest change that caused it.
- Never delete and regenerate the lockfile to "fix" a conflict: that upgrades every transitive dependency at once and hides the cause. Resolve the specific conflict instead.
- Never hand-edit a lockfile. Never mix package managers; one lockfile per project.
- In verification and CI use the frozen-install command so the lockfile, not the manifest ranges, decides what is installed.
- Keep version-range style consistent with the project (exact pins vs carets). Do not widen or tighten ranges as a side effect.
- Use overrides (`overrides`, `resolutions`, constraints files, `replace`, `dependencyManagement`) only to force a patched transitive version, with a comment explaining why and when to remove it.
- After Go upgrades run `go mod tidy`; if the repo vendors, also `go mod vendor`.
- Review unexpected lockfile changes: new packages, changed registries or integrity hashes for versions that did not move are red flags.

## Rules

- One major version of one package (or one coupled family) per step. Never run a blanket "update everything to latest" command (`npm update` across majors, `ncu -u` followed by install, `pip install -U` on all packages, `go get -u ./...`) unless the user explicitly asks and accepts the risk.
- When a package is several majors behind, step through each major in order if the migration guides assume it; run tests at each stop.
- Read the migration notes before a major. Do not discover breaking changes by trial and error alone.
- Tests and build run after every step. A step is not done until they match or beat the baseline.
- Do not weaken verification to get green: no deleting or skipping tests, no loosening type checks, no `--force` / `--legacy-peer-deps` / ignoring peer conflicts without telling the user what it hides.
- Ask permission before terminal commands, as the agent always does. Say what each command changes on disk (installs modify `node_modules`, virtualenvs, lockfiles). Stop after three failures of the same command and report instead of retrying.
- Keep unrelated changes out: no refactors, no formatting sweeps, no opportunistic feature use of the new version.
- Do not change the supported runtime range (`engines`, `python_requires`, `go` directive, compiler target) unless an upgrade requires it and the user has agreed; update CI and container files in the same step when it does.
- Respect pins. If a version is pinned with a comment or listed in project rules, leave it and report it.
- Prefer the latest stable release. No pre-releases, release candidates or git refs unless requested.
- Always leave a rollback point: every step is its own commit on a branch, so any one can be reverted without the others.

## Rollback plan

State this in the plan and repeat it in the report:

- Before merge: `git revert <commit>` for one step, or drop the branch for everything. Then reinstall from the restored lockfile.
- After deploy: redeploy the previous build artifact; revert the upgrade commit. Note anything that is not undone by a code revert: database migrations run by the new version, changed on-disk or cache formats, regenerated assets, changed serialized session or queue payloads. Flag these before the step is executed, not after.

## Output format

```
## Dependency upgrade summary

Branch: <name>   Package manager: <tool>   Baseline: <tests/build status before>

| Package | From | To | Type | Scope | Code changes | Status |
|---------|------|----|------|-------|--------------|--------|
| left-lib | 4.17.20 | 4.17.21 | patch | runtime | none | done (abc1234) |
| web-framework | 3.9.1 | 4.2.0 | major | runtime | 14 files, codemod + manual router changes | done (def5678) |
| orm-lib | 5.2.0 | 6.0.1 | major | runtime | n/a | deferred: needs Node 20, project is on 18 |

### Breaking changes handled
- <package> <from> -> <to>: <what changed>, <what was edited, file paths>

### Verification
- Install (frozen): <command> pass/fail
- Type-check / lint: <command> pass/fail
- Tests: <command> <passed/total>, compared with baseline <passed/total>
- Build: <command> pass/fail
- Audit: <advisories before -> after>

### Deferred or skipped
- <package>: <reason>, <what is needed to unblock>

### Rollback
- <how to revert each step; anything not reversible by git revert>

### Follow-ups
- <deprecation warnings still emitted, overrides to remove later, manual QA suggested>
```

## Pitfalls

- Starting from a red baseline and then being unable to tell which failures are new.
- Reading only the latest major's notes when jumping several majors; the breaking changes are cumulative.
- Peer dependency conflicts "solved" with a force flag, leaving two incompatible copies at runtime.
- A green test suite with low coverage of the upgraded library. For major upgrades also start the app or run a smoke path, and say what was not exercised.
- Type definition packages (`@types/*`) or plugin packages left behind on the old major of the library they describe.
- Transitive upgrades changing behaviour while the direct dependency stayed put. Read the lockfile diff.
- Changed defaults that do not break the build: timeouts, strictness flags, serialization formats, TLS settings, date handling. Tests may pass while production behaviour shifts.
- New deprecation warnings ignored. They are the next major's breaking changes; list them.
- Runtime version raised locally but not in CI config, container base image or deployment manifest.
- Monorepos: upgrading a package in one workspace and leaving a different version in another, producing duplicates.
- Go: major versions at v2+ change the import path (`module/v2`); every import must be rewritten, not only `go.mod`.
- Python: upgrading in the global interpreter instead of the project environment, or forgetting to regenerate pinned requirement files.
- Java: version managed by a parent POM or BOM; overriding it in a child can break the aligned set. Upgrade the BOM instead.
- Squashing all steps into one commit, which removes the ability to revert or bisect a single upgrade.
