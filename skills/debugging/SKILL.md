---
name: debugging
description: Finds the root cause of a bug, crash, failing test, error message or unexpected behaviour by reproducing it, forming hypotheses and testing them one at a time, then fixes it with a regression test. Use when the user reports an error, stack trace, flaky test, "it doesn't work", "why is this returning X", or a production incident.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Debugging

Find the cause, not a way to make the symptom disappear. Work like a scientist: reproduce, observe, hypothesise, test, repeat.

## Workflow

1. **Capture the report precisely.** Write down:
   - Exact error text and stack trace (ask the user to paste it if you only have a summary).
   - Expected behaviour vs actual behaviour.
   - When it started, and what changed around then (deploy, dependency bump, config, data).
   - Environment: OS, runtime version, branch, flags.
2. **Read the project rules** (`.atomesusrules` / `AGENTS.md`) for the test and run commands.
3. **Reproduce it.** Aim for the smallest, fastest reproduction:
   - A single failing test is ideal: run only that test (`pytest path::test_name -x`, `npx vitest run file -t "name"`, `go test ./pkg -run TestName`).
   - If no test exists, write a tiny script or a failing test that shows the bug.
   - If you cannot reproduce it, say so and list what you tried. Do not "fix" a bug you have never seen.
4. **Locate.** Start from the top frame of the stack trace that is in the project's own code, not in a library. Read that function fully. Then narrow:
   - Add temporary logging or use a debugger at the boundary between "data is still correct" and "data is wrong".
   - Binary search in time with `git bisect` when the bug is a regression and you have a good and a bad commit.
   - Binary search in code by disabling halves of the suspect logic or inputs.
5. **Hypothesise, then test one hypothesis at a time.** State it ("the cache returns a stale user because the key ignores tenant_id"), predict what you will see if it is true, and run the check. Keep a short list of hypotheses ruled out, with the evidence.
6. **Fix the cause.** Make the smallest change that removes the cause. If the cause is upstream (bad data, a library bug), fix at the right layer or add a clear guard with a comment explaining why.
7. **Prove it.** Add or keep a regression test that failed before the fix and passes after. Run the related test file, then the wider suite if it is fast.
8. **Clean up.** Remove temporary logs, debug flags and scratch files.
9. **Report** in the output format.

## Where bugs usually hide

- **Recent changes:** `git log -p --since="3 days ago" -- <path>` and `git diff <last-good>..HEAD`.
- **Boundaries:** serialisation (JSON, dates, decimals), encodings (UTF-8, line endings), time zones, units, off-by-one at pagination limits.
- **State:** caches, globals, singletons, module-level variables, stale build output (`dist/`, `__pycache__`, `.next/`), a dev server that did not reload.
- **Async:** missing `await`, unhandled rejections, race between two requests, event listeners added twice.
- **Environment:** different runtime version, missing env var, a `.env` that is not loaded, path differences between Windows and Unix, case-sensitive file systems.
- **Dependencies:** a minor version that changed behaviour; check the lockfile diff.

## Flaky tests

1. Run the test in a loop to measure the flake rate (`for i in $(seq 1 30); do <cmd> || break; done`).
2. Look for shared state between tests, real time (`Date.now`, `time.time`, sleeps), network calls, random data without a seed, and test order dependence (run the file in reverse or random order).
3. Fix the dependency (fake timers, seeded randomness, isolated fixtures). Do not add retries or longer sleeps as the fix.

## Rules

- Change one thing at a time, so you know which change mattered.
- Never delete or skip a failing test to make the suite green unless the user explicitly asks; if a test is wrong, explain why and fix the test.
- Do not wrap the failing code in a broad try/catch to hide the error.
- If the same command fails three times, the agent stops and hands over. Before that happens, step back and change approach instead of retrying the same thing.
- For production incidents, separate mitigation (roll back, feature flag off) from the fix, and say which one you are doing.

## Output format

```
## Bug: <one line>

Root cause: <what was actually wrong, and why it produced the symptom>
Evidence: <the log line, test output or experiment that proves it>

Fix: <files changed and what changed>
Regression test: <test name and path>

Ruled out: <hypotheses checked and rejected, one line each>
Follow-ups: <related risks you noticed but did not change>
```

## Pitfalls

- Fixing the line in the stack trace when the bad value was created three calls earlier.
- Declaring victory because the error message changed. Confirm the expected behaviour now happens.
- Leaving debug logging in the final diff.
