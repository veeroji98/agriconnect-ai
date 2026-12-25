# AgriConnect AI V34.1.1 • Java portal integration

This incremental patch targets the existing invite-only Mumbai demo. The public homepage and login address stay the same. Sign in at https://app.agriconnectai.com/auth/ and open Crop intelligence → Field exchange. Direct authenticated link https://app.agriconnectai.com/auth/intelligence#exchange341

## Run from the Mac project root

Keep the original portal-v2110c, boot-v225, intelligence-v234, session-v2401, assistant-v240, compare-v241 and multi-v242 folders. V26 planner and V24.3 browser speech changes are bundled in base.json. No local-v340 server or separate V26 install is needed. Requires Python 3.10+, Node, your existing AWS CLI session and a running, healthy demo with over 20 minutes remaining.

    export AGRI_PROFILE=agri-deployer
    bash java-v3411/run.sh test &&
    bash java-v3411/run.sh diagnose &&
    bash java-v3411/run.sh deploy &&
    bash java-v3411/run.sh verify

Default baseline is V24.2 with V24.0.1 session handling, matching the last confirmed deployment. If you previously installed V26, export AGRI_BASE=26 before running the commands and keep that setting for rollback. Unexpected source hashes stop before application writes. A different build needs review. Do not bypass this check.

Deployment restarts the Java demo portal and ends its sessions. Uses the existing Systems Manager agent and two small command payloads per operation. No EC2 starts, infrastructure creation, DNS, firewall, IAM changes or timer extensions. Metered usage, storage and network charges may still apply. The service needs the existing persistent drafts bind mount, Java 21 Corretto and system Python with sqlite3 and Asia/Kolkata time zone data. No package installation is attempted.

## How the integration works

The installer patches the existing Insights.java and insights.html in both boot and running templates. It compiles Insights.class using the current classpath. The field exchange uses the existing /auth/allocate POST handler only with an explicit exchange header, session CSRF token and expected HTTPS origin. Normal planner requests continue to use the established gateway. Java validates each role and subject against the existing demo bindings. Role switching and self-registration are unavailable. Each demo login shares its own fictional profile.

The Java handler runs an isolated local Python worker with SQLite for each exchange request. There is no new listening service. The demo ledger persists in /var/lib/agri225/drafts/exchange341.sqlite via the existing bind mount. It is separate from the original PostgreSQL marketplace and its V22.7 backups. No Mac test records are imported. The view refreshes from the portal's local mandi report when changed. Alerts run on imports or watch creation. The demo limits recorded actions to 4,000. Use sample data only. Payments, fulfilment records, email and SMS are simulations. This release is for the three invitation accounts only.

## Verification and rollback

The installer checks all three real login flows and reads each exchange view. It does not submit live orders. Local sign-in fixtures in integration.py test the real Java HTTP handler with synthetic sessions. Run python3 -B java-v3411/integration.py with Java 21 and the existing .local/ci-v20/jwt.jar to repeat locally. No AWS calls are made by integration.py.

For a manual walkthrough use the business account to reserve the seeded Groundnut lot and simulate payment. Sign in as farmer to dispatch, then business to confirm receipt, then farmer to simulate settlement. Use the consumer account for a separate bid. Check that unrelated orders are absent. Refresh the exchange after changing roles in a separate private session.

    bash java-v3411/run.sh rollback

The host restores changed source and class files on failed internal post-deployment verification. External HTTPS checks run after installation and can fail while the new version remains installed. Rollback retains the demo database. Verify again after the next ordinary start. Do not run older UI installers on top of V34.1.
