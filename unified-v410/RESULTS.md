# V41.0 validation record

Local checks used synthetic data. There were no AWS changes during development.

- Chromium member tests covered all three role layouts on desktop and mobile, navigation, category filters, planning, price comparisons, four assistant languages, voice controls and logout. Demo fixture tests covered dashboard and intelligence templates, per-session chat and sign-in boundaries.
- A loopback Java, Keycloak and Caddy rehearsal used four disposable accounts. An earlier run exposed stale listing data. After the refresh fix, two farmers and two buyers completed the flow through simulated transactions, delivery, review, dispute, refund, receipt download and account deletion. The harness routed requests locally and emulated redirect and cookie handling. Final mobile spacing was checked in the separate Chromium suite.
- Java lab checks passed concurrent last-stock reservations, payment and refund submissions, CSRF, role isolation, operator checks and restart persistence. With three workers the 60 local market reads had 16.7 ms median and 34.7 ms p95. These timings apply only to the lab.
- Deployment simulations exercised three prior releases, rollback, repeat installation, changed files, shutdown cutoff, service failure and transfer reconstruction. The demo tests also restore an existing V40.9 patch.
- Live AWS installation, physical device speech, production traffic and a cold boot remain unverified. Run verify after installation and again after the next scheduled start.
