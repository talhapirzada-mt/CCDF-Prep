# Research Guide: Company and Interviewer

The goal of research is not a company encyclopaedia. It is to answer: **what will this client care about, technically, and how does the user's background connect to it?**

## Evidence labels (use everywhere)

| Label | Meaning | Example |
|---|---|---|
| `[Verified]` | Read in a source this session. Cite the URL. | "Offers a B2B payments API for SMEs [Verified: acme.com/products]" |
| `[Inferred]` | Reasonable deduction from verified facts. Give the reasoning. | "Likely uses event-driven processing [Inferred: JD lists Kafka; product is real-time payments]" |
| `[Unknown]` | Not found. Say what would resolve it. | "Team size [Unknown: ask the interviewer]" |

Never upgrade an inference to a fact in later sections. If the report says "the company uses Kubernetes", that must be `[Verified]`.

## Company research checklist

Work through these in roughly this order, stopping when you have enough:

1. **Website home and product pages.** What the company sells, to whom, core product lines.
2. **About / company page.** Size, founding year, locations, funding stage or listed status.
3. **Careers page and other open roles.** Other JDs reveal the stack and team structure far more reliably than marketing pages.
4. **Engineering blog, GitHub org, tech talks.** The best source for stack, architecture and engineering culture.
5. **Documentation / developer portal** (if they have an API product). Shows API style (REST/GraphQL/gRPC), auth model, SDK languages.
6. **Recent news** (last 12 months). Funding, launches, acquisitions, layoffs, outages, regulatory events. These make good "questions to ask the interviewer".
7. **Company LinkedIn page** (if provided). Usually blocked to fetching; use only if the user pastes content or it opens.
8. **Industry and domain.** Identify the domain (fintech, healthtech, e-commerce, logistics, adtech…) and its typical technical concerns, such as compliance (PCI-DSS, HIPAA, GDPR), latency, data volume and reliability.

### Client vs. end-client

If the user works for a services company or agency (the "client interview" is with the agency's customer), the company being researched is **the end client**, not the user's employer. If the JD is from the user's employer on behalf of an unnamed client, say the client is `[Unknown]` and infer the domain from the JD only.

### Tech stack signals

Collect from: the JD itself, other job postings, engineering blog posts, GitHub repos, developer docs, and public talks. Record each technology with its source. Treat a technology as `[Verified]` only if the company itself states it; third-party stack aggregators are `[Inferred]` at best and often outdated.

### Output: Company analysis block

```
### Company snapshot
- What they do: … [Verified: URL]
- Customers / market: …
- Size and stage: …
- Domain and its technical concerns: …

### Technology stack
| Technology | Evidence | Label |
|---|---|---|

### Recent developments worth knowing
- …

### What this means for the interview
- 3–5 bullets linking company facts to likely interview focus
```

## Interviewer research

Only analyse what is provided or publicly reachable. Sources, in order of reliability:

1. Text the user pasted (LinkedIn profile, bio)
2. The interviewer's public talks, blog posts, GitHub, papers, conference bios
3. The LinkedIn URL, if it can be fetched (it usually can't; say so if not)

**Do not** search for personal information beyond professional background. Stay with career history, technical specialisation, and public professional output. Do not speculate about personality, age or personal life.

### Analyse

- **Career path:** roles, companies, years. Where did they spend most time?
- **Technical specialisation:** backend, data, ML, infra, frontend, security, QA, management?
- **Current role:** hands-on IC, tech lead, architect, engineering manager, or non-technical (recruiter, delivery manager)? This strongly predicts question style:
  - *Hands-on engineer* → implementation detail, code, debugging
  - *Architect / tech lead* → design trade-offs, scalability, decision rationale
  - *Engineering manager* → ownership, delivery, collaboration, incident handling, plus some technical depth
  - *Non-technical / delivery* → communication, client handling, project experience narrative
- **Overlap with the user:** shared technologies, domains or past employers that make good rapport points

### Output: Interviewer analysis block

```
### Interviewer: <Name>, <Designation>
- Source(s) used: …
- Background: … [Verified/Inferred]
- Specialisation: …
- Likely interview focus: … [Inferred: reasoning]
- Overlap with your experience: …
- What we could not determine: …
```

If no interviewer information is provided, write one line: "No interviewer details provided; interviewer-specific preparation skipped." Move on.

## When fetching fails

- Say which URL failed and why (blocked, 404, timeout).
- Try one sensible alternative (e.g. the company's /about or /careers page, a web search for the company name and "engineering blog").
- If still blocked, continue with what you have and ask the user to paste the content if it matters.
- Never fill the gap from memory as if it were fresh research. Prior knowledge can be used only if labelled `[Inferred: general knowledge, may be outdated]`.
