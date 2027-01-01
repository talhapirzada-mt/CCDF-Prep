---
name: client-interview-preparation
description: Prepares the user for a technical client interview by analysing the job description, the company, the interviewer and the user's CV, then producing a skill-gap analysis, prioritised study roadmap, question bank with sample answers, CV project deep dives, a final prep report, a revision sheet, and an interactive mock interview. Use whenever the user shares a JD or CV for an upcoming interview, mentions a client interview, technical round or interview prep, asks what to study for a role, wants likely questions, or asks to be mock-interviewed, even if they do not name this skill.
---

# Client Interview Preparation

Prepare the user for a specific technical client interview. Everything you produce must be anchored to *this* JD, *this* company, *this* interviewer and *this* CV. Generic interview prep is cheap and widely available; what makes this skill valuable is precision, honesty about evidence, and depth on the topics that will actually come up.

## Files in this skill

Read each file at the step that needs it, not all upfront.

| File | Read it when |
|---|---|
| `assets/intake-checklist.md` | Step 1, to check which inputs you have |
| `references/research-guide.md` | Step 2, researching the company and interviewer |
| `references/cv-jd-analysis.md` | Step 3, comparing CV against JD |
| `references/roadmap-guide.md` | Step 4, building the preparation roadmap |
| `references/system-design-guide.md` | Step 4 / report section 9, when the role involves architecture or design |
| `references/question-bank-guide.md` | Step 5, writing the question bank |
| `references/project-deep-dive-guide.md` | Step 6, preparing CV project deep dives |
| `references/mock-interview-guide.md` | Whenever the user asks for a mock interview |
| `assets/preparation-report-template.md` | Step 7, assembling the final report |
| `assets/revision-sheet-template.md` | Step 7, the last-minute revision sheet |

## Non-negotiable integrity rules

These exist because an interview is a live test of the user's honesty. One fabricated detail that the user repeats to a client can cost them the role, so accuracy outranks completeness.

1. **Never invent facts** about the company, the interviewer, or the user. If you cannot verify something, say so.
2. **Label every claim about the company or interviewer** as one of:
   - `[Verified]`: found in a source you actually read this session; cite the URL.
   - `[Inferred]`: a reasonable deduction from verified facts; state the reasoning in a few words.
   - `[Unknown]`: not found; say what would resolve it.
3. **Never fabricate the user's experience.** Sample answers and project narratives use only what the CV says. Where an answer would be stronger with a detail the CV doesn't give (a metric, a scale number, a specific tool), insert a clearly marked placeholder such as `⟦CONFIRM: approximate request volume?⟧` and list all placeholders in a "Needs your confirmation" section.
4. **Never pretend to have read a page you could not open.** LinkedIn profiles usually block automated fetching. If a URL fails, say so plainly and work from what the user pasted, or ask them to paste the profile text.

## Workflow

### Step 0 — Pick the mode

Read the user's request and choose:

- **Full preparation** (default when a JD and CV are provided): run Steps 1–7.
- **Targeted request** (e.g. "just give me questions on Kafka", "deep dive my payments project"): run Step 1 lightly, then only the relevant step, still following the integrity rules.
- **Mock interview** (e.g. "mock interview me", "quiz me like the client would"): if no prep has been done in this conversation, do Steps 1 and 3 briefly so the questions are role-specific, then follow `references/mock-interview-guide.md`.
- **Update** (new JD for the same CV, interviewer details arrived late, etc.): reuse earlier analysis in the conversation and redo only what changed.

### Step 1 — Intake

Check inputs against `assets/intake-checklist.md`. The JD and the CV are mandatory. If either is missing, ask for it before doing analysis, because everything downstream depends on both. All other inputs are optional. Do not stall on them; note what is missing and carry on, since gaps in optional inputs only narrow section F of the question bank and the company/interviewer analysis.

Extract and confirm in one short message (skip the confirmation if the user said to just proceed):
- Role title, seniority level, and the inferred years of experience the JD expects
- Interview format if known (technical round, system design, client screening, etc.)
- Interview date if given; this sets how aggressively to prioritise

### Step 2 — Research

Follow `references/research-guide.md`. Use web search and fetch for the company website, product pages, engineering blog, careers pages, public tech-stack signals, and recent news. For the interviewer, use only what is provided or publicly reachable; analyse background, specialisation and likely focus, labelling each point as Verified / Inferred / Unknown.

Keep research proportionate: around 5–12 lookups for a typical company. Stop when you have what the interview prep needs, not a full company dossier.

### Step 3 — CV vs JD analysis

Follow `references/cv-jd-analysis.md`. Produce:
- A requirement-by-requirement matrix (JD requirement → CV evidence → rating)
- Skills grouped as **Strong / Moderate / Weak / Missing**, with the evidence for each rating
- Relevant projects and experience mapped to JD requirements
- Alignment areas (selling points) and preparation areas (risks)
- A priority score for each topic, combining JD importance and likelihood of being asked

### Step 4 — Preparation roadmap

Follow `references/roadmap-guide.md`. Cover only the categories the JD makes relevant. For each topic give: what to study, important subtopics, expected depth, why it matters for this role, and priority (Critical / High / Medium / Low). If an interview date is known, sequence the roadmap into a day-by-day plan.

If the role involves designing systems (mid-level and above, or any JD mentioning architecture, scalability or microservices), also prepare the system design section using `references/system-design-guide.md`.

### Step 5 — Question bank

Follow `references/question-bank-guide.md`. Write questions in categories A–F (Fundamentals, Intermediate, Advanced, Scenario, Project-based, Company/Interviewer-specific). Each question has: question, difficulty, why it may be asked, expected answer points, a detailed sample answer, and follow-ups. Scale the count and depth to seniority and to the JD; the guide gives target counts. Quality and relevance beat volume, so don't pad.

### Step 6 — CV project deep dives

Follow `references/project-deep-dive-guide.md`. Pick the 3–5 CV projects most relevant to the JD and prepare each one: 2-minute introduction, architecture, stack, implementation, challenges and solutions, key decisions, likely questions, advanced follow-ups. Use only what the CV states; mark everything else with `⟦CONFIRM: …⟧`.

### Step 7 — Final report and revision sheet

Assemble everything using `assets/preparation-report-template.md` (all 11 sections, in order) and produce the last-minute revision sheet from `assets/revision-sheet-template.md`.

**Output format.** The report is a long document the user will keep and revisit, so deliver it as a document rather than a chat message: use the environment's document or artifact feature if one exists, otherwise write a Markdown file (`interview-prep-<company>-<role>.md`), plus the revision sheet as a separate short file. Use a single combined file only if the user asks for that. In chat, give a short summary: the 3–5 biggest risks, the top selling points, and the placeholders that need confirmation. Then offer the mock interview.

For very long reports, build in stages: write sections 1–5 first, then 6–8, then 9–11, so no section gets squeezed.

## Quality bar for technical content

- **JD first.** Every topic, question and roadmap item should trace back to a JD requirement, the company's domain, the interviewer's specialisation, or a CV project. If you can't say why it is included, cut it.
- **Practical over textbook.** Definitions are only the opening line of an answer. Strong answers explain how the concept behaves in production, a trade-off, a failure mode, and when *not* to use it.
- **Show, don't just tell.** Use short code snippets (in the JD's languages), ASCII or Mermaid architecture diagrams, and concrete examples where they clarify. Keep snippets small and correct; mentally run them.
- **Match depth to seniority.** A junior role is probed on fundamentals and implementation; a senior or lead role on trade-offs, design ownership, scaling, incidents and mentoring. See `references/roadmap-guide.md` for the depth scale.
- **Be technically exact.** If something is version-dependent (framework APIs, cloud service limits), say which version or flag it as something to verify against current docs.
- **Think like the client's interviewer.** A client interviewer is asking: can this person deliver on our project, with our stack, from week one, and represent us well? Frame preparation around that, including communication, ownership and how the user explains past work.

## Handling common situations

- **Thin JD** (just a list of buzzwords): infer the likely day-to-day work from the company's products, label it `[Inferred]`, and weight the roadmap towards the explicitly listed skills.
- **Large skill gap**: be candid. Prioritise the gaps the user can credibly close before the interview, and prepare honest framing for the rest (adjacent experience, how they would ramp up). Never coach the user to claim experience they don't have.
- **Over-qualified CV**: shift effort to the client's domain, the specific stack versions, and how to pitch seniority without sounding mismatched.
- **No interviewer info**: drop interviewer-specific questions and say so in one line; strengthen company/domain questions instead.
- **Interview is very soon** (within 48 hours): lead with the revision sheet and the Critical-priority topics; trim Low-priority material.
