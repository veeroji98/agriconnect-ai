# Proposed relational model

## Design a durable write path
|Table and key|Critical rules and access paths|
|---|---|
|account(id)|Unique (issuer, subject). Separate role grants, public display and private address records. Index suspension state only for operational needs.|
|plan(id), lot(id)|Owner FK. Unique source plan for a single publication. Positive price, nonnegative remaining grams, version column. Index open lots by region, crop, date and ID.|
|cart(id), cart_line(cart,lot)|Unique active cart per buyer and view. Preserve quantity, revision and a server-recorded price version for revalidation.|
|checkout(id), order_line(id)|Unique buyer and idempotency key with request hash. Reference immutable rate, quantity, seller, buyer and delivery terms. Index buyer and seller histories by (created_at,id).|
|payment_attempt(id)|Unique provider reference scoped to environment and merchant. Persist amount, currency, result and next reconciliation time.|
|ledger_entry(id)|Append balanced journal lines per posting. Reversals reference the original posting. Enforce one effect per external event and check balances at commit.|
|inbox(source,event_id), outbox(id)|Unique received event and durable pending publication. Include aggregate ID, sequence, schema version, retry state and timestamp.|
|shipment, review, dispute|Link order and actor. One verified buyer review per eligible line. Preserve resolution and operator audit history.|


## Last-unit write in the target design

Within one transaction claim the idempotency key. Compare the request hash on replay. Process lot IDs in deterministic order. Use a guarded update for each line. If any update affects zero rows, roll back the basket and refresh. Otherwise insert orders and outbox entries and commit. Make external calls outside the DB transaction.

    UPDATE lot SET remaining_g = remaining_g - :g, version = version + 1
    WHERE id = :lot AND version = :v AND status = 'OPEN'
      AND :g > 0 AND remaining_g >= :g

On a deadlock, retry the entire transaction with a bounded delay and the same key. For timeout after commit, read the durable result. Never reuse the same key for a different payload.

---

[Contents](README.md) · [Next chapter](24-proposed-event-delivery-and-migration.md)
