# CV Project Deep-Dive Guide

Interviewers spend a large share of a client technical round on "tell me about a project you've done". It's where they test whether the CV is real, how deep the user's understanding goes, and whether they made the decisions or just executed tickets. The user should be able to talk about each chosen project for 15 minutes without hesitation.

## Integrity first

Use **only** what the CV states. CVs are terse, so most deep-dive content will require details the CV doesn't give. Handle this explicitly:

- Write the narrative using CV facts.
- Where a detail is needed but unknown, insert `⟦CONFIRM: …⟧` with a specific question (e.g. `⟦CONFIRM: was the cache Redis or in-process?⟧`).
- Where you suggest a *plausible typical* architecture to help the user structure their thinking, label it clearly: **"Typical pattern; adapt to what you actually built."**
- End each project with a **"Needs your confirmation"** list collecting all placeholders.

Never present a guessed metric, team size, tool or outcome as fact. A guessed "reduced latency by 40%" that the user repeats and can't defend is worse than no number.

## Selecting 3–5 projects

Score each CV project/role on:
- **JD overlap:** how many must-have/important skills it demonstrates (weight ×3)
- **Recency:** last 2 years ×2, 2–4 years ×1, older ×0.5
- **Depth signal:** does the CV suggest ownership, design or scale? (×2)
- **Domain match** with the client (×1)

Pick the top 3–5. Prefer variety: if two projects demonstrate the same skills, choose the stronger one and use a different project to cover other JD requirements. State in one line why each was chosen.

## Per-project structure

```
### Project: <Name> (<Company/context>, <dates>)
**Why this project:** JD requirements it demonstrates

#### 1. Two-minute introduction (~250–300 words, spoken style)
Context and problem → your role → what you built → key technical choices → outcome → what you learned.
Write it so the user can read it aloud as-is.

#### 2. Technical architecture
- Components and how they interact
- Diagram (ASCII or Mermaid)
- Data flow for the main use case

#### 3. Technology stack explanation
| Layer | Technology | Why it fits / what it did |
For each technology, a one-line "why this and not X" the user can defend.

#### 4. Implementation details
Key modules, patterns, APIs, data models, interesting code paths. Short code sketch if useful.

#### 5. Challenges and solutions
2–4 challenges in the STAR-T shape: Situation → Task → Action (technical detail) → Result → Trade-off/lesson.

#### 6. Important technical decisions
| Decision | Options considered | Chosen | Reason | What you'd do differently now |

#### 7. Likely interviewer questions (6–10)
With brief answer points.

#### 8. Advanced follow-up questions (4–6)
The questions a sharp interviewer asks to test depth: scaling 10×, failure modes, security, testing strategy, cost, observability. With answer points.

#### Needs your confirmation
- ⟦…⟧
```

## Diagram conventions

Prefer Mermaid when the output renders Markdown; otherwise use ASCII. Keep it to the main components (≤ 10 boxes).

```mermaid
flowchart LR
  Client --> APIGW[API Gateway]
  APIGW --> Svc[Order Service]
  Svc --> DB[(PostgreSQL)]
  Svc --> Q[[Message Queue]]
  Q --> Worker[Notification Worker]
```

## Probing questions interviewers commonly use on projects

Prepare answers to these for every project:
- What exactly was *your* part versus the team's?
- Why this database / framework / cloud service?
- What was the hardest bug and how did you find it?
- How did you test it? How did it get deployed?
- What happened when it failed in production?
- How would it handle 10× the load?
- What would you change if you rebuilt it today?
- How did you measure success?
