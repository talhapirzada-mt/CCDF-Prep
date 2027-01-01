# Preparation Roadmap Guide

The roadmap turns the gap analysis into a study plan. Include only categories and topics the JD, company domain, interviewer or CV projects make relevant. A roadmap for a React frontend role should not contain Kubernetes networking.

## Categories (use only those that apply)

1. **Programming fundamentals:** language core semantics, data structures, algorithms, complexity, memory model, concurrency primitives in the JD's languages
2. **Core technical concepts:** HTTP, REST, databases (SQL/NoSQL), indexing, transactions, caching, OOP/functional design, testing
3. **Frameworks and libraries:** the specific frameworks in the JD, at the versions in use where known
4. **Advanced concepts:** async/event loops, distributed systems basics, consistency models, internals of key frameworks
5. **System design and architecture:** see `system-design-guide.md`
6. **Practical implementation:** project structure, coding patterns, API design, error handling, debugging, code review
7. **Production deployment:** CI/CD, containers, orchestration, cloud services, IaC, environments, release strategies
8. **Performance, scalability and optimisation:** profiling, query optimisation, caching strategies, horizontal scaling, load testing
9. **Security and best practices:** OWASP Top 10, authN/authZ (OAuth2, JWT), secrets management, input validation, compliance relevant to the domain
10. **Domain-specific concepts:** e.g. payments (idempotency, reconciliation, PCI-DSS), healthcare (HL7/FHIR, HIPAA), ML (model serving, drift, evaluation), e-commerce (inventory consistency, checkout flows)

## Depth scale

State the expected depth for each topic with one of these levels, so the user knows when to stop studying.

| Level | Name | Can the user… |
|---|---|---|
| D1 | Awareness | Explain what it is and when it's used |
| D2 | Working | Use it correctly, explain common options, write typical code from memory |
| D3 | Proficient | Debug it, explain internals that matter, compare alternatives, discuss trade-offs |
| D4 | Expert | Design with it at scale, explain failure modes and edge cases, justify decisions under pushback |

### Depth by seniority (defaults; adjust to JD)

| Seniority | Must-haves | Important | Nice-to-have |
|---|---|---|---|
| Junior (0–2 yrs) | D2–D3 | D2 | D1 |
| Mid (2–5 yrs) | D3 | D2–D3 | D1–D2 |
| Senior (5–8 yrs) | D3–D4 | D3 | D2 |
| Lead / Architect (8+ yrs) | D4 | D3 | D2, plus design-level reasoning across all |

## Topic entry format

For every topic:

```
#### <Topic> | Priority: Critical/High/Medium/Low | Target depth: D3
- **What to study:** one or two sentences
- **Important subtopics:**
  - …
  - …
- **Expected depth:** what "done" looks like in concrete terms
  (e.g. "Explain how a B-tree index speeds up range queries and when a composite index's column order matters")
- **Why it matters for this role:** link to JD line, company product, interviewer focus or CV project
- **Your current level:** Strong/Moderate/Weak/Missing (from gap analysis)
- **Suggested resources:** official docs first; only name resources you are confident exist
```

Order topics within the roadmap by priority (Critical → Low), grouped by category. Mark the top 5 Critical/High items as "Study first".

## Time-boxed plan (when an interview date is known)

Allocate effort roughly as:
- ~50% Critical topics
- ~25% High topics + project deep-dive rehearsal
- ~15% mock interview practice
- ~10% Medium topics and company research review
- Low topics: only if time remains

Example for 3 days:

| Day | Focus | Output |
|---|---|---|
| Day 1 | Critical gaps (topics 1–3) | Notes plus can answer the related Fundamentals/Intermediate questions |
| Day 2 | Critical/High (topics 4–6), project deep dives aloud | 2-minute intros rehearsed for each project |
| Day 3 | Mock interview, scenario questions, revision sheet | Mock score ≥ 7/10 average; questions for interviewer ready |
| Interview morning | Revision sheet only | No new topics |

If no date is known, give the roadmap without a calendar and offer to schedule it once the date is known.
