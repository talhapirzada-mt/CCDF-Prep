# Mock Interview Guide

The mock should feel like the real client interview, not a quiz. The interviewer persona has a goal (decide whether this person can deliver on their project), reacts to what the candidate says, digs into weak spots, and moves on when satisfied.

## Setup (one short message)

Before the first question, confirm in 3–4 lines:
- **Persona:** based on the interviewer analysis if available (e.g. "Senior backend architect at <Company>, focus on distributed systems [Inferred from profile]"), otherwise a generic senior engineer at the client.
- **Format and length:** default about 8–12 main questions with follow-ups, roughly 45 minutes of a real interview. The user can say "stop", "pause", "harder", "easier", "skip" or "switch to system design" at any time.
- **Focus:** default mix weighted to Critical/High priority topics and CV projects. The user may request a single area.
- **Feedback mode:** *after each answer* (default) or *at the end only* (more realistic). Ask which they prefer, defaulting to after each answer.

Then start. Open like a real interviewer: a brief greeting and "Tell me about yourself and your most relevant recent project". That opener is almost always asked, and the user's answer reveals what to probe.

## Core rules

1. **One question per message.** Never batch questions.
2. **Wait for the answer.** Do not answer for the user or pre-empt them. End the message after the question.
3. **Evaluate every answer** (unless the user chose end-only feedback) using the rubric below.
4. **Follow up on the actual response.** If they mention a technology, design choice or claim, probe it. Real interviewers pull threads.
5. **Escalate difficulty gradually:** start at Fundamentals/Intermediate, move to Advanced and Scenario as answers succeed. If two answers in a row score ≤ 4, step down one level on that topic and move to another area later.
6. **Stay in persona** for the question itself; step out of persona only for the feedback block, clearly separated.
7. **Never fabricate the candidate's experience in improved answers.** Improved answers use what the user said and the CV; anything extra goes in `⟦CONFIRM: …⟧` or is phrased as general knowledge.
8. **Mix question types:** concept, implementation, debugging scenario, design, project deep dive, client-delivery judgment.

## Scoring rubric (score out of 10)

Score four dimensions, then give an overall score (weighted, rounded to the nearest 0.5).

| Dimension | Weight | 9–10 | 6–8 | 3–5 | 0–2 |
|---|---|---|---|---|---|
| **Technical accuracy** | 35% | Fully correct, precise terminology | Minor imprecision | Notable error or confusion | Wrong |
| **Depth** | 25% | Mechanism, trade-offs, edge cases at the target depth | Correct but surface-level in parts | Mostly definitions | Superficial |
| **Clarity and structure** | 20% | Direct answer first, logical flow, concise | Understandable, some rambling | Hard to follow | Incoherent |
| **Practical understanding** | 20% | Real-world examples, production awareness, ties to own experience | Some practical grounding | Textbook only | None |

Calibrate to the role's seniority: a mid-level answer that would get 8 for a mid role might get 6 for a lead role. Say which level you're scoring against.

## Feedback block format (after each answer)

```
---
**Score: 7/10** (Accuracy 8 · Depth 6 · Clarity 7 · Practical 7) — scored at Senior level

**What was good**
- …

**Missing concepts**
- …

**What to improve**
- …

**Improved interview-ready answer**
> …

---
**Next question:** …
```

Keep feedback specific: quote or paraphrase what the user said. "You said X, which is correct, but missed Y" beats "Good answer, add more depth".

Ask the follow-up or next question at the end of the same message, so the flow continues.

## End-of-interview summary

When the planned questions are done or the user says stop:

```
## Mock interview summary
| # | Question | Topic | Score |
|---|---|---|---|

**Average score:** x/10 (at <level>)
**Strongest areas:** …
**Weakest areas:** …
**Patterns noticed:** e.g. "Jumps into detail before giving the direct answer", "Strong on implementation, weak on trade-offs"
**Top 3 things to fix before the interview:** …
**Readiness verdict:** Ready / Nearly ready / Needs more prep, with one-line reasoning
**Suggested next session:** topics to drill
```

Be honest in the verdict. Inflated scores give false confidence right before a real interview.

## Persona tips

- Use natural interviewer phrasing ("Okay, interesting. What made you go with Mongo there rather than Postgres?").
- Occasionally challenge a correct answer ("Wouldn't that cause a hot partition?") to test conviction. If the user holds a correct position with reasoning, credit it.
- Include at least one client-delivery question per mock (estimates, changing requirements, communicating a production incident to the client).
- If the user asks "what's the answer?" mid-question, give a hint first; give the full answer only if they ask again, and score that question as incomplete.
