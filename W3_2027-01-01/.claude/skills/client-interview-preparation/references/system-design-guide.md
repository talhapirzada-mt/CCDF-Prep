# System Design Preparation Guide

Use for roles at mid-level and above, or any JD mentioning architecture, scalability, distributed systems, microservices, cloud design or "end-to-end ownership". For junior roles, a lighter "design a small component" section is usually enough.

## 1. Pick 2–4 design problems relevant to the client

Derive them from the company's actual products and the JD, not from generic lists. Prefer problems the client might genuinely face.

| Company / domain | Example tailored design prompts |
|---|---|
| Payments / fintech | Payment processing with retries and reconciliation; ledger service; fraud-check pipeline |
| E-commerce | Inventory reservation at checkout; product search; order lifecycle with events |
| SaaS B2B | Multi-tenant data isolation; usage-based billing metering; audit logging |
| Data / analytics | Batch + streaming ingestion pipeline; metrics aggregation; data lake with governance |
| ML / AI products | Model serving with A/B testing; feature store; RAG pipeline with evaluation |
| Healthcare | Patient-records API with access control and audit; HL7/FHIR integration hub |
| Logistics | Real-time vehicle tracking; route assignment; notification fan-out |

Label why each was chosen (`[Verified]` product fact or `[Inferred]` domain need).

## 2. The answer framework to rehearse

Teach the user this sequence; interviewers grade the process.

1. **Clarify requirements (3–5 min):** functional requirements, users, key flows, non-functional (latency, availability, consistency, durability, compliance), what's out of scope.
2. **Estimate scale (2–3 min):** users, requests/sec (average and peak), data size and growth, read:write ratio. Back-of-envelope only; show the arithmetic.
3. **API and data model (5 min):** main endpoints or events, core entities, choice of storage with a reason.
4. **High-level design (10 min):** components, data flow, diagram.
5. **Deep dive (10–15 min):** the hardest one or two parts, such as consistency, hot partitions, idempotency, caching, failure handling.
6. **Trade-offs and evolution (5 min):** bottlenecks, what breaks at 10×, monitoring and alerting, security, cost.

## 3. Per-problem output format

```
### Design: <Problem>
**Why relevant:** …
**Clarifying questions to ask:** …
**Assumed requirements:** functional / non-functional
**Capacity estimate:** short arithmetic
**API sketch:** 3–6 endpoints or events
**Data model:** core tables/collections and storage choice with reason
**High-level diagram:** Mermaid or ASCII
**Deep dives:** 2–3 hard parts with options and chosen approach
**Failure modes and mitigations:** table
**Observability:** key metrics, logs, traces, alerts
**Security and compliance:** relevant to domain
**Trade-offs summary:** what was sacrificed and why
**Likely follow-ups:** 4–6
```

## 4. Core concepts checklist (include those relevant to the JD)

- Load balancing (L4 vs L7), horizontal vs vertical scaling, stateless services
- Caching: cache-aside, write-through, TTLs, invalidation, stampede protection
- Databases: SQL vs NoSQL choice criteria, indexing, replication, sharding/partitioning keys, read replicas, connection pooling
- Consistency: strong vs eventual, CAP/PACELC in practical terms, transactions, isolation levels
- Messaging: queues vs logs (e.g. SQS/RabbitMQ vs Kafka), at-least-once delivery, idempotent consumers, ordering, dead-letter queues, outbox pattern
- APIs: REST vs gRPC vs GraphQL, pagination, versioning, rate limiting, idempotency keys
- Resilience: timeouts, retries with backoff and jitter, circuit breakers, bulkheads, graceful degradation
- Microservices vs modular monolith: when each is justified, saga pattern
- Observability: RED/USE metrics, distributed tracing, SLOs and error budgets
- Security: authN/authZ, OAuth2/OIDC, secrets, encryption in transit/at rest, least privilege, multi-tenancy isolation
- Cloud specifics only for the provider(s) named in the JD or verified for the company

## 5. Calibrate by seniority

- **Mid:** solid high-level design, sensible storage choice, can deep-dive one component, aware of basic failure handling.
- **Senior:** drives the conversation, quantifies, handles multiple deep dives, discusses failure modes and operations unprompted.
- **Lead/Architect:** also covers organisational and evolution aspects: team boundaries, migration from the current state, build vs buy, cost, and how to de-risk delivery for the client.
