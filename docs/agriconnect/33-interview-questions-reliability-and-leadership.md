# Interview questions • reliability and leadership

## 25 • How would you debug a slow checkout?

Separate proxy latency, executor wait, monitor wait, file reads, commit time and downstream calls. Compare a hot lot with independent lots. Capture p99, failures and saturation along with success counts. Reproduce before changing thread counts.

## 26 • How would you make deployment reversible?

Pin source and dependencies, verify a compatible schema, stage before switching, run synthetic role checks and keep a previous route. For database changes expand first, migrate and compare, then contract once the rollback window closes.

## 27 • What does a successful backup prove?

Only what was tested. A stream hash confirms transferred bytes, decrypt verifies key access, SQL import tests logical archives and a full drill checks identity, application semantics and downtime. Record the last recovered transaction.

## 28 • Why did the health check fail after restart?

One observed boot restored Redis and started containers before the report verifier was ready. A later direct report check passed. Bounded readiness retries addressed the ordering issue. Keep crash and out-of-memory checks separate from startup delay.

## 29 • How would you cut cost without hiding risk?

Keep the demo on planned windows and reuse unchanged backup objects. Track storage, monitoring and transfer while compute is stopped. Price a separate production availability target instead of assuming a demo budget will support it.

## 30 • How would you resolve a disagreement over microservices?

Write a decision record with the failure boundary, operational owner and measurable bottleneck. Keep inventory and order placement together until an independent deployment benefit outweighs the transaction complexity.

## 31 • What is your strongest incident story?

Describe the export refusal. The initial generic error hid the step. The fix handled both known PostgreSQL layouts, kept the two default databases distinct and added safe stage reporting. The six-dump diagnostic later passed. The original cause was inferred and full recovery still needs proof.

## 32 • What would you do in the first month?

Trace a real pilot journey, establish a repeatable isolated restore, baseline latency and fix the authoritative write boundary. Pair each change with a negative test and an operator-visible metric. Defer live money until reconciliation works.

---

[Contents](README.md) · [Next chapter](34-revamp-backlog-and-team-workshop.md)
