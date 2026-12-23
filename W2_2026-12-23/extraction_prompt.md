# Support Ticket Extraction Prompt (For Claude.ai – 5 Responses)

Copy and paste this prompt into **Claude.ai** to generate all 5 JSON extraction responses in one turn.

```xml
<instructions>
Extract structured fields from each of the 5 support tickets below.
Return a JSON array of 5 objects, each strictly matching this schema:

{
  "category": "billing" | "shipping" | "warranty" | "account_access" | "technical",
  "priority": "low" | "medium" | "high" | "urgent",
  "customer": {
    "name": string,
    "email": string,
    "order_id": string | null
  },
  "summary": string (5-200 chars, concise one-sentence summary)
}

Rules:
- Output ONLY valid JSON (a JSON array of 5 objects). No markdown fences, no commentary.
- Use null for order_id if no order ID is mentioned.
</instructions>

<tickets>
1. From: Maya Lin (maya.lin@example.com) — "My Express Two-Day order ORD-88412 was supposed to arrive Monday but tracking hasn't moved in 3 days. Please refund the shipping fee."
2. From: Carlos Mendez (c.mendez@example.com) — "Someone logged into my account from an unknown IP and changed my password! I'm locked out right now—please freeze my account immediately."
3. From: Priya Nair (priya.nair@example.com) — "I returned my unopened headphones (ORD-77109) 10 days ago and see two identical charges on my credit card instead of a refund."
4. From: Liam O'Connor (liam.oc@example.com) — "The NovaTech SmartHub (ORD-90211) stopped powering on after 2 months—no drops or spills. Can I get a warranty replacement?"
5. From: Hannah Kim (hkim@example.com) — "Quick question: does your desktop app have a dark mode toggle in settings? No rush."
</tickets>
```
