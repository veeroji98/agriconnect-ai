# Commercial launch decision

## Proposed gates and owners
|Gate|Owner and evidence required|
|---|---|
|Product scope|Product lead chooses one region, a small crop basket and a buyer segment. Agree grades, delivery windows, returns and cancellation rules with participants.|
|Identity and privacy|Security lead validates operator MFA, registration abuse controls, key rotation, recovery, cross-account isolation, retention and deletion after backup recovery.|
|Durable commerce|Engineering proves one writer, versioned schema, deterministic retries, reconciled migration, identical balances and zero oversells in contention tests.|
|Market quality|Data owner confirms publishing rights, source cadence, stale labels and error reports. Validate language-specific wording and units with local users.|
|Money movement|Finance and merchant partner approve marketplace model, seller onboarding, charges, tax handling, refunds and payouts. Run sandbox failure scenarios, then separately authorize limited live tests.|
|Reliability|Operations removes timed shutdown only in a funded production environment. Show independent restore, incident paging, capacity and rollback.|
|Customer support|Operations names dispatch, rejection, damage, refund and grievance owners. Run an incident simulation before admitting paying customers.|


## Proposed launch scorecard

Start with closed simulations. Progress to one bounded merchant pilot only after every gate has evidence. Suggested engineering targets for review are 99.9% monthly availability, p95 under 500 ms for normal internal reads, restore point within 15 minutes and verified service within two hours. The current timed host cannot meet continuous availability. Targets are proposals, not commitments.

Pause new checkout on duplicate collection, an unexplained settlement difference, exposure of unrelated customer data or uncertainty about the source of stock. Preserve evidence, protect existing orders and assign an incident lead. Restore trading only after reconciliation and joint product, security and operations approval.

## Economics

Budget for reliable compute, storage, data delivery, independent backups, verification, on-call staff and provider fees. Obtain current quotes before committing. A cloud credit balance cannot substitute for unit economics.

---

[Contents](README.md) · [Next chapter](27-investor-brief-the-first-market.md)
