# Question Bank Guide

## Contents
1. Categories
2. How many questions
3. Question entry format
4. Writing strong sample answers
5. Worked example
6. Selection rules

## 1. Categories

| Cat | Name | Covers | Source of topics |
|---|---|---|---|
| **A** | Fundamentals | Basic concepts, definitions, core principles | Must-have JD skills |
| **B** | Intermediate | Implementation, practical understanding, framework-specific | Must-have and Important skills |
| **C** | Advanced | Architecture, optimisation, trade-offs, production challenges | Must-haves at senior depth, and the interviewer's specialty |
| **D** | Scenario-based | Real-world problems, debugging, design decisions, problem-solving | Responsibilities in the JD and the company's domain |
| **E** | Project-based | The user's actual CV projects: architecture, decisions, challenges, performance, deployment | CV (see `project-deep-dive-guide.md`) |
| **F** | Company / interviewer-specific | Company products and domain; interviewer expertise **only where evidenced** | Research output |

## 2. How many questions

Default targets for a full preparation. Scale down for thin JDs, scale up only if the user asks.

| Seniority | A | B | C | D | E | F | Total |
|---|---|---|---|---|---|---|---|
| Junior | 8–10 | 8–10 | 3–4 | 4–5 | 4–6 | 3–4 | ~30–40 |
| Mid | 6–8 | 8–10 | 6–8 | 5–6 | 6–8 | 4–5 | ~35–45 |
| Senior / Lead | 4–6 | 6–8 | 8–10 | 6–8 | 8–10 | 4–6 | ~40–50 |

Weight towards Critical and High priority topics: roughly 70% of questions should target them. Every Weak or Missing must-have gets at least one question in A or B, because that's where the user is most exposed.

## 3. Question entry format

```
#### [Cat-#] <Question>
- **Difficulty:** Easy / Medium / Hard / Expert
- **Topic:** <topic> | **Priority:** Critical/High/Medium/Low
- **Why it may be asked:** link to JD line, company, interviewer or CV
- **Expected answer points:**
  1. …
  2. …
  3. …
- **Sample answer:**
  > Interview-ready answer, spoken in first person, 150–350 words for Medium+.
  > Include a code snippet or diagram if it helps.
- **Follow-up questions:**
  - …
  - …
- **Common mistakes:** (optional) what weak candidates say
```

Category E and F answers must use only facts from the CV and from verified research. Use `⟦CONFIRM: …⟧` placeholders where details are missing.

## 4. Writing strong sample answers

A strong technical interview answer usually follows this shape:

1. **Direct answer first** (one or two sentences). Interviewers judge in the first 20 seconds.
2. **How it works:** the mechanism, at the target depth.
3. **Practical angle:** how it shows up in real systems, ideally tied to the user's CV experience or the client's domain.
4. **Trade-off or limitation:** when not to use it, what it costs.
5. **Brief example:** code, numbers or a concrete scenario.

For **scenario/debugging** questions, model a structured approach: clarify → hypothesise → gather evidence (metrics, logs, traces) → isolate → fix → prevent recurrence. Interviewers grade the process as much as the answer.

For **design decision** questions, state the options, the criteria, the choice, and what would change the choice.

Keep code snippets short (≤ 25 lines), idiomatic for the JD's language and version, and correct.

## 5. Worked example

#### [C-3] How would you make a payment-processing API endpoint idempotent?
- **Difficulty:** Hard
- **Topic:** API design / distributed systems | **Priority:** Critical
- **Why it may be asked:** JD mentions "high-reliability payment flows"; company is a payments platform [Verified]. Retries are unavoidable over networks, so double charging is the classic failure.
- **Expected answer points:**
  1. Client sends an idempotency key (e.g. UUID) per logical operation
  2. Server stores key → request hash → response, with a unique constraint
  3. Concurrent duplicates handled atomically (unique insert or lock)
  4. Same key and different payload → reject (409/422)
  5. TTL on stored keys; downstream calls also idempotent
- **Sample answer:**
  > I'd use client-supplied idempotency keys. The client generates a UUID per logical payment and sends it in a header. On the server, before doing any work, I atomically insert the key with a "processing" status into a table with a unique constraint on the key. If the insert succeeds, I process the payment and store the final response against the key. If it fails because the key exists, I return the stored response, or a 409 if it's still processing.
  >
  > The atomic insert matters: a read-then-write check has a race where two retries both see "no key" and both charge. I'd also store a hash of the request body, so a reused key with a different amount gets rejected rather than silently returning the old result.
  >
  > Keys get a TTL, typically 24 hours or more depending on client retry windows, and I'd pass an idempotency key downstream to the payment provider as well, because our own idempotency doesn't help if our call to the provider times out and we retry it.
  >
  > ```sql
  > INSERT INTO idempotency_keys (key, request_hash, status)
  > VALUES ($1, $2, 'processing')
  > ON CONFLICT (key) DO NOTHING
  > RETURNING key;   -- no row returned → duplicate
  > ```
- **Follow-up questions:**
  - What happens if the server crashes after charging but before saving the response?
  - Where would you store keys at very high throughput: Postgres, Redis, or both?
  - How does this interact with an outbox pattern for emitting events?
- **Common mistakes:** check-then-insert without atomicity; ignoring the downstream provider call.

## 6. Selection rules

- **Relevance test:** for every question, the "why it may be asked" line must point to something specific. If it says only "common interview question", drop it or replace it.
- **No duplicates:** don't ask the same concept twice at the same depth. Escalate instead (A → B → C).
- **Interviewer-specific questions need evidence.** "Interviewer spent 6 years on data platforms [Verified], so expect Spark partitioning depth" is fine. "Interviewer probably likes Rust" with no evidence is not.
- **Avoid trivia** (obscure API flags, version history) unless the JD is explicitly about that technology at expert level.
- **Include at least 2 client-facing/behavioural-technical questions** in D for client interviews, e.g. "The client wants a feature in 2 weeks that you estimate at 5. How do you handle it?", because client interviewers test delivery judgment, not just code.
