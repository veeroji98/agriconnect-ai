# Interview questions • distributed systems

## 09 • Where would Kafka help?

Send committed order events to independent notifications and analytics. Keep stock allocation synchronous with the authoritative write. The older service stack has a broker. The member checkout does not require a Kafka acknowledgement.

## 10 • What does exactly once mean here?

Define the effect, such as one recorded refund for one accepted request. Combine unique durable IDs, an inbox and a transaction. A broker cannot by itself prevent a second external bank operation after a network timeout.

## 11 • How would you model a saga?

Reserve with expiry, obtain authorization, confirm seller acceptance, capture under the approved policy and fulfill. Compensate with release, void or refund depending on the last confirmed step. Track uncertain states for reconciliation. This is proposed live behavior.

## 12 • When would you prefer orchestration?

Choose an explicit workflow when several parties need timeouts, compensation and operator visibility. Use independent consumers for projections that need no business coordination. Version persisted workflow definitions for in-flight orders.

## 13 • Where would Redis fit?

Cache nonauthoritative catalogue data or support shared expiring sessions with revocation. Use bounded TTLs and versioned invalidation. Never approve a final reservation from a stale cache. Preserve a safe degraded path when Redis fails.

## 14 • What happens during a network partition?

Allow dated catalogue reads when safe. Reject a reservation if authoritative stock cannot be checked. Show pending when provider status is uncertain. The consistency choice applies to the operation and failure mode.

## 15 • How do you handle hot keys?

Measure conflicts by lot. Rate-limit repeated submissions, serialize the most contended keys or allocate explicit stock buckets with bounded quotas. Rebalancing quotas and ordering multi-lot carts introduce coordination costs.

## 16 • How would you shard?

Start with indexes and retention. If needed, assign inventory authority by lot or seller and maintain buyer projections asynchronously. Cross-shard checkout needs expiring holds and compensation or explicit partial-order semantics.

---

[Contents](README.md) · [Next chapter](32-interview-questions-security-and-ai.md)
