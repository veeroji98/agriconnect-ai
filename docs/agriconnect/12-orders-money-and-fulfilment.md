# Orders, money and fulfilment

## Three separate histories
|Transition|Authority and invariant|
|---|---|
|Plan to open lot|The farmer publishes an owned plan with its current revision. Reject duplicate publication. Closing a lot prevents later reservations.|
|Requested to Accepted|The seller accepts a pending request with the expected status. Acceptance changes the order state. It does not prove payment.|
|Unpaid to Declined or Paid|The buyer acts on an accepted order. Retry after a decline is supported. The server computes the amount from saved quantity and listing rate.|
|Accepted plus dispatch|The seller records dispatch and optionally a route update. External orders require recorded collection. Simulation can dispatch without paid status. Decide whether to tighten that rule before live use.|
|Accepted to Received|The buyer confirms receipt after dispatch. One buyer review can follow receipt. Delivery tracking here consists of recorded actions.|
|Pending to Cancelled|Before dispatch, cancellation releases stock. A paid cancelled simulation is reconciled to a refund. After dispatch use the dispute path.|
|Paid to Refunded|The seller can refund a received paid simulation. A second refund must fail. A financial refund after receipt does not prove physical stock returned.|
|Dispute to resolution|A nonparticipating assigned operator resolves a recorded dispute. A resolution note alone does not cause a financial transfer.|


## Precision and totals

Quantity is converted to grams. BigDecimal multiplies kilograms by rupees per kilogram, shifts two decimal places, rounds HALF_UP and converts exactly to a long. At INR 23.75/kg, 1.250 kg costs INR 29.6875 and rounds to 2,969 paise. Add rounded line values for the basket. Do not recompute a completed order from a later price feed.

## Pilot limits in source

Registration checks for 100 account files. The market bounds total lots at 1,000, open lots per farmer at 30, order count at 3,000 and cart lines at 20. These are guards against growth. They do not measure throughput. Alert before the limit and plan retention before increasing it.

---

[Contents](README.md) · [Next chapter](13-market-reports-and-forecasting.md)
