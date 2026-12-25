# AgriConnect AI V38.0 release candidate

This is a cumulative member portal update for /join/. It includes V36.5 and can deploy over the original V36.4 or V36.5 overrides. Leave /opt/agri364 intact. The transport checks its source hashes before reconstructing the update. Keep the V36.1 Keycloak integration, Java 21 and existing AWS host. The invite-only /auth/ application remains separate. The 100-account pilot limit and two-hour EC2 shutdown remain in effect.

## Run from your Mac

Use the existing checkout with portal-v2110c, join-v361, boot-v225 and monitor-v228. The live browser command also needs the Chromium environment installed by V35. Start with a clean release-v380 folder. Keep older folders for rollback.

```bash
cd ~/Developer/agriconnect-ai
export AGRI_PROFILE=agri-deployer
unzip -n ~/Downloads/AgriConnect_V38_0_RC.zip
bash release-v380/run.sh test && bash boot-v225/run.sh usage
```

If stopped, start only for a planned metered session with `bash boot-v225/run.sh start`. Allow startup and the first scheduled backup to complete. If the monitor is warming, wait for a healthy evaluation. If fewer than 20 minutes remain, wait for the next window. A restart interrupts sessions. Avoid deployment during active checkout. Confirm the correct account and Mumbai instance before starting.

```bash
bash release-v380/run.sh diagnose &&
bash release-v380/run.sh deploy &&
bash release-v380/run.sh verify &&
bash release-v380/run.sh schedule &&
bash release-v380/run.sh backup &&
bash release-v380/run.sh drill &&
bash release-v380/run.sh browser
```

Deploy checks the existing monitor, takes a local pre-update snapshot and restarts the member service. The timer setup is separate. Browser creates a temporary member, signs in, checks the portal and attempts deletion. Review any leftover QA account if interrupted. A failed command stops the sequence. Inspect the first failure before retrying. Avoid sharing session URLs, keys, codes or passwords.

## Acceptance walk-through

Use separate browser profiles at https://app.agriconnectai.com/join/ and synthetic data. Save a recovery code immediately after fresh sign-in, store it privately and verify replacement after use. The code resets a Keycloak password. Without a saved code the self-service path is unavailable. No email or SMS is sent.

1. As farmer publish a small test lot. As consumer buy part, ask the farmer to accept, simulate a decline and retry, then download a receipt. Cancel before dispatch and confirm the refund, receipt and stock.
2. As business buy another portion. Accept as farmer, simulate payment as buyer, dispatch with tracking, mark out for delivery and confirm receipt as buyer. Check activity on both accounts and mark read. Rate once and verify reputation on an open listing. Open a dispute.
3. Check that unrelated accounts cannot see private orders, transaction history or saved addresses. Test a different role and another account of the same role. Tracking updates are manual. Saved addresses are private profile fields. Activity appears on refresh.
4. As the independently designated operator, resolve the dispute with a note. Suspend and reinstate a disposable member. Suspension applies to this portal. Keycloak still owns the identity. Resolutions do not move funds.
5. Run verify and drill after a normal scheduled stop and subsequent planned start. Confirm persistent history, roles, operator configuration, timer and backup status. The site goes offline when EC2 stops.

## Operator access

No member is an administrator by default. Use a separate, trusted, non-trading member. Copy its own subject UUID from the member profile and independently check ownership. On the Mac run `bash release-v380/run.sh admin YOUR_OWN_MEMBER_UUID` with the placeholder replaced, then verify and sign in again. This changes the systemd configuration and restarts the service. Revoke with `bash release-v380/run.sh admin off`. A user changing dashboard preferences cannot assign the operator role.

## Money and release gates

Simulation is the only enabled mode. Never accept real orders under this configuration. The Razorpay hosted Payment Links adapter has a local contract test. A merchant sandbox test remains required. The current service restricts outbound connections. Keep the restrictions in place until an approved, narrowly scoped HTTPS egress design is available. Never paste provider secrets into scripts, chat or shell history.

The adapter expects AGRI380_GATEWAY set to test or live and a systemd credential named razorpay containing the matching key ID and secret separated by a colon. Leave both unset for simulation. Mode is service-wide. Use an isolated merchant test environment first. Link creation records an intent before the network call. The buyer can recheck the provider status. Confirmed payment requires a matching provider ID, reference, INR amount and paid amount. If a response is lost, reconcile by reference with the provider before any further action. Do not retry by deleting ledger entries.

Before live use, separate simulation accounts from real inventory, implement reliable asynchronous reconciliation including during downtime, provider refunds, seller payouts and operational handling of abandoned links. Verify merchant onboarding, provider fees, settlement policy, privacy and dispute procedures. This release cannot guarantee zero cost.

## Backups and incident response

The optional agri380vault.timer starts after 15 minutes and repeats every 30 minutes while running. Six archives in /var/backups/agri380 are retained. A scheduled snapshot may eventually rotate out the pre-update copy. Preserve a protected copy before major changes. Treat archives as sensitive. Root-only files and SHA-256 checks do not protect against host compromise or disk loss. The drill extracts into an isolated directory. Verify the separate PostgreSQL backup with `bash backup-v227/run.sh status` and its drill. Confirm the member realm database is covered separately. Older PostgreSQL jobs may omit it.

For an approved recovery, stop traffic and the timer, preserve a copy of current files, and select a verified archive. On the host through an authorized administrative session, stop agri361.service normally. Run `sudo python3 -IB /opt/agri380/vault.py restore ARCHIVE_BASENAME RESTORE` replacing the basename. Restore moves existing members to a pre-restore directory, invalidates saved recovery codes and leaves the service stopped. Reconcile identity bindings, suspensions, deletions, orders and provider transactions before restarting agri361.service and the timer. Reissue codes. Verify from the Mac. Keep an independently protected, encrypted off-host backup and test full host recovery before production. No off-host transfer is configured here.

## Rollback

Stop writes, preserve a snapshot and confirm no unresolved gateway orders. Revoke the operator override before rollback. Disable the optional timer on the host with `sudo systemctl disable --now agri380vault.timer` if retiring it. From the Mac run `bash release-v380/run.sh rollback`. This switches the service back to its prior application version. It does not rewind stored orders. Older versions ignore new restrictions including suspensions, dispatch and provider locks. Keep public writes closed until reconciled. Review the prior version and verify access before reopening.
