# Proposed commercial architecture

![Proposed commercial architecture](diagrams/future.png)

## Sequence the changes

First replace the file-backed write path with transactional PostgreSQL while keeping one modular Java application. Isolate identity integration, inventory, ordering, payment, fulfilment and reporting behind explicit interfaces. Move sessions to an independently managed store or choose a revocation-aware stateless design before scaling out.

A load balancer, multiple failure zones and redundant databases become useful when an availability target and budget justify them. Retain a single authority for each aggregate. Introduce queues for notifications and projections, with deduplication and observable lag. Defer sharding until evidence shows that indexing, retention and vertical growth are insufficient.

## What changes in operations

Replace the two-hour shutdown with monitored service objectives before accepting time-sensitive orders. Replace laptop dependency with independently accessible recovery and regular drills. Keep the simulated environment isolated from live merchant credentials and accounts. This drawing is a design proposal and carries new operating costs.

---

[Contents](README.md) · [Next chapter](23-proposed-relational-model.md)
