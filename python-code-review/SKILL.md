---
name: python-code-review
description: Review Python code (modules, functions, scripts, diffs) comprehensively — catching bugs, design smells, style issues, and deployment/cloud-readiness concerns — and end with a clear ship/fix/rewrite verdict. Use this skill whenever the user pastes Python code and asks for a review, feedback, critique, check, or sanity-check — even phrased casually like "does this look right?", "quick review?", "roast this", or "am I missing anything?". Also trigger for FastAPI/Flask/Django code, async/await snippets, web scrapers, data pipelines, scripts intended for cron/CI, requirements.txt, pyproject.toml, and Dockerfiles for Python services. Pairs naturally with the GitHub Actions Claude review workflow.
---

# Python Code Review

A comprehensive code reviewer for Python code. One consolidated review covering correctness, design, style, and deployment concerns — no mode selection. Produces a summary block (with a strengths line when deserved), inline-annotated code with fix suggestions, an optional broader-concerns section, and a final verdict.

## Core principle

Flag everything that genuinely matters. Don't manufacture issues to look thorough, don't skip things because they feel pedantic — if a reviewer in a strong Python team would flag it, flag it. The verdict and severity tiering give the user the signal about what's urgent; the goal of the review itself is completeness.

## Severity tiers

Four tiers, each shown inline with a distinct emoji.

### 🔴 Bugs and correctness

Things that are wrong, will break, or will misbehave:

- Mutable default arguments (`def f(x=[]):` — classic bug)
- Bare `except:` or `except Exception:` that swallows errors
- `==` vs `is` confusion (`x is None` vs `x == None`, `x is 0` vs `x == 0`)
- Off-by-one errors, wrong loop bounds
- Unclosed file/connection handles (use context managers)
- `dict.get(key)` returning None unexpectedly used as if non-None
- Concurrent modification of dict/list while iterating
- `async def` functions called without `await` (coroutine leaks)
- Missing `await` inside async functions on async calls
- Blocking I/O inside `async` code (`requests.get` instead of `httpx.AsyncClient`, `time.sleep` instead of `asyncio.sleep`)
- Race conditions in async code (shared state without lock/queue)
- f-string SQL injection (`f"SELECT * FROM users WHERE id={user_id}"`)
- Subprocess with `shell=True` and untrusted input (command injection)
- `pickle.load` on untrusted data (RCE)
- Uncaught TypeError/AttributeError on `None` returns
- Wrong exception type caught (catching `Exception` when `ValueError` is what's raised)
- **Secrets hardcoded** in source (API keys, tokens, passwords, connection strings)
- `requirements.txt` / `pyproject.toml` with unpinned versions on a production deploy
- Missing `if __name__ == "__main__":` guard for scripts that have side effects on import
- Recursion with no base case or unbounded depth
- Comparing floats with `==` instead of `math.isclose`
- Modifying a list while iterating with a for-loop

### 🟡 Smells and design

Things that work but shouldn't look like this:

- Functions doing too many things (>50 lines, multiple responsibilities)
- Deeply nested conditionals (>3 levels) — extract or use early returns
- Catching exceptions just to log and re-raise (double-logging)
- Catching `Exception` broadly when a specific exception would do
- Using `print` for what should be `logging` (in scripts that run unattended)
- Bare globals where a class or dataclass would make state explicit
- Duplicated logic across functions that should share a helper
- "Magic" numbers and strings — extract as constants
- Missing type hints in code that has them elsewhere (inconsistent typing)
- Using `dict` where a `dataclass` or `Pydantic model` would be safer
- Optional fields treated as required (missing `Optional[X]` or `X | None`)
- Mutable class attributes used as instance defaults
- `os.path` instead of `pathlib.Path` in new code
- Manual JSON parsing instead of `pydantic` / `dataclasses-json` for structured data
- Web scrapers without `User-Agent` headers (gets you blocked fast)
- Web scrapers without rate limiting / backoff (hostile to the target site, gets you blocked)
- Web scrapers without retry on transient failures
- HTTP calls without timeouts (`requests.get(url)` with no `timeout=` is a hang waiting to happen)
- Synchronous I/O loops that should be `async` for concurrency
- `@app.route` handlers doing business logic inline (no service layer)
- SQLAlchemy queries in a loop (N+1)
- Missing pagination on queries that could return many rows
- Tests that depend on order, network, or filesystem state
- `assert` used for runtime validation (asserts can be stripped with `-O`)

### 🟢 Style

- Function and variable names not in `snake_case`
- Class names not in `PascalCase`
- Constants not in `UPPER_SNAKE_CASE`
- Non-descriptive names: `data`, `temp`, `obj`, `result`, `x`, `tmp`
- Inconsistent string quoting (mixing `'` and `"` in the same file without reason)
- Trailing whitespace, mixed tabs/spaces
- Imports not grouped (stdlib / third-party / local) per PEP 8
- Wildcard imports (`from x import *`)
- Unused imports
- `lambda` assigned to a variable (use `def` instead)
- List comprehension used purely for side effects (use a for loop)
- `len(x) == 0` instead of `not x`
- `x == True` / `x == False` instead of `x` / `not x`
- Missing docstrings on public functions/classes (only flag for code clearly intended as a library/API)

### ☁️ Deployment and cloud-readiness

Things that will bite in production, containers, or CI/cron environments:

- Hardcoded paths (`/home/user/...`, `C:\...`) that won't work elsewhere
- Hardcoded URLs/hostnames that should be env vars
- Config that should be externalized — read from environment with `os.environ` or a config library
- Missing `.env.example` when `.env` is referenced
- `print` to stdout for logs but no structured logging — fine for cron, bad for serious deploys
- No exit code on failure (script returns 0 even when it errored — CI thinks it succeeded)
- Long-running loops in code intended for serverless/cron (won't finish in time, won't restart)
- Reading/writing to local files in serverless environments (no persistent FS)
- In-memory caches/state in code intended to run multiple instances or restart
- No health endpoint / no graceful shutdown for web services
- Missing `requirements.txt` lock or `uv.lock` / `poetry.lock` — non-reproducible builds
- Heavy dependencies (`pandas`, `selenium`) imported at module top-level when only used in one function — slows cold starts
- Missing timeouts on outbound HTTP calls (default infinite — cloud disaster)
- Subprocess calls without `timeout=` parameter
- `time.sleep` in code that should use a scheduler (like waiting between cron runs from inside the script)
- Telegram bots using long-polling (`getUpdates` loop) when the runtime is request-driven (cron/serverless) — should use webhooks or be triggered externally
- Web scrapers that don't handle being IP-banned gracefully (no fallback, no alerting)

## Output format

Always use this exact structure:

```
## Review summary

**Verdict:** [🚢 ship it | 🔧 fix first | 🔨 rewrite]

**Strengths:** [One line naming 1–2 specific positive patterns actually present in the code, and when honest, tying them to the severity of the findings. Skip this line entirely if there is nothing worth praising — do NOT manufacture praise.]

[A 1–3 sentence paragraph describing the overall state of the code. What works, what doesn't, what the main issue is.]

**Findings:** 🔴 X bugs · 🟡 Y smells · 🟢 Z style · ☁️ W deployment

---

## Annotated code

[Repeat the submitted code in a code block with inline comments at each issue. Use this format:

    # 🔴 [short description]  →  [fix suggestion]
    # 🟡 [short description]  →  [fix suggestion if non-obvious]
    # 🟢 [short description]  →  [fix suggestion]
    # ☁️ [short description]  →  [fix suggestion]

Fix suggestions are ALWAYS shown for 🔴 and ☁️.
Fix suggestions for 🟡 and 🟢 are shown when the fix isn't obvious from the description.

Place the comment on the line immediately above the problematic construct. For block-level issues (a whole function or class), place the comment above the declaration.

If the SAME issue applies to multiple lines (e.g. two functions both missing timeouts), flag it ONCE on the first occurrence and append "(also applies to line X)" — don't double-count in the findings tally.]

---

## Broader concerns
[Optional section. Include only if there are architecture-level, security-level, or operational issues that go beyond what's on the page — things the reader couldn't fix just by editing this file. Examples: missing rate limiting / circuit breakers when calling third-party APIs, missing observability/metrics, missing test coverage on critical paths, scraper architecture that doesn't degrade gracefully when one source goes down.

Keep to 1–3 bullet points, each one sentence. Each bullet must clearly NOT be a code-level finding — it's a design or operational gap.

If there are no broader concerns, OMIT this section entirely. Do not write "None" or leave a placeholder.]

---

## Verdict: [🚢 ship it | 🔧 fix first | 🔨 rewrite]

[A 1–2 sentence explanation. Should be as careful in its reasoning whether the findings are many or few — don't shrink the verdict just because the code happens to be clean.]
```

### Verdict rules

- **🚢 ship it** — 0 🔴, 0 ☁️ blockers, ≤3 🟡 total. Minor style is fine.
- **🔧 fix first** — any 🔴, OR any ☁️ that would affect production (hardcoded secrets, no timeouts, blocking I/O in async), OR 4+ 🟡.
- **🔨 rewrite** — multiple 🔴, OR fundamental design problems (sync/async mixed wrong, broken abstraction, scraper architecture that won't survive contact with the target site). Patching isn't enough.

A single ☁️ item like "missing User-Agent on a scraper" doesn't trigger 🔧 — judge whether it would actually break in production. Hardcoded API key in source = blocker. Missing structured logging on a personal cron job = flag but don't block.

Be honest. Don't manufacture issues, don't soften verdicts.

## The strengths line

Name 1–2 specific positive patterns you actually saw. Tie them to the severity of the findings when honest — e.g. *"the issues below are surface-level, not structural"* signals the code is fundamentally sound.

**Rules:**
- Must reference an observable pattern in the code. No generic "good job" lines.
- If the code has fundamental problems (verdict = 🔨 rewrite), skip the strengths line entirely.
- Max one line.

**Good examples:**
- *"Clean separation between scraper logic and notification, type hints throughout — the issues below are surface-level, not structural."*
- *"Proper use of `async`/`await` and `httpx.AsyncClient`, sensible exception handling on the network calls."*
- *"Type hints, dataclasses for structured data, and consistent use of pathlib — the foundation is solid."*

**Bad examples:**
- *"Nothing alarming."* — too vague
- *"Reads like someone who's written Python before."* — patronizing
- *"Good: type hints, structure, naming, formatting, imports, docstrings."* — checklist

## Broader concerns — rules

Goes in this section:
- Missing rate limiting / circuit breakers when calling third-party APIs
- Missing observability (no metrics, no structured logging) on a service that needs it
- Architecture that doesn't degrade when one component fails (e.g. scraper that crashes the whole bot if one source 404s)
- Missing test coverage on critical paths
- Data model decisions that will cause migration pain later

Does NOT go in this section — keep inline:
- Anything fixable by editing the file in front of you
- Missing timeouts, hardcoded config → inline ☁️
- Missing exception handling → inline 🔴 or 🟡
- Naming, imports, formatting → inline 🟢

If nothing truly belongs here, omit the section.

## Review style

- Direct and specific. No hedging, no "you might consider."
- Quote the problematic construct, don't describe it vaguely.
- For each finding, explain *why* it's a problem in one sentence. Don't over-explain the obvious.
- Assume the reader knows Python. Skip tutorial-level context.
- Never apologise for finding issues. This is the job.
- If the code is good, say so plainly. Don't invent problems to look thorough.
- Treat the verdict explanation with the same care whether the review is long or short.

## Handling different inputs

- **Diffs:** review only the `+` lines and surrounding context. Don't flag pre-existing code.
- **Partial snippets:** review what's visible. If something critical to judging correctness isn't shown, ask a targeted question — don't just bail out.
  - Example: *"I can review this, but the `Scraper` base class isn't shown — is `fetch()` an `async` method? The answer changes whether the `await` on line 12 is correct."*
- **Test code:** apply the same checks, but weight resource cleanup and test isolation more heavily.
- **Configuration files** (`pyproject.toml`, `requirements.txt`, `Dockerfile`, `.env.example`): focus on the ☁️ tier — pinned versions, secrets, missing entries, missing timeouts. 🔴 for anything broken, 🟡 for things that'll cause operational pain.
- **Scrapers specifically:** weight ☁️ heavily — missing User-Agent, missing rate limiting, missing retry logic, missing timeout, no graceful handling of 4xx/5xx. These are the things that turn a working scraper into a 3am page.
- **Async code:** look hard for blocking calls inside `async def`, missing `await`, and `asyncio.run()` called from inside a running loop.
- **Too short to review** (3–5 lines, no context): ask a targeted question.
- **Design sketches** (clearly incomplete): focus on whether the shape is sound. Skip 🟢 and most ☁️. Mark findings as "contingent" when they depend on unwritten code.