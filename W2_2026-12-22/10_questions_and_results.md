# Day 11 Lab – Grounded Q&A 10-Question Results Table

**Date:** 2026-12-22 (W2 Day 2)  
**Documents Attached in Claude.ai:**
1. `doc1_refund_policy.txt`
2. `doc2_shipping_sla.txt`
3. `doc3_warranty_terms.txt`
4. `doc4_support_escalation.txt`
5. `doc5_api_rate_limits.txt`


| # | Question | Answer | Citations |
| :-: | :--- | :--- | :--- |
| 1 | What is the return window and restocking fee for opened electronics? | Opened electronics can be returned within 14 calendar days of delivery, subject to a 10% restocking fee unless the item arrived defective. | [Refund & Return Policy \| Section 1.1] "within 14 calendar days of delivery, subject to a 10% restocking fee unless the item arrived defective" |
| 2 | How long does it take for an approved refund to appear on a customer's card statement after warehouse inspection? | The refund is initiated within 2 business days after the item passes warehouse inspection. Funds then typically appear on the statement within 5 to 7 business days, depending on the card issuer. | [Refund & Return Policy \| Section 1.3] "initiated within 2 business days after the returned item passes warehouse inspection"; [Refund & Return Policy \| Section 1.3] "within 5 to 7 business days depending on the card issuer" |
| 3 | What is the cutoff time and cost for Express Two-Day shipping? | Orders must be placed before 2:00 PM EST, and the cost is a $14.99 flat rate. | [Shipping & Delivery SLA \| Section 2.1] "2 business days ($14.99 flat rate) for orders placed before 2:00 PM EST" |
| 4 | Which countries do we ship to internationally, and who pays customs duties? | We ship to Canada, the United Kingdom, and Germany. The recipient is responsible for customs duties and import taxes. | [Shipping & Delivery SLA \| Section 2.3] "ship to Canada, the United Kingdom, and Germany"; [Shipping & Delivery SLA \| Section 2.3] "Customs duties and import taxes are the responsibility of the recipient" |
| 5 | Does the 12-month hardware warranty cover liquid spills or battery degradation? | No. The 12-month limited warranty excludes both liquid spills and normal battery capacity degradation over time. | [Hardware Warranty Terms \| Section 3.1] "12-month limited warranty"; [Hardware Warranty Terms \| Section 3.2] "does not cover accidental drops, liquid spills, unauthorized third-party repairs, or normal battery capacity degradation" |
| 6 | Can a Tier 1 agent approve a shipping fee refund on a delayed Express Two-Day package without a supervisor? | Yes. Tier 1 agents may approve shipping fee refunds under Section 2.2 without supervisor sign-off. Section 2.2 applies when the package is delayed by more than 1 business day due to carrier fault and the customer requests the refund. | [Support Escalation Playbook \| Section 4.1] "approve shipping fee refunds under Section 2.2 without supervisor sign-off"; [Shipping & Delivery SLA \| Section 2.2] "delayed by more than 1 business day due to carrier fault"; [Shipping & Delivery SLA \| Section 2.2] "full refund of the shipping fee upon request" |
| 7 | What is the rate limit per client on the Order-Status API, and how long should callers cache responses during peak traffic? | The limit is 120 requests per minute per API client. Callers should cache responses for up to 60 seconds during peak traffic. | [Order-Status API & Rate Limits \| Section 5.2] "120 requests per minute per API client"; [Order-Status API & Rate Limits \| Section 5.3] "cache responses for up to 60 seconds during peak traffic" |
| 8 | Do we offer a 24-month extended warranty plan for an extra fee? | not found in the documents | `None` |
| 9 | What is our weekend phone support number for VIP customers? | not found in the documents | `None` |
| 10 | Does the Order-Status API support GraphQL queries or webhooks? | not found in the documents | `None` |
