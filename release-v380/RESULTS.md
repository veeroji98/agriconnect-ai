# V38.0 validation record

Local results only. No remote deployment, live merchant transactions or cloud recovery tests were performed here.

| Check | Local evidence |
| --- | --- |
| V36.5 | Simulated decline, retry, duplicate handling, refund, stock and receipt checks passed. |
| V36.6–V36.9 | Chromium workflow with four synthetic accounts, local Keycloak and desktop/mobile viewport sizes. Dispatch, delivery, review, dispute, activity, profile, one-time reset and subsequent login passed. |
| V37.0 | Local HTTP provider fixture passed reference, mode, amount mismatch, duplicate and collection checks. The fixture exposed an early intent write on the wrong mode. The corrected Java method checks mode first. |
| V37.1 | Local operator resolution, suspension and session invalidation passed. |
| V37.2 | Local archive retention, extraction and corruption rejection passed. A copy of browser-test data restored with the service-state check mocked. Deployment, rollback and drift checks were simulated. |
| V38.0 | Java concurrency fixture passed last-stock race, payment/refund retries, access separation, CSRF and restart persistence. Latest 60 local reads at concurrency 3 measured median 8.4 ms, p95 21.8 ms, maximum 50.8 ms. These measurements exclude internet, Keycloak login and AWS capacity. |

The full local multi-account setup used a disposable development environment. The bundled browser command is a smaller live registration smoke test. The manual acceptance steps are in README.md. The post-fix gateway fixture and concurrency tests use Java 21 and the original pinned Nimbus dependency. For an optional repeat from release-v380, run the following with the path to that jar.

```bash
python3 -B gateway_test.py /absolute/path/to/jwt.jar
python3 -B race_test.py /absolute/path/to/jwt.jar
```

Outstanding gates include live three-role validation, physical mobile testing, representative staging load, a cold restart, operator and restore checks, off-host disaster recovery, payment sandbox validation and independent production security review. Keep simulation enabled and real charges disabled.
