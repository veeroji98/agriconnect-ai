# V42.0 validation record • 25 December 2026

## Passed locally

- Chromium member fixtures at 1440 and 320 pixels for farmer, 375 and 1440 for consumer, 320 and 1440 for business. Checked role headers, unique dashboard IDs, market filters, navigation selection, price comparisons, model guard, assistant language and speech controls, overflow and logout. Demo fixtures passed at 1440, 375 and 320. Embedded demo assets compared equal to V41.0.
- A separate four-account browser run through a local Caddy, Keycloak development instance and Java service passed twice. Local routing mapped the app and authentication hosts to loopback. Two farmers, a consumer and a business exercised planner persistence, reports, assistant, carts, checkout, delivery, review, dispute, simulated decline and retry, payment, refund, receipt download and cleanup. All four test accounts were deleted on both runs.
- Java tests covered stamp authorization and current snapshot selection, concurrent last-stock requests, session invalidation, forged amount refusal, duplicate payment and refund requests and persistence. A local synthetic provider checked reference recovery, duplicate prevention, mode and amount. No provider contact.
- Python tests covered market field filtering, rejected regressions, last-good retention, schedule simulation, version drift, rollback, transfer reconstruction and refusal near shutdown.

## Local throughput sample

60 authenticated market reads at each concurrency with synthetic sessions, 240 requests in total. Last observed sample in milliseconds.

| Workers | Median | p95 | Maximum |
| --- | --- | --- | --- |
| 1 | 8.4 | 19.7 | 26.6 |
| 3 | 6.4 | 14.2 | 17.1 |
| 8 | 23.7 | 74.8 | 90.4 |
| 12 | 36.2 | 54.1 | 77.9 |

These short loopback samples vary with other workloads. They do not establish public latency, sustained throughput or an AWS concurrency target. No production traffic was generated.

## Pending

Mac execution, AWS install, systemd timers on EC2, upstream cadence, real browser rehearsal on the public endpoints, cold boot, independent security review and provider sandbox or live transactions remain unverified. See SECURITY.md.
