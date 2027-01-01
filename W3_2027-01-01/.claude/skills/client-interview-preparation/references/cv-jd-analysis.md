# CV vs JD Analysis Guide

The analysis tells the user, honestly, where they stand. It drives everything else: the roadmap prioritises gaps, the question bank targets the riskiest areas, and the project deep dives lean on the strengths.

## Step 1: Decompose the JD

Extract every requirement and tag it:

| Tag | Meaning | Signals in JD wording |
|---|---|---|
| **Must-have** | Core to the role; will definitely be tested | "required", "must", "strong experience in", listed first, repeated |
| **Important** | Expected; likely tested | "experience with", "proficient", in main bullet list |
| **Nice-to-have** | Bonus; may come up | "preferred", "plus", "good to have", "familiarity with" |
| **Implied** | Not stated but needed to do the job | e.g. REST APIs implied by "build backend services"; Git implied almost always |

Also extract:
- **Seniority signals:** years required, words like "lead", "own", "mentor", "architect", "design"
- **Responsibilities:** what the person will actually do day to day
- **Soft-skill and client-facing requirements:** communication, stakeholder management, client interaction, agile ceremonies
- **Domain requirements:** industry knowledge, compliance, regulated environments

## Step 2: Find CV evidence

For each JD requirement, search the CV for evidence. Evidence types, from strongest to weakest:

1. **Production project use** with responsibility described (built, designed, owned, scaled)
2. **Professional use** mentioned in a role description
3. **Personal / academic / side project use**
4. **Listed in a skills section only** with no supporting context
5. **Adjacent skill** (e.g. CV has RabbitMQ; JD wants Kafka)
6. **No evidence**

Quote or closely reference the CV text you're relying on so the user can check it.

## Step 3: Rate each skill

| Rating | Criteria |
|---|---|
| **Strong** | Evidence type 1 or 2, recent (within ~3 years), used substantively. User can likely handle advanced questions. |
| **Moderate** | Evidence type 2–3, or type 1 but older/limited. User can handle intermediate questions; advanced needs prep. |
| **Weak** | Evidence type 4–5 only. Fundamentals need revision; expect probing. |
| **Missing** | No evidence. Decide: can it be learned to a basic level before the interview, or should it be framed honestly? |

The rating describes **what the CV shows**, not the user's true ability. Say so once in the report and invite the user to correct ratings: they may know a skill better than their CV reveals.

## Step 4: Priority scoring

For each topic, combine importance and likelihood:

```
Priority score = JD weight × Likelihood of being asked × Gap factor

JD weight:   Must-have 3 · Important 2 · Nice-to-have 1 · Implied 1–2
Likelihood:  High 3 (core to role/company/interviewer) · Medium 2 · Low 1
Gap factor:  Missing 3 · Weak 2.5 · Moderate 2 · Strong 1
```

Map scores to priority labels:

| Score | Priority |
|---|---|
| ≥ 18 | Critical |
| 10–17 | High |
| 5–9 | Medium |
| < 5 | Low |

Use the score as a guide, not a straitjacket. Override with a one-line reason when judgment says otherwise (e.g. a Strong skill that is the interviewer's specialty deserves High priority, because they will push it to the limit).

## Step 5: Output format

### Requirement matrix

| # | JD requirement | Tag | CV evidence | Rating | Priority |
|---|---|---|---|---|---|
| 1 | Python (3+ yrs) | Must-have | "Built ETL pipelines in Python at X (2022–24)" | Strong | High |
| 2 | Kafka | Important | RabbitMQ at Y (adjacent) | Weak | Critical |

### Skill summary

- **Strong:** skill: evidence (one line each)
- **Moderate:** …
- **Weak:** …
- **Missing:** … and for each: *close the gap* (learnable basics before the interview) or *frame it* (honest framing via adjacent experience)

### Relevant projects and experience

Map each relevant CV project/role to the JD requirements it demonstrates.

### Alignment areas (lead with these)

3–6 points where the CV clearly matches what the client needs. These become the user's core talking points.

### Preparation areas (risks)

The gaps most likely to be exposed, ordered by priority score.

### Honest framing for gaps

For Missing or Weak must-haves, give a short, truthful framing the user can adapt, e.g.:

> "I haven't used Kafka in production, but I've built event-driven processing with RabbitMQ at Y, including consumer retries and dead-letter queues. I understand Kafka's model is a partitioned log with consumer groups and offset management, and I've been working through ⟦CONFIRM: what you've done to ramp up⟧."

Never suggest wording that implies experience the user lacks.
