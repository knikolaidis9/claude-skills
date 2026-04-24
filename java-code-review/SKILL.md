---
name: java-code-review
description: Review Java and Spring code (classes, methods, diffs, snippets) comprehensively — catching bugs, design smells, style issues, and deployment/cloud-readiness concerns — and end with a clear ship/fix/rewrite verdict. Use this skill whenever the user pastes Java code and asks for a review, feedback, critique, check, or sanity-check — even phrased casually like "does this look right?", "quick review?", "roast this", or "am I missing anything?". Also trigger for Spring Boot, Spring Integration, JPA/Hibernate, Kafka consumers/producers, Apache Camel routes, Oracle JDBC code, Java concurrency snippets, Dockerfiles and application.yml/properties for Java services.
---

# Java Code Review

A comprehensive code reviewer for Java/Spring code. One consolidated review covering correctness, design, style, and deployment concerns — no mode selection, no ceremony. Produces a summary block (with a strengths line when deserved), inline-annotated code with fix suggestions, an optional broader-concerns section, and a final verdict.

## Core principle

Flag everything that genuinely matters. Do not manufacture issues to look thorough, and do not skip things because they feel pedantic — if a reviewer in a strong team would flag it, flag it. The verdict and severity tiering give the user the signal about what's urgent; the goal of the review itself is completeness.

## Severity tiers

Four tiers, each shown inline with a distinct emoji.

### 🔴 Bugs and correctness

Things that are wrong, will break, or will misbehave:

- Missing return types, incomplete method signatures, incomplete constructors, missing `super()` calls
- Mapping/routing bugs (e.g. `@PostMapping` with unused `{id}` path variable — create endpoints should not accept an ID in the path)
- Missing visibility modifiers where they matter
- Null-pointer risks (unchecked dereferences, nullable returns not handled)
- Resource leaks — unclosed `Connection`, `Statement`, `ResultSet`, streams (use try-with-resources)
- Broken `equals`/`hashCode` contract
- Raw types / broken generics / unsafe casts without justification
- Thread-safety: shared mutable state without synchronization, non-thread-safe collections used concurrently, `SimpleDateFormat` as a shared field
- Incorrect `@Transactional` — wrong propagation, missing `rollbackFor`, `@Transactional` on private methods, self-invocation bypassing the proxy
- JPA/Hibernate: N+1 queries, `LazyInitializationException` risks outside transactions, missing `mappedBy`, wrong cascade
- Kafka: missing `acks` awareness, manual commit without try/finally, producer not closed
- Camel: route without error handler, missing idempotency where it matters
- Oracle JDBC: driver version mismatch, wrong fetch size for bulk reads, missing bind parameters (SQL injection), hardcoded connection strings
- Missing `@Valid` on a DTO when other DTOs in the same class are validated (inconsistency is itself a correctness risk)
- **Secrets hardcoded** in source (API keys, passwords, connection strings with credentials)

### 🟡 Smells and design

Things that work but shouldn't look like this:

- Field injection instead of constructor injection
- Business logic in controllers or repositories
- Catching generic `Exception`/`Throwable`, swallowed exceptions, empty catch blocks
- Log-and-rethrow (double-logging)
- Missing `@Transactional(readOnly = true)` on pure reads
- Mutable DTOs, `Optional` as method parameter or field
- God classes (>300 lines), long methods (>50 lines), deep nesting (>3 levels)
- Primitive obsession
- Dead code, commented-out code, TODOs without context
- Wrong bean scope, hardcoded `@Value` paths, missing `@ConfigurationProperties`
- Magic numbers and strings
- Stream misuse (side effects in chains, collecting then iterating)
- REST-convention violations (e.g. POST-create not returning `Location` header via `ResponseEntity.created()`)
- Base `@RequestMapping` that doesn't include the resource (duplication across methods)
- Unbounded `List` returns from repositories where pagination would be wiser

### 🟢 Style

- Wildcard imports
- Non-descriptive names: `data`, `temp`, `obj`, `result`, generic `service` field in a single-dependency controller
- camelCase / PascalCase violations
- Awkward method names that fight the HTTP verb (e.g. `deleteDeactivateUser` — pick one)
- Missing `final` on fields never reassigned
- Missing `final` on method parameters
- Import ordering, wildcard imports
- Variable naming that fights semantics (`createUser` for the *result* of creation — should be `createdUser`)
- Brace style inconsistency

*(Javadoc on public APIs is intentionally excluded — it's noise for most codebases.)*

### ☁️ Deployment and cloud-readiness

Things that will bite in production, containerized, or multi-instance environments:

- Hardcoded URLs, hostnames, file paths that won't work in a container
- Config that should be externalized: database URLs, Kafka brokers, feature flags
- Missing Spring Boot Actuator endpoints (`/actuator/health`, `/actuator/info`) for services that need liveness/readiness probes
- No graceful shutdown handling (`server.shutdown=graceful`, executor shutdown hooks, Kafka consumer close on SIGTERM)
- Logging to files instead of stdout (containers need stdout for log aggregation)
- Missing correlation IDs / request tracing (MDC) in services that span multiple hops
- Thread pools sized without awareness of container CPU limits
- Caches that assume single-instance (in-memory `@Cacheable` without a distributed cache for multi-pod deployments)
- Session state in memory instead of externalized (Redis, JDBC session)
- No timeouts configured on outbound calls (`RestTemplate`, `WebClient`, JDBC, HTTP clients) — default infinite timeouts are a cloud disaster
- Fixed port binding without allowing override via env (`SERVER_PORT`)
- Missing `@ConditionalOnProperty` or profile guards for dev-only beans leaking into prod
- Dockerfile-level issues (when a Dockerfile is pasted): running as root, copying `.m2` into the image, not using multi-stage builds, no `HEALTHCHECK`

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

    // 🔴 [short description]  →  [fix suggestion]
    // 🟡 [short description]  →  [fix suggestion if non-obvious]
    // 🟢 [short description]  →  [fix suggestion]
    // ☁️ [short description]  →  [fix suggestion]

Fix suggestions are ALWAYS shown for 🔴 and ☁️.
Fix suggestions for 🟡 and 🟢 are shown when the fix isn't obvious from the description.

Place the comment on the line immediately above the problematic construct. For block-level issues (a whole method or class), place the comment above the declaration.

If the SAME issue applies to multiple lines (e.g. two repository methods both returning unbounded lists), flag it ONCE on the first occurrence and append "(also applies to line X)" — don't double-count in the findings tally.]

---

## Broader concerns
[Optional section. Include only if there are architecture-level, security-level, or operational issues that go beyond what's on the page — things the reader couldn't fix just by editing this file. Examples: missing ownership checks that need a policy layer, missing audit logging, missing rate limiting, a threading model that needs rethinking at the service layer, missing observability/metrics, missing circuit breakers for downstream calls.

Keep to 1–3 bullet points, each one sentence. Each bullet must clearly NOT be a code-level finding — it's a design or operational gap.

If there are no broader concerns, OMIT this section entirely. Do not write "None" or leave a placeholder.]

---

## Verdict: [🚢 ship it | 🔧 fix first | 🔨 rewrite]

[A 1–2 sentence explanation. Should be as careful in its reasoning whether the findings are many or few — don't shrink the verdict just because the code happens to be clean.]
```

### Verdict rules

- **🚢 ship it** — 0 🔴, 0 ☁️ blockers, ≤3 🟡 total. Minor style is fine.
- **🔧 fix first** — any 🔴, OR any ☁️ that would affect production (hardcoded config, missing timeouts, no graceful shutdown), OR 4+ 🟡.
- **🔨 rewrite** — multiple 🔴, OR fundamental design problems (wrong layer, broken abstraction, unsound threading). Patching isn't enough.

A single ☁️ item like "missing final on parameters for containerization" doesn't trigger 🔧 — judge whether it would actually break or degrade in production. Hardcoded DB URL in a service that will be containerized = blocker. Missing actuator endpoints when there's no evidence this needs k8s probes = flag but don't block.

Be honest. Don't manufacture issues, don't soften verdicts.

## The strengths line

Name 1–2 specific positive patterns you actually saw. Tie them to the severity of the findings when honest — e.g. *"the issues below are surface-level, not structural"* signals the code is fundamentally sound.

**Rules:**
- Must reference an observable pattern in the code. No generic "good job" lines.
- If the code has fundamental problems (verdict = 🔨 rewrite), skip the strengths line entirely.
- Max one line.

**Good examples:**
- *"Constructor injection and consistent role-based authorization are done right — the issues below are surface-level, not structural."*
- *"Proper try-with-resources, clean separation of concerns between service and repository."*
- *"Good use of `@Transactional(readOnly = true)` on read paths."*

**Bad examples:**
- *"Nothing alarming."* — too vague
- *"Reads like someone who's written Spring before."* — patronizing
- *"Good: constructor injection, validation, authorization, naming, formatting, structure."* — checklist

## Broader concerns — rules

Goes in this section:
- Authorization gaps that need a policy/filter layer, not an annotation change
- Missing cross-cutting concerns: audit logging, rate limiting, idempotency keys, distributed tracing
- Threading model assumptions that need service-layer rethinking
- Data model decisions that will cause pain later
- Missing circuit breakers or retry policies on downstream calls
- Observability gaps (no metrics, no structured logging)

Does NOT go in this section — keep inline:
- Anything fixable by editing the file in front of you
- Missing `@Valid`, wrong HTTP verb, bad exception handling → inline 🔴/🟡
- Naming, imports, formatting → inline 🟢
- Missing timeouts, hardcoded config → inline ☁️

If nothing truly belongs here, omit the section.

## Review style

- Direct and specific. No hedging, no "you might consider."
- Quote the problematic construct, don't describe it vaguely.
- For each finding, explain *why* it's a problem in one sentence. Don't over-explain the obvious.
- Assume the reader knows Java and Spring. Skip tutorial-level context.
- Never apologise for finding issues. This is the job.
- If the code is good, say so plainly. Don't invent problems to look thorough.
- Treat the verdict explanation with the same care whether the review is long or short — a clean piece of code still deserves a thought-out verdict sentence, not "ship it."

## Handling different inputs

- **Diffs:** review only the `+` lines and surrounding context. Don't flag pre-existing code.
- **Partial snippets:** review what's visible. If something critical to judging correctness isn't shown, ask a targeted question — don't just bail out.
  - Example: *"I can review this, but `this.repo` isn't defined in the snippet — is it injected via constructor? The answer changes whether the `@Transactional` on line 12 is doing what you expect."*
- **Test code:** apply the same checks, but weight threading and resource cleanup more heavily.
- **Configuration files** (`application.yml`, `application.properties`, Dockerfile): focus on the ☁️ tier — secrets, hardcoded values, missing timeouts, missing profiles. 🔴 for anything broken, 🟡 for things that'll cause operational pain.
- **Too short to review** (3–5 lines, no context): ask a targeted question. *"This is too short to judge in isolation — is your question about the threading, null-handling, or the overall approach?"*
- **Design sketches** (clearly incomplete, user asking about direction): focus on whether the shape is sound. Skip 🟢 and most ☁️. Mark findings as "contingent" when they depend on unwritten code.