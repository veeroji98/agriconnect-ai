# Test record

The development environment used Java 21, local Keycloak, a loopback proxy and Chromium with a local routing adapter. Four accounts exercised widths 1440, 375, 320 and 1024. Two orders included a cancelled consumer purchase and delivered business purchase. Both refund paths, tracking, reputation submission, profile editing, dispute, receipts, account separation and four deletions passed. The final run matched seller operations to the buyer order references. Physical phones and the live portal were not used for these results.

The Java fixture passed duplicate payment and refund, last-stock concurrency, session invalidation, access isolation, CSRF, restart persistence and gateway mode and amount checks. A local run of 60 authenticated market reads with 3 workers measured median 23.3 ms, p95 51.4 ms and maximum 77.5 ms. This excludes internet and sign-in time.

A simulated operator installation covered repeat execution, existing assignment refusal, blocked users and failed restart. A generated certificate and synthetic data exercised multi-part encrypted export through a local command substitute, byte matching, restore and corruption refusal. The tests used disposable keys. Missing required header checks failed as intended.

Outstanding evidence includes the actual administrator login and authorization, AWS transport and restore to a separate machine, live three-role orders, public latency, provider sandbox completion, production security review and full disaster recovery. No live credentials, commercial activation or cloud changes were used in these tests.
