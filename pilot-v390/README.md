# AgriConnect V39 pilot operations

This add-on works with the installed V38 member portal. It preserves the application, pilot cap, simulation mode, service isolation and two-hour stop timer. No template change or paid service is required. Existing AWS compute, network and API usage may consume credits. It never starts EC2. Use the existing Mac checkout with release-v380, join-v361, portal-v2110c, monitor-v228, boot-v225, Java 21, OpenSSL and the V35 Playwright environment.

## Local checks

From ~/Developer/agriconnect-ai run these commands individually. Stop at any failure.

    bash pilot-v390/run.sh test
    bash pilot-v390/run.sh lab

Test uses temporary files and simulated systemd. Lab runs the Java concurrency, restart, suspension, refund and provider fixture tests. Lab and sandbox obtain Nimbus 10.11.1 from Maven Central, verify the pinned digest and discard the temporary copy. For offline operation set NIMBUS_JAR to the absolute path of the original matching jar. Never use production credentials for these checks.

## Operations during an existing running window

    bash boot-v225/run.sh usage
    bash pilot-v390/run.sh audit
    bash pilot-v390/run.sh keys
    bash pilot-v390/run.sh export
    bash pilot-v390/run.sh drill

Audit requires a healthy V38 installation with the backup timer enabled and over 20 minutes remaining. It verifies the existing release, external monitor, selected browser headers, systemd controls, file modes and timers. Allow the observer to warm up after startup. Leave the cutoff in place.

Keys runs once on the Mac. Choose a strong, unique recovery passphrase. Keep encrypted key.pem and cert.pem from ~/.agriconnect-recovery in a separate secure location and store the passphrase separately. Do not send them in chat. Export creates a fresh V38 member snapshot. The host encrypts it for the Mac and sends ciphertext through existing SSM. Source ZIP limit is under 480000 bytes. Each 15000 bytes of encrypted output needs a command. The host deletes temporary ciphertext after the transfer when reachable. SSM command history can retain ciphertext. Export and drill ask for your key passphrase locally. The local archive is private and manually retained. Archive digests detect damage, but do not protect against malicious replacement by a compromised administrator. Protect the backup folder and keys.

To rehearse recovery on a separate Mac, securely copy the encrypted archive and keys to a private ~/.agriconnect-recovery folder, set directory permissions to 700 and run drill. To recover the latest archive into a new private directory only when required, run

    bash pilot-v390/run.sh extract "$HOME/agri-private-recovery"

This writes sensitive plaintext. Protect it, securely transfer the verified ZIP into /var/backups/agri380 on the replacement host using an authorized encrypted channel, and follow the stopped-service restore procedure in release-v380/README.md. Validate identities, suspended users and order history before serving traffic. Remove plaintext after controlled use. Export again after each session with important changes. The EC2 timer only schedules same-host snapshots. This export covers member files only. Verify a separate backup and recovery of the Keycloak member database, PostgreSQL, configuration and secrets before relying on full disaster recovery.

## V38.1 operator

Use an existing, separate non-trading account. Register it yourself if required and complete preferences. Use a quiet period since activating an operator restarts the member service and ends sessions.

    bash pilot-v390/run.sh admin

Sign into that account yourself in the opened Chromium window. The tool uses its displayed subject UUID. Confirm only the intended account by typing GRANT. A second fresh sign-in verifies the same subject and administration panel. A different existing operator or suspended account causes refusal. If verification fails after activation, the grant may still exist. Investigate privately and revoke when appropriate with bash release-v380/run.sh admin off. Never share the password or recovery code.

## V38.2 and V39 controlled acceptance

    bash pilot-v390/run.sh rehearsal controlled-window

Run only with no other customers using the marketplace. The script takes a fresh encrypted backup first, then creates four disposable accounts and one member-visible QA TEST listing. It checks role isolation, two orders, simulated payments, customer cancellation, delivery, review, dispute, refund, activity and receipts. It closes the listing and deletes the accounts on success. Anonymized transaction history and the synthetic dispute can remain. On interruption, inspect the printed test label and usernames before retrying. Identify and clean up incomplete test records through authorized maintenance. Avoid repeated registration during throttling. Never run on a real-money storefront.

Rehearsal includes a bounded HTTPS sample. To run that check alone use

    bash pilot-v390/run.sh perf

18 member landing page reads at concurrency 3 must succeed with p95 below 2500 ms, a provisional pilot threshold. This small sample measures page access only. Plan a representative authenticated load test on an isolated replica before promising commercial capacity.

## V38.4 isolated merchant sandbox

    bash pilot-v390/run.sh sandbox

Use a terminal with an interactive console and your own Razorpay TEST account. The Mac harness runs the V38 Java gateway with a synthetic INR 50 order. The only accepted key ID prefix is rzp_test_. Enter the test secret at the hidden prompt. Open the displayed provider link privately and complete a sandbox payment using test details only. Press Return to check the provider response. Keep the test reference for reconciliation if interrupted. Never enter real payment details. No credentials go to the application host. This test does not activate checkout on the website.

## Commercial decision

Hold live sales. Current release permits member-selected dashboard views and simulation. Treat those choices as preferences, never as seller authorization. Require verified sellers, dedicated administrator MFA, strictly separate real and simulated inventory and payments, handle asynchronous payment events, reconcile interrupted checkouts and implement real refunds and settlements. Review data protection, account recovery, retention and disputes. Rehearse cold boot and complete identity recovery. Resolve the two-hour outage policy and approve provider and hosting costs before promising ongoing availability. No automatic production switch is included.
