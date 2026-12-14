# Per-language security checklist

Read the "All languages" section, then only the sections for languages present in the repository. Each item names what to search for and what makes it a real finding. A match is a lead: confirm that attacker-controlled data reaches it before reporting.

## Contents
- All languages
- JavaScript / TypeScript (Node and browser)
- Python
- Go
- Java / Kotlin
- SQL and migrations
- Infrastructure and CI files

## All languages

- [ ] Every state-changing route has authentication, and an authorization check tied to the specific resource, not only to the role.
- [ ] Lookups by ID include the owner or tenant in the query predicate.
- [ ] File paths built from input are resolved to an absolute path and checked to still start with the intended base directory.
- [ ] Outbound requests to caller-supplied URLs go through an allowlist; the resolved IP is checked against private, loopback, link-local ranges; redirects are re-validated or disabled.
- [ ] Redirect targets are relative paths or matched against an allowlist.
- [ ] Upload handlers limit size, check type by content, store outside the web root, and generate the stored filename.
- [ ] Rate limits exist on login, password reset, OTP and other guessable endpoints.
- [ ] Error handlers return generic messages; stack traces stay server-side.
- [ ] Logs never contain passwords, tokens, session IDs, full card numbers, or request bodies of auth endpoints.
- [ ] Secrets come from the environment or a secret store; tracked `.env`, `*.pem`, `*.key`, `credentials*`, `*.tfstate` files are findings.
- [ ] Tokens and IDs that must be unguessable come from a cryptographic random source.
- [ ] Regexes applied to user input have no nested quantifiers that allow catastrophic backtracking.

Secret search starters:
```
rg -n -i "(api[_-]?key|secret|passwd|password|token|private[_-]?key)\s*[:=]\s*['\"][^'\"]{8,}"
rg -n "BEGIN (RSA|EC|OPENSSH|PGP) PRIVATE KEY"
git log --all --diff-filter=D --name-only -- "*.env" "*.pem" "*.key"
```

## JavaScript / TypeScript

Injection
- [ ] `child_process.exec`, `execSync`, or `spawn` with `shell: true` and interpolated input. Safe form: `execFile`/`spawn` with an argument array, plus `--` before user-supplied arguments.
- [ ] `eval`, `new Function`, `vm.runIn*`, `setTimeout`/`setInterval` with a string.
- [ ] Raw SQL: template literals inside `query(...)`, `sequelize.query`, `knex.raw`, `$queryRawUnsafe`, `$executeRawUnsafe`. Tagged-template raw queries are parameterised; the `Unsafe` variants are not.
- [ ] Document stores: request body passed directly as a filter (`find(req.body)`), allowing `$ne`, `$gt`, `$where` operators.
- [ ] `fs.*` and `path.join` with request values; `res.sendFile` without a `root` option.
- [ ] Template engines compiling a user-supplied template string.

Web
- [ ] `innerHTML`, `outerHTML`, `document.write`, `insertAdjacentHTML`, `dangerouslySetInnerHTML`, `v-html`, `[innerHTML]`, `bypassSecurityTrust*` with unsanitised data.
- [ ] `href`/`src` bound to user data without rejecting `javascript:` and `data:` schemes.
- [ ] `postMessage` listeners that do not check `event.origin`.
- [ ] `cors({ origin: true, credentials: true })` or origin reflected from the request header.
- [ ] Missing security header middleware; cookies set without `httpOnly`, `secure`, `sameSite`.
- [ ] Tokens stored in `localStorage` in an app that also has an XSS sink.

Auth and crypto
- [ ] `jwt.decode` used where `jwt.verify` is required; `verify` without an `algorithms` allowlist.
- [ ] `Math.random()` for tokens, reset codes or filenames.
- [ ] `crypto.createHash('md5' | 'sha1')` for passwords; `createCipher` (deprecated, no IV); `===` on secrets instead of `crypto.timingSafeEqual`.
- [ ] `rejectUnauthorized: false` or `NODE_TLS_REJECT_UNAUTHORIZED=0`.

Language-specific
- [ ] Prototype pollution: recursive merge or `Object.assign` of parsed input into a shared object; keys `__proto__`, `constructor`, `prototype` not filtered.
- [ ] Type confusion: `req.query.x` assumed to be a string but may be an array or object.
- [ ] `postinstall` scripts and unpinned git or URL dependencies in `package.json`.
- [ ] Client bundles embedding server-only environment variables.

## Python

Injection
- [ ] `subprocess.*` with `shell=True`, `os.system`, `os.popen`, with interpolated input. Safe form: argument list, no shell.
- [ ] `eval`, `exec`, `compile`, `__import__` on input.
- [ ] SQL built with f-strings, `%`, `.format` or `+` and passed to a DB-API `.execute()` call, `.raw()`, `.extra()`, `text()`. Safe form: placeholders with a parameter tuple or bound parameters.
- [ ] `render_template_string` or `Template(user_input)`; `Environment(autoescape=False)`; `mark_safe`, `|safe`, `Markup()` on user data.
- [ ] `open(os.path.join(base, name))` without `os.path.realpath` plus prefix check; `send_file` with a request-derived path; `tarfile.extractall` / `zipfile.extractall` on untrusted archives without member filtering.

Deserialization and parsing
- [ ] `pickle.load(s)`, `marshal`, `shelve`, `dill`, `joblib.load`, `torch.load` without weights-only mode, `numpy.load(allow_pickle=True)` on untrusted data.
- [ ] `yaml.load` without `SafeLoader`; safe form is `yaml.safe_load`.
- [ ] XML parsing of untrusted input with the standard library parsers or `lxml` with entity resolution enabled.

Auth, crypto, config
- [ ] `random` module for tokens; safe form is `secrets`.
- [ ] `hashlib.md5`/`sha1` for passwords; safe form is a dedicated password hasher (argon2, bcrypt, scrypt).
- [ ] `requests.*(verify=False)`; requests without `timeout`.
- [ ] `DEBUG = True`, `ALLOWED_HOSTS = ['*']`, hard-coded `SECRET_KEY`, `app.run(debug=True)`.
- [ ] `@csrf_exempt` on cookie-authenticated views; serializers with `fields = '__all__'` exposing or accepting sensitive fields (mass assignment).
- [ ] Missing permission classes or dependency-injected auth on individual routes; querysets not filtered by `request.user`.
- [ ] `assert` used for security checks (stripped under `-O`).
- [ ] `tempfile.mktemp`, predictable temp paths.

## Go

Injection
- [ ] `fmt.Sprintf` or `+` building SQL passed to `db.Query`, `Exec`, `Raw`. Safe form: placeholders with arguments.
- [ ] `exec.Command("sh", "-c", ...)` with interpolated input; user input as the command name.
- [ ] `text/template` used to produce HTML (no escaping); `template.HTML`, `template.JS`, `template.URL` conversions on user data.
- [ ] `filepath.Join(base, userInput)` without a cleaned prefix check; `http.ServeFile` with request-derived paths; archive extraction without checking entry names for `..`.

Web and network
- [ ] `http.Get(userURL)` and default client use without timeout; no dial-time IP check for SSRF.
- [ ] `InsecureSkipVerify: true`.
- [ ] `http.ListenAndServe` with no read/write timeouts (slow-client exhaustion).
- [ ] Request bodies read without `http.MaxBytesReader`.
- [ ] Missing auth middleware on a subrouter; handlers registered on the default mux by imported packages (`net/http/pprof`, `expvar`) on a public listener.

Crypto and correctness
- [ ] `math/rand` for tokens; safe form is `crypto/rand`.
- [ ] `md5`, `sha1`, `des`, `rc4` for security purposes; `==` on MACs instead of `subtle.ConstantTimeCompare` / `hmac.Equal`.
- [ ] Ignored errors (`_ =`) from auth, crypto, or validation calls.
- [ ] Data races on shared maps or auth state (run `go test -race` locally with permission).
- [ ] Integer conversions that truncate sizes or lengths taken from input.
- [ ] `unsafe` and `cgo` handling untrusted buffers.

## Java / Kotlin

Injection
- [ ] `Statement` or `createQuery`/`createNativeQuery` with concatenated strings. Safe form: `PreparedStatement` or named parameters. In mapper XML, `${}` interpolates raw text while `#{}` binds.
- [ ] `Runtime.exec` or `ProcessBuilder` with a single interpolated string or a shell wrapper.
- [ ] Expression languages (SpEL, OGNL, MVEL, EL) evaluating user input; template engines rendering a user-supplied template.
- [ ] `new File(base, userInput)` / `Paths.get` without `normalize()` and `startsWith(base)`; zip extraction without entry-name checks.
- [ ] JNDI lookups or logging patterns that resolve user-controlled lookups.

Deserialization and XML
- [ ] `ObjectInputStream.readObject` on untrusted bytes; `XMLDecoder`; XStream without an allowlist; YAML parsing with a non-safe constructor.
- [ ] JSON polymorphic typing enabled globally (`enableDefaultTyping`, broad `@JsonTypeInfo(use = Id.CLASS)`).
- [ ] `DocumentBuilderFactory`, `SAXParserFactory`, `XMLInputFactory`, `TransformerFactory` without disabling DOCTYPE and external entities.

Auth, config, crypto
- [ ] Security filter chain with `permitAll()` on broad patterns, `csrf().disable()` on a cookie-session app, missing method-level checks (`@PreAuthorize`) on service methods that take an ID.
- [ ] Management/actuator endpoints exposed without auth (`management.endpoints.web.exposure.include=*`).
- [ ] Request bodies bound straight to persistence entities (mass assignment).
- [ ] `java.util.Random` for tokens; safe form is `SecureRandom`.
- [ ] `MessageDigest` MD5/SHA-1 for passwords; `Cipher.getInstance("AES")` (defaults to ECB) or explicit `ECB`; static IVs; hard-coded keys.
- [ ] Trust managers or hostname verifiers that accept everything.
- [ ] `String.equals` on secrets instead of `MessageDigest.isEqual`.

## SQL and migrations

- [ ] Dynamic SQL inside stored procedures (`EXECUTE` of a concatenated string).
- [ ] Application database user has owner or superuser rights; grants broader than needed.
- [ ] Sensitive columns (passwords, tokens, national IDs) stored in plaintext.
- [ ] Row-level security or tenant column missing on multi-tenant tables.
- [ ] Seed files containing real credentials or default admin accounts.

## Infrastructure and CI files

- [ ] Container files: runs as root, `ADD` from remote URLs, secrets in `ARG`/`ENV` or copied into a layer, base image on a floating tag.
- [ ] Compose and orchestration manifests: privileged containers, host network or host path mounts, database ports published on all interfaces, secrets in plain env values.
- [ ] Infrastructure-as-code: storage with public read, security groups open to `0.0.0.0/0` on admin ports, unencrypted volumes, wildcard IAM actions or principals, state files committed.
- [ ] CI workflows: untrusted PR input interpolated into shell steps, workflows triggered by forks with access to secrets, third-party actions pinned to a mutable tag rather than a commit, secrets echoed to logs, over-broad token permissions.
- [ ] Reverse proxy config: missing TLS redirect, permissive CORS added at the proxy, path normalisation mismatches that bypass route-level auth, trusting `X-Forwarded-For` from any client.
