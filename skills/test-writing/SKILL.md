---
name: test-writing
description: Writes or improves unit, integration and end-to-end tests that match the project's existing framework and style, cover edge cases and stay deterministic. Use when the user asks to add tests, raise coverage, test a function or endpoint, write a regression test, or set up a test framework.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Test writing

Write tests that catch real regressions and that the team will want to keep. A good test fails for one clear reason and reads like a specification.

## Workflow

1. **Find the existing setup.** Read `.atomesusrules` / `AGENTS.md`, then look for:
   - JS/TS: `vitest.config.*`, `jest.config.*`, `playwright.config.*`, `"test"` script in `package.json`.
   - Python: `pytest.ini`, `pyproject.toml [tool.pytest]`, `conftest.py`.
   - Go: `*_test.go` next to the code. Java/Kotlin: `src/test/`, JUnit version in the build file.
   Match the framework, file naming, folder layout, fixtures and assertion style already in use. Only introduce a new framework if there is none, and ask first.
2. **Read the code under test** and list its behaviours: inputs, outputs, side effects, errors it raises.
3. **Plan the cases** before writing code (see Case design). Share the list if it is long.
4. **Write the tests** with the Arrange / Act / Assert shape and one behaviour per test.
5. **Run them.** Run only the new test file first, then the related suite. Every new test must pass, and must fail if you break the code it covers (try it once by temporarily inverting a condition, then revert).
6. **Report** what is covered and what is still not.

## Case design

For each behaviour, cover:
- **Happy path:** typical valid input.
- **Boundaries:** empty, one item, max size, zero, negative, exactly at a limit, one past it.
- **Invalid input:** wrong type, missing field, malformed string; assert the specific error, not just "throws".
- **State and order:** calling twice, calling out of order, concurrent calls if relevant.
- **Regression:** the exact input from a reported bug, with a comment linking the issue.

Prefer a table-driven / parametrised test when several cases share one shape (`pytest.mark.parametrize`, `test.each`, Go table tests).

## Choosing the level

| Level | Use for | Keep in mind |
|---|---|---|
| Unit | Pure logic, parsing, calculations, small classes | Fast; no network, disk or clock |
| Integration | DB queries, HTTP handlers, modules working together | Use a real test DB or container if the project already does; reset state per test |
| End-to-end | A few critical user journeys | Slow and brittle; stable selectors (`data-testid`, roles), no fixed sleeps |

Most new tests should be unit tests. Add an integration test when the bug or feature lives in the wiring.

## Rules

- **Test behaviour, not implementation.** Assert on outputs and observable effects, not on private methods or the exact sequence of internal calls.
- **Mock at the boundary only:** network, clock, randomness, file system, third-party services. Do not mock the module under test or simple value objects.
- **Deterministic:** fake timers or injected clocks, seeded random generators, fixed test data. No `sleep` to wait for async work; await the promise or poll with a timeout.
- **Independent:** each test sets up its own data and cleans up; tests pass in any order.
- **Readable names:** `returns_empty_list_when_no_orders_match` or `it("rejects expired tokens")`. The name should say what breaks if it fails.
- **Small fixtures:** build only the fields the test needs; use factories/builders when objects are large.
- Never weaken an assertion just to make a test pass. If the code is wrong, say so.

## Snippets

Python (pytest):
```python
import pytest
from billing import apply_discount

@pytest.mark.parametrize("total, code, expected", [
    (100, "SAVE10", 90),
    (100, None, 100),
    (0, "SAVE10", 0),
])
def test_apply_discount(total, code, expected):
    assert apply_discount(total, code) == expected

def test_apply_discount_rejects_unknown_code():
    with pytest.raises(ValueError, match="unknown code"):
        apply_discount(100, "NOPE")
```

TypeScript (vitest):
```ts
import { describe, it, expect, vi } from "vitest";
import { isExpired } from "./token";

describe("isExpired", () => {
  it("is false one second before expiry", () => {
    vi.useFakeTimers().setSystemTime(new Date("2026-01-01T00:00:00Z"));
    expect(isExpired({ exp: Date.parse("2026-01-01T00:00:01Z") / 1000 })).toBe(false);
    vi.useRealTimers();
  });
});
```

## Output format

```
Added tests: <paths>
Cases covered: <bullet list, grouped by behaviour>
Result: <N passed> (command used)
Not covered yet: <behaviours or paths still untested, and why>
```

## Pitfalls

- Snapshot tests of large objects that nobody reads; prefer targeted assertions.
- Tests that pass even when the code is deleted (asserting on a mock you configured).
- Coverage chasing: 100% line coverage with no assertions on edge cases.
