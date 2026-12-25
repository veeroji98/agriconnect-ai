# Interview questions • Java and data

## 01 • Why Java 21? Is this all Spring Boot?

Early work used Spring Boot. The reviewed member service uses the JDK HttpServer, Nimbus and a bounded executor. Startup and dependency control were useful for the pilot. A larger team might adopt Spring for validation, transactions, security integration and observability while preserving domain tests.

## 02 • Would virtual threads solve contention?

They can reduce the cost of blocked calls. They do not allow two writes through the same monitor. Measure lock duration and time waiting for remote I/O first. Bound concurrent downstream calls even if tasks are cheap.

## 03 • What guarantees does synchronized provide?

Mutual exclusion and visibility for participants using the same monitor in one JVM. It provides no coordination between replicas or durable rollback. A second process writing the same directory breaks the assumptions.

## 04 • What does atomic move buy you?

Readers can observe the old or new file on a supporting filesystem. Forcing file content before replacement reduces some crash risks. It does not atomically commit the market, ledger and activity files together or guarantee directory durability under every failure.

## 05 • Optimistic or pessimistic locking?

For low contention, compare a version and remaining quantity at update time. For a popular lot, short ordered row locks can avoid repeated speculative work. Never hold either while the buyer completes payment.

## 06 • How would you index order history?

Use buyer ID, descending created time and a unique ID tie-breaker. Apply the same tuple for cursor pagination. Create a seller equivalent when the query justifies it. Confirm with query plans and production-like distributions.

## 07 • What isolation level is enough?

A guarded row update under read committed can protect one stock counter. Multi-row rules need a transaction and deterministic locks or serializable isolation with retries. A prior SELECT by itself cannot prevent competing writers.

## 08 • How do you test money?

Test fractional quantities, rounding ties, zero and out-of-range inputs, integer overflow, stale client totals and refunds. Require journal postings to balance by currency and keep the original unit price immutable.

---

[Contents](README.md) · [Next chapter](31-interview-questions-distributed-systems.md)
