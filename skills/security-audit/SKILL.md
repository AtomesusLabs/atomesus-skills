---
name: security-audit
description: Reviews a codebase, branch or diff for security vulnerabilities and produces a severity-ranked report with file and line evidence, an exploit scenario and a fix for each finding. Use when the user asks for a "security audit", "security review", "vulnerability scan", "pentest the code", "is this safe", "check for injection / XSS / SSRF / IDOR", "leaked secrets", "dependency CVEs", or wants a PR reviewed before a release.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Security audit

Find vulnerabilities by reading code, tracing untrusted input to dangerous operations, and proving each finding with a location in the repository. The deliverable is a report, not a patch, unless the user asks for fixes.

## Workflow

1. **Read project rules.** Open `.atomesusrules` and `AGENTS.md` if present. They override anything here (scope limits, forbidden commands, reporting conventions).

2. **Fix the scope.** Decide which of these applies and state it in the report:
   - Diff audit: `git diff <base>...HEAD` plus the callers and callees of every changed function.
   - Full audit: the whole repository, prioritised by exposure.
   - Targeted audit: one category or one component the user named.

3. **Map entry points.** List every place outside data enters the program:
   - HTTP routes, RPC and GraphQL resolvers, WebSocket handlers
   - CLI arguments, environment variables, config files
   - Queue consumers, cron jobs, webhooks, file uploads
   - Data read back from a database or cache that another user wrote

   Useful searches (adapt to the stack):
   ```
   rg -n "app\.(get|post|put|patch|delete)|router\.|@(Get|Post|Put|Delete)Mapping|@app\.route|http\.HandleFunc|path\(" 
   rg -n "process\.argv|os\.environ|os\.Getenv|System\.getenv|argparse|flag\."
   ```

4. **Draw trust boundaries.** For each entry point note: who can reach it (anonymous, authenticated user, admin, internal service), what authentication runs before it, and which values the caller controls. Treat anything crossing a boundary as tainted until validated.

5. **Trace sources to sinks.** Follow each tainted value forward until it is validated, encoded, or reaches a sink. Sinks are: query builders, shell and process APIs, template renderers, filesystem paths, outbound HTTP clients, deserializers, redirects, HTML output, log statements.

6. **Check every category** in the list below. For per-language sink names, unsafe APIs and grep patterns, read `references/checklist.md` once you know which languages the repository uses; read only the sections for those languages.

7. **Run scanners with permission.** The agent asks before each terminal command. Propose the read-only scanners that fit the stack (see "Tooling"). If a tool is not installed, say so and continue by reading code; do not install software without asking. If the same command fails three times the agent stops retrying: record the failure in the report and move on.

8. **Confirm each candidate.** Before a finding goes in the report, re-open the file and verify: the input is attacker-controlled, no validation or framework default neutralises it on the path, and the line numbers are current. Anything that fails this check is either dropped or marked `needs verification`.

9. **Rate and write up** using the severity rubric and output format below. In Plan mode, save the remediation plan to `.atomesus/plans/`.

## Categories

**Injection**
- SQL / NoSQL: string concatenation or interpolation into queries, raw-query escape hatches in ORMs, operator injection through unparsed JSON bodies.
- Command: shell invoked with interpolated input, `shell=True` style flags, arguments beginning with `-` passed to a binary.
- Template: user input used as the template itself rather than as a variable; sandbox-less engines.
- Path traversal: user-supplied names joined to a base directory without resolving and re-checking the prefix; archive extraction that trusts entry names.

**Authentication and authorization**
- Routes missing the auth middleware that sibling routes have.
- IDOR: a record fetched by an ID from the request with no ownership or tenant filter in the query.
- Role checks done in the client only, or on the read path but not the write path.
- Session handling: predictable tokens, no expiry, no rotation on login, tokens accepted with algorithm `none` or an unverified signature.
- Password reset and invite flows: token reuse, no expiry, user enumeration through differing responses.

**Secrets**
- Keys, tokens, passwords and private keys in source, fixtures, CI config, container files and `.env` files that are tracked.
- History: a secret removed from the working tree is still exposed. Suggest `gitleaks detect` or `trufflehog git file://.` to cover past commits.
- When a secret is found, report the file and line and the type of credential. Never print the secret value; show the first four characters at most. Recommend rotation, not just deletion.

**Web: XSS, CSRF, SSRF**
- XSS: raw HTML sinks, disabled auto-escaping, user input in `href`/`src` attributes, script contexts and inline event handlers.
- CSRF: state-changing endpoints that rely on cookies with no token and no `SameSite` protection; GET requests that mutate.
- SSRF: server-side fetch of a URL the caller supplies, with no allowlist; check redirects and DNS rebinding to internal ranges and cloud metadata addresses.
- Open redirect: redirect targets taken from a query parameter.

**Deserialization**
- Native object deserializers fed untrusted bytes, YAML loaders in unsafe mode, XML parsers with external entities enabled, polymorphic type handling in JSON libraries.

**Cryptography**
- MD5 or SHA-1 for passwords or signatures; passwords hashed without a slow, salted KDF.
- ECB mode, static or reused IVs and nonces, hard-coded keys.
- Non-cryptographic random generators used for tokens.
- Secret comparison with ordinary equality instead of a constant-time function.
- TLS verification disabled.

**Dependencies**
- Known CVEs in direct and transitive packages. Report the package, installed version, fixed version and whether the vulnerable function is reachable from this code.

**Configuration**
- CORS: wildcard origin combined with credentials, or origin reflected from the request.
- Missing headers: `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options`, frame restrictions.
- Debug mode, verbose error pages, admin consoles or stack traces enabled in production config.
- Cookies without `Secure`, `HttpOnly`, `SameSite`.
- Default credentials, permissive file modes, containers running as root, storage buckets that are public.

**Logging and data exposure**
- PII, credentials, tokens, full request bodies or payment data written to logs.
- Responses that return more fields than the client needs (password hashes, internal IDs, other users' data).
- User input written to logs without newline stripping (log forging).

## Tooling

Ask before running each one. All are read-only against the local checkout.

| Purpose | Command |
|---|---|
| Secrets in tree and history | `gitleaks detect --redact` or `trufflehog git file://. --only-verified` |
| JS/TS dependencies | `npm audit --omit=dev` (also `pnpm audit`, `yarn npm audit`) |
| Python dependencies | `pip-audit` (add `-r requirements.txt` when not in a venv) |
| Go dependencies | `govulncheck ./...` |
| Any lockfile, including Java | `osv-scanner scan -r .` |

Scanner output is a lead, not a finding. Confirm reachability in code before rating it above Low.

## Severity rubric

| Severity | Criteria |
|---|---|
| Critical | Exploitable remotely with no authentication or with any ordinary account, and leads to code execution, full data access, authentication bypass or takeover of other accounts. Also: a live production credential in the repository. |
| High | Exploitable but needs a precondition (an authenticated low-privilege user, a specific feature enabled, victim interaction with little effort), and exposes sensitive data or lets one user act as another. |
| Medium | Limited impact or hard to exploit: needs unusual configuration, significant victim interaction or a second bug to chain with. Includes missing defences that matter (no CSRF token on a sensitive form, weak password hashing). |
| Low | Hardening gaps and defence-in-depth issues with no direct exploit path: missing headers, verbose errors, unreachable vulnerable dependency. |

Rate by impact times likelihood for this deployment, not by category name. An SQL injection in an offline admin script is not Critical. When exposure is unknown, state the assumption next to the rating.

## Rules

- Report only findings you can point to in code. Every finding carries at least one `path/to/file.ext:line` that you have opened in this session.
- If you suspect an issue but cannot confirm the full path from input to sink (code not in the repository, framework behaviour you could not check, runtime config you cannot see), list it under "Needs verification" and say exactly what must be checked.
- Never run exploits, fuzzers, scanners or proof-of-concept requests against production or any system the user has not explicitly confirmed is theirs and safe to test. Default to static analysis. A local proof of concept requires the user's go-ahead and a local or disposable environment.
- Do not exfiltrate, print in full, or reuse any secret discovered during the audit.
- Do not modify code during an audit unless asked. If asked to fix, fix one finding per change and add a test that fails without the fix.
- Do not pad the report. No generic advice that is not tied to a location. Zero findings in a category is a valid result; say which categories were checked.
- State what was not reviewed (generated code, vendored directories, infrastructure outside the repository).

## Output format

```
# Security audit: <repo or PR>

Scope: <full | diff base..head | targeted>   Commit: <sha>
Assumed exposure: <internet-facing API, internal tool, ...>
Not reviewed: <paths or areas>

## Summary
| # | Severity | Title | Location |
|---|----------|-------|----------|
| 1 | Critical | SQL injection in order search | src/api/orders.py:88 |

## Findings

### 1. <Title>  [Critical]
Category: Injection / SQL
Location: src/api/orders.py:88 (sink), src/api/orders.py:71 (source)
Evidence:
    <the 2-6 relevant lines, quoted from the file>
Exploit scenario: <who the attacker is, the request they send, what they get>
Fix: <specific change, with a short corrected snippet>
Verification: <test or check that proves the fix>

## Needs verification
- <suspicion> at <file:line>. Unknown: <what could not be confirmed>. Check: <how to confirm>.

## Dependency advisories
| Package | Installed | Fixed in | Advisory | Reachable? |

## Categories checked
<list, each marked "findings" or "none found">
```

Order findings by severity, then by ease of exploitation.

## Pitfalls

- Flagging a pattern without tracing the data. A raw query built from a constant is not an injection.
- Missing the framework default. Many template engines escape by default and many ORMs parameterise; the bug is where the code opts out.
- Auditing only the changed lines of a diff. A new caller can make an old, previously safe function reachable with tainted input.
- Checking authentication and forgetting authorization. A logged-in user reading another tenant's record is the most common high-severity finding.
- Trusting a secret is gone because the file was deleted. It stays in history and must be rotated.
- Treating every scanner advisory as exploitable, or dismissing all of them as noise. Check reachability for each.
- Stale line numbers after the file was edited mid-audit. Re-read before writing the report.
- Reporting test fixtures and example keys as leaked credentials without checking whether they are real.
