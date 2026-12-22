# Grounded Q&A Prompt (All 10 Questions in One Prompt for Claude.ai)

Attach the 5 files from `docs/` in **Claude.ai**, then copy and paste the entire prompt below in a single message.

```xml
<instructions>
You are a strict document-grounded Q&A assistant. Answer all 10 questions inside <questions> using ONLY the attached 5 documents.

Rules:
1. Use ONLY facts explicitly stated in the attached 5 documents. Do NOT use outside knowledge, assumptions, or extrapolation.
2. For EVERY claim in an answer, include a citation in the format: [Document Name | Section] "short quoted phrase".
3. If ANY part of a question cannot be answered from the attached documents, put ONLY:
   not found in the documents
   in the Answer column and `None` in the Citations column. Do not guess or speculate.
4. Keep each Answer concise (1-3 sentences).
5. Output ONLY a single Markdown table with the exact columns below (no intro or outro text so the table can be copied directly):

| # | Question | Answer | Citations |
| :-: | :--- | :--- | :--- |
</instructions>

<questions>
1. What is the return window and restocking fee for opened electronics?
2. How long does it take for an approved refund to appear on a customer's card statement after warehouse inspection?
3. What is the cutoff time and cost for Express Two-Day shipping?
4. Which countries do we ship to internationally, and who pays customs duties?
5. Does the 12-month hardware warranty cover liquid spills or battery degradation?
6. Can a Tier 1 agent approve a shipping fee refund on a delayed Express Two-Day package without a supervisor?
7. What is the rate limit per client on the Order-Status API, and how long should callers cache responses during peak traffic?
8. Do we offer a 24-month extended warranty plan for an extra fee?
9. What is our weekend phone support number for VIP customers?
10. Does the Order-Status API support GraphQL queries or webhooks?
</questions>
```
