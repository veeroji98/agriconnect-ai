# Interview playbook • lead the design

## A 90-second answer

“I built AgriConnect AI as a controlled farm-to-buyer marketplace pilot. A farmer can compare a planned rate with a dated wholesale quote, publish a lot and handle requests from households or businesses. The difficult part is protecting shared inventory while keeping accounts separate and explaining uncertain payment outcomes.

“The system evolved through a service-based prototype, an invitation demo and a public member service. The portals share a design but differ in identity and storage. The current member checkout uses Java 21, a critical section and versioned files. A cart does not hold stock. Checkout validates every line, persists the order identities and recovers if cart cleanup is interrupted.

“I tested the last-unit race and simulated decline and refund paths. The commercial redesign would move the same invariants into PostgreSQL transactions with an outbox, separate real-payment reconciliation and independently proven recovery. Today the environment is time-limited and the payment flow is simulated.”

Adapt this to work you personally implemented and explain which decisions, reviews and tests you owned. Credit collaborators and tools accurately. Do not claim revenue or production scale.

## Forty-five-minute whiteboard plan
|Minutes|Work product|
|---|---|
|0–5|Clarify buyer types, goods, geography, grade, expected freshness, offline needs, charging point and fulfilment responsibility.|
|5–10|Estimate traffic and storage. Define the consistency boundary, SLOs, data residency questions and cost constraints.|
|10–18|Draw current topology. Identify the source of truth for identity, inventory, orders and settlement.|
|18–28|Walk a last-unit race and a timeout after commit. Sketch guarded SQL, unique request keys and the replay response.|
|28–36|Propose queues, projection lag, provider reconciliation and outage modes. Explain cache invalidation and testing.|
|36–42|Discuss abuse, private information, restore proof, metrics and rollout.|
|42–45|Summarize trade-offs, unresolved risks and the first change you would ship.|

---

[Contents](README.md) · [Next chapter](30-interview-questions-java-and-data.md)
