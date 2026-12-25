# Security and privacy review • pilot only

## Verified in code and local tests

The member API requires the expected origin, X-Join header and form media type. It rejects a conflicting Fetch Metadata site. Anonymous and wrong-CSRF report requests fail. The quote stamp has the same access control. Reports exclude arbitrary customer fields. Local tests cover ownership, last-stock conflicts, concurrent payment and refund submissions, operator suspension, logout and restart. Static assets receive same-origin resource policy and a noindex directive. Dynamic session data is excluded from the static cache. The AWS verification script checks service isolation, restricted network, private file modes, simulation status and health timers.

## Findings that block unrestricted release

1. The existing two-hour shutdown interrupts checkout. The application has local files, single-host locks and pilot order limits. A single EC2 failure can stop all trading. Validate sustained traffic, recovery time, backup completeness including member identities, and order integrity after a full rebuild. Existing isolated member drills alone do not establish that.
2. The host has no approved merchant credentials or provider egress. Simulation and actual orders need distinct production ledgers and settlement controls. Before live use require provider onboarding for the marketplace model, approved secret handling, narrow egress, authenticated event handling, durable reconciliation of unknown results, refund and dispute workflows, seller payouts and independent settlement review. No server-side transaction should be marked paid based on a browser redirect. Never use a simulated refund for a real payment.
3. Document who can view addresses, transaction records, account identifiers, saved plans, audit events and voice inputs. Review deletion against retained order and backup records. Publish retention periods, consent, privacy, customer support, returns and dispute terms. Verify account recovery, admin MFA, access reviews, log redaction and key rotation. Browser voice features may use platform services. Do not include personal details in voice tests.
4. Validate the target Keycloak and Java dependency versions, Caddy response headers, origin handling and current IAM policies on the actual deployment. Review registration abuse controls, third-party code, infrastructure logs and independent backup access. The current checks are scoped regression checks, not a penetration test or certification.
5. Establish the upstream report publication schedule, redistribution rights, alerting on stale markets and regional accuracy thresholds. The service will retain old data on failure. Every commercial decision needs a current local price.
6. Require an actual successful sandbox transaction, reconciliation after interruption, refund evidence, ownership testing, verified live credentials and explicit approval of transaction charges. Current release scripts refuse a host configured for external payments.

Decision • controlled simulation only. Independent approval and evidence for each item are required before commercial launch.
