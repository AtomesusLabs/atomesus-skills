---
name: performance
description: Diagnoses and fixes slow code by measuring first, locating the hot path with a profiler, applying a targeted fix and proving the gain with a before/after benchmark on the same input. Use when the user says "slow", "performance", "optimize", "speed up", "latency", "high CPU", "memory leak", "N+1", "slow query", "bundle size", "Lighthouse score", "janky render", or asks why an endpoint, script, page or test suite takes too long.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Performance

Make code measurably faster or lighter. Every change is justified by a measurement taken before it and confirmed by a measurement taken after it. No measurement, no optimization.

## Workflow

1. **Read project rules.** Check `.atomesusrules` and `AGENTS.md` for performance budgets, benchmark commands and forbidden tooling. They override this skill.

2. **Define the target.** Write down, in one line each:
   - The operation: a specific endpoint, command, page load, query, or function.
   - The metric: wall time, p95 latency, CPU time, peak memory, allocations, bundle bytes, LCP/INP, query count.
   - The goal: a number if the user gave one; otherwise "find and remove the largest cost".
   - The input: a fixed, representative workload (a request file, a dataset, a seeded fixture). Save it so it can be replayed unchanged.

   If the user only said "it's slow", ask which operation and how they observed it, or reproduce it yourself before going further.

3. **Record the baseline.** Run the operation on the fixed input at least 5 times (more for sub-100 ms operations) and record median and spread. Discard the first run if there is warm-up (JIT, caches, connection pools). Note machine, build mode and dataset size. Use a production-like build: no debug flags, no dev server for frontend numbers.

4. **Profile to find the hot path.** Pick the tool for the stack from the table below and ask permission before running it. Read the output top-down: which function, query or component owns the largest share of the metric? Name it with file and line. If the top entry is under about 10% of the total, the cost is spread out; look for a structural cause (too many calls, too much data) rather than a slow line.

5. **Form one hypothesis.** State it as: "X at `file:line` costs N because of Y; changing it to Z should save about M." Check it against the list of common causes below.

6. **Apply one fix.** Smallest change that addresses the measured cost. Keep behaviour identical; run the existing tests.

7. **Re-measure with the same input, same machine, same build mode, same run count.** Compare medians. If the improvement is within the noise of the baseline, the fix did not work: revert it and return to step 4.

8. **Repeat or stop.** Re-profile; the hot path has moved. Stop when the goal is met, or when the next candidate saves less than it costs in complexity. Say which.

9. **Report the numbers** in the output format below. In Plan mode, write the plan with the baseline already measured to `.atomesus/plans/`.

## Profilers

| Stack | CPU / time | Memory | Notes |
|---|---|---|---|
| Python | `py-spy record -o profile.svg -- python app.py` or `py-spy top --pid <pid>`; `python -m cProfile -o out.prof script.py` then `python -m pstats out.prof` (`sort cumtime`, `stats 25`) | `tracemalloc` snapshots, compared between two points | py-spy samples a running process without code changes; cProfile adds overhead that inflates small functions. |
| Node | `node --prof app.js` then `node --prof-process isolate-*.log`; `clinic doctor -- node app.js`, `clinic flame -- node app.js` | `node --inspect` plus heap snapshots; `clinic heapprofiler` | Drive load while profiling; an idle server profiles as idle. |
| Go | `go test -bench=. -cpuprofile cpu.out` then `go tool pprof -top cpu.out`; live service: `net/http/pprof` and `go tool pprof http://localhost:6060/debug/pprof/profile?seconds=30` | `-memprofile mem.out`, `pprof -alloc_space`; `/debug/pprof/heap` | Use `-benchmem` and `benchstat old.txt new.txt` for comparison. |
| Java | JFR: `java -XX:StartFlightRecording=duration=60s,filename=rec.jfr ...`; async sampling profilers for flame graphs | Heap dump plus dominator tree; GC logs | Use JMH for microbenchmarks; hand-rolled loops mislead because of JIT. |
| Browser | DevTools Performance panel: record the interaction, read the main-thread flame chart, look for long tasks | Memory panel: heap snapshots, allocation timeline | Enable CPU throttling to approximate mid-range devices. |
| Page load | `npx lighthouse <url> --output=json --output-path=lh.json` | | Run 3-5 times and take the median; single runs vary a lot. |
| Database | `EXPLAIN (ANALYZE, BUFFERS) <query>` (PostgreSQL), `EXPLAIN ANALYZE` (MySQL 8+), `EXPLAIN QUERY PLAN` (SQLite) | | `ANALYZE` executes the statement: wrap writes in a transaction and roll back. |
| Any CLI | `hyperfine --warmup 3 '<cmd>'` | `/usr/bin/time -v <cmd>` for peak RSS | |

If a profiler is not installed, ask before installing, or fall back to timing instrumentation around suspected regions (and remove it afterwards).

## Common causes and fixes

Match the profile to one of these before inventing something new.

**N+1 queries.** Signature: query count grows with result size; many near-identical statements in the query log. Confirm by logging or counting queries for one request. Fix with eager loading, a join, or one `WHERE id IN (...)` fetch followed by an in-memory group. Verify the count dropped to a constant.

**Missing or unused index.** Signature: `EXPLAIN` shows a sequential/full scan over many rows to return few, or a sort without index support. Fix with an index matching the filter and order columns (equality columns first, then range, then sort). Re-run `EXPLAIN` to confirm the planner uses it. Check for functions or casts on the column that defeat the index. Mention write cost and migration locking for large tables.

**Too much data.** `SELECT *` on wide rows, no pagination, loading whole files or tables to use a small part, oversized API payloads. Fix by selecting needed columns, paginating, streaming.

**Repeated work that could be cached.** Same pure computation or same remote call with the same arguments inside a loop or across requests. Fix by hoisting out of the loop, memoizing per request, or caching with an explicit key, TTL and invalidation rule. State all three. Do not cache what is user-specific under a shared key.

**Chatty I/O.** Many small sequential network, disk or database calls. Fix by batching (bulk insert, multi-get, pipelining) or by running independent calls concurrently with a bounded limit.

**Algorithmic complexity.** Nested loops over the same collection, linear membership tests inside a loop, repeated sorting, string building by repeated concatenation, regex recompiled per call. Fix with a set or map lookup, a single pass, sort once, builders. State the before and after complexity and the input size at which it matters.

**Memory leaks and growth.** Signature: memory rises across identical iterations and does not return after GC. Compare two heap snapshots taken N iterations apart and look at what grew. Usual suspects: unbounded caches and maps, listeners or timers never removed, closures holding large objects, global accumulators, goroutines or threads that never exit, unclosed connections and file handles.

**Blocking the wrong thread.** Synchronous file, crypto or CPU-heavy work on an event loop or UI thread. Fix by moving to async APIs, a worker, or chunking.

**Bundle size.** Measure with the bundler's analyzer (`npx vite-bundle-visualizer`, `webpack-bundle-analyzer`, `source-map-explorer`). Fix by removing or replacing heavy dependencies, importing specific modules instead of whole libraries, route-level code splitting, lazy-loading below-the-fold code, checking for duplicated package versions. Report gzip or brotli size, not just raw.

**Render loops and wasted renders.** Signature: components re-render with unchanged props, an effect that sets state it depends on, layout thrash from interleaved DOM reads and writes. Confirm with the framework's profiler. Fix by stabilising references, correcting dependency lists, moving state down, virtualising long lists, batching DOM reads before writes. Add memoization only where the profiler shows a costly re-render.

**Startup and cold paths.** Eager imports of heavy modules, synchronous config or network work at import time, no connection pooling.

## Rules

- Do not optimize without a measurement that identifies the cost. "This looks slow" is a hypothesis, not a finding. If you cannot measure (no access, no reproducible input), say so and give ranked hypotheses labelled as unmeasured instead of editing code.
- Baseline and result use the same input, environment, build mode and run count. If any differ, the comparison is invalid; redo it.
- Report medians with a spread (min-max or standard deviation) from multiple runs, never a single run.
- One change per measurement. Bundled changes cannot be attributed.
- Revert changes that do not produce a gain outside noise. Do not leave speculative optimizations in the code.
- Preserve behaviour. Run the tests after every change; a faster wrong answer is a regression.
- Do not profile or load-test production without explicit user approval. Prefer a local or staging copy with production-sized data.
- The agent asks permission before terminal commands; group related commands in one request where sensible and explain what each produces. If the same command fails three times the agent stops: report the error and choose another tool rather than retrying variations blindly.
- Remove temporary instrumentation, profile output and debug flags before finishing, or list the files left behind.
- State trade-offs: memory for speed, staleness for cache hits, write cost for indexes, readability for micro-gains.

## Output format

```
## Performance report: <operation>

Target: <metric and goal>
Input: <fixed workload, where it is saved>
Environment: <machine, runtime version, build mode, dataset size>

### Baseline
<metric>: <median> (<spread>, n=<runs>)

### Hot path
1. <function/query/component> at <file:line>: <share of total>
   Evidence: <profiler and the relevant lines of its output>

### Changes
| # | Change | Location | Before | After | Delta |
|---|--------|----------|--------|-------|-------|
| 1 | Eager-load order items (N+1) | app/orders.py:42 | 1840 ms, 201 queries | 210 ms, 2 queries | -89% |

### Result
<metric>: <before median> -> <after median> (<percent>), n=<runs>, same input
Tests: <command, pass/fail>

### Tried and reverted
- <change>: <measured effect, why reverted>

### Trade-offs and follow-ups
- <cache invalidation rule, index write cost, remaining hot spot and its share>
```

How to reproduce the benchmark goes in the report as an exact command.

## Pitfalls

- Benchmarking a debug build or dev server and drawing conclusions about production.
- Tiny test datasets. An N+1 or a full scan is invisible with ten rows; use realistic volume.
- Measuring a cold run before and a warm run after, then crediting the fix for the cache.
- Profiler overhead distorting results: deterministic tracing exaggerates many small calls. Cross-check with a sampling profiler or plain timing.
- Microbenchmarks the compiler optimises away, or that never reach steady state.
- Optimizing the function that looks ugly rather than the one at the top of the profile.
- Adding a cache with no invalidation, no size bound or a key that omits the user or tenant.
- Adding indexes for every slow query without checking write load, duplicates of existing indexes, or lock behaviour during creation.
- Wrapping everything in memoization, which costs comparisons and memory and can make renders slower.
- Unbounded concurrency replacing sequential calls and exhausting the connection pool or tripping rate limits.
- Reporting an average that hides a bad tail. For latency, give p95 or p99 as well.
- Calling it done after the first win without re-profiling to see what is now on top.
