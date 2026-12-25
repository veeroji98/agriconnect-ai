# Real payments and settlement

![Real payments and settlement](diagrams/payments.png)

## Current boundary

V42 has simulation, guarded provider code and a separate test-link workflow. The release checks expect simulation. No real merchant approval, external success, live capture, seller transfer or bank reconciliation is established by the supplied results. Treat every existing receipt as simulated.

## Proposed contract

Create a durable intent with server amount and currency. Send one provider reference per attempt. Never accept a browser redirect as settlement evidence. Authenticate the provider event, validate its environment, order, currency and amount and persist it before acknowledging. Apply only permitted transitions under a unique event constraint. Quarantine mismatches and late successes on cancelled orders.

An ambiguous provider response enters reconciliation. Look up the same reference before retrying. Track authorized, captured, refunded, disputed and settled amounts separately. Resolve differences between provider, internal journal and payout statement daily. Require independent approval for exceptions. Design for partial refunds and chargebacks before enabling them.

---

[Contents](README.md) · [Next chapter](26-commercial-launch-decision.md)
