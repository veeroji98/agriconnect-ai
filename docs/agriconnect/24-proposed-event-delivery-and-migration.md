# Proposed event delivery and migration

## A worked outbox failure

A business reserves 60 kg. The order and OrderRequested event commit together. The relay publishes the event and crashes before marking it sent. A second relay attempt publishes the same event ID. The notification consumer records (source,event_id) and its business update together. Redelivery then finds the recorded event and can acknowledge without applying the update twice.

Use order ID as the partition key for order events. That preserves per-order routing and does not serialize all orders for one lot. Guard inventory in the database. Detect missing aggregate versions, reject incompatible payloads and track the oldest unpublished event. A provider call outside that database needs its own idempotency and reconciliation.

## What to put in the envelope

Example fields are event ID, aggregate ID, version, type, schema version, occurred-at UTC, correlation ID, quantity grams and currency. Send internal references rather than addresses or credentials. Validate schema compatibility and retain a replayable source. Move repeatedly failing events to a restricted dead-letter queue, fix the cause and replay with original IDs.

## Migration playbook

1. Define ownership and export a stable snapshot of member files. Validate subject mappings, unique IDs, lots, quantities, order states, payment references and balances. Quarantine discrepancies.

2. Import to staging using deterministic IDs. Compare source and destination projections by subject and lot. Rehearse repeated imports and interrupted runs. Test anonymous and cross-account denial.

3. Shadow reads and compare results without duplicate side effects. For the small pilot, take a short write freeze, apply the final delta, reconcile again and switch one writer. Keep immutable source evidence.

4. Before any new writes, rollback can switch the route back. After writes, use a verified reverse migration or forward repair. A stale file restore loses accepted orders. Release the old store only after an agreed reconciliation window and restore drill.

---

[Contents](README.md) · [Next chapter](25-real-payments-and-settlement.md)
