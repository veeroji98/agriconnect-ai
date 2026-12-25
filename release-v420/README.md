# AgriConnect AI V42.0 • member pilot

This is an incremental upgrade for the working V41.0 member system and existing demo with the V41.0.3 report fix. The public member page at https://app.agriconnectai.com/join/ gains an outlook card. The demo at https://app.agriconnectai.com/auth/ keeps its existing read-only data path and dashboard. No demo template changes. No change to the two-hour EC2 cutoff, payment mode, database schema, IAM, DNS, external network rules or number of AWS resources. Runtime, data transfer, API requests and stored backups may consume credits or incur charges.

## Install on the Mac

Keep the V35 Playwright environment, portal-v2110c, boot-v225, monitor-v228, release-v380, join-v361, pilot-v390, e2e-v3411 and unified-v410. Use Java 21. Run from the existing repository. Extract into a fresh directory. Never merge an older release-v420 with these files.

    cd ~/Developer/agriconnect-ai
    export AGRI_PROFILE=agri-deployer
    unzip -n ~/Downloads/AgriConnect_V42_0_Pilot.zip
    bash release-v420/run.sh test &&
    bash release-v420/run.sh lab

The test command uses synthetic sessions. The lab runs Java in temporary directories and contacts a loopback test double. It downloads Nimbus 10.11.1 from Maven Central and verifies the pinned digest unless NIMBUS_JAR points to that exact dependency.

## Deploy during an existing running window

Check usage first. Allow at least 40 minutes with healthy monitors and no active shoppers. A service restart signs members out. Keep a separate off-host recovery copy. The V39 export requires your existing encrypted recovery key pair. Do not overwrite those keys. Deploy repeats offline tests, backs up member data and drills a local restore before switching. Wait if monitoring says warming. Deployment refuses the last 20 minutes.

    bash boot-v225/run.sh usage
    bash release-v420/run.sh diagnose &&
    bash pilot-v390/run.sh export &&
    bash release-v420/run.sh deploy &&
    bash release-v420/run.sh schedule &&
    bash release-v420/run.sh verify

Verify checks the V42 assets, demo integrity, protected API, market timer, host security configuration, Keycloak and monitor. A failed post-switch check may leave V42 active. If schedule fails, review the local report format and service status privately. If installation succeeded, schedule can be retried independently. A failed market refresh retains the last good snapshot. After the next planned EC2 start repeat verify. Confirm prices by pressing Check prices in a signed-in dashboard with an open plan.

## Optional controlled live rehearsal

    bash release-v420/run.sh rehearsal controlled-window

Requires an active host, V39 export keys and a quiet test window. The Mac uses the existing demo invitation helper, attempts three demo browser flows, creates simulated demo orders, takes a member export and exercises four temporary public accounts. Temporary listings may be visible. After interruption inspect the QA labels and remove leftover test accounts and listings. Anonymized order, review or dispute records may remain even after successful cleanup. This command includes 18 public page reads at concurrency three with a 2.5 second p95 pilot threshold. Do not share raw authentication URLs, credentials or backup material.

## Rollback

    bash release-v420/run.sh rollback &&
    bash unified-v410/run.sh verify

Removes matching timer units before dropping the V42 service override and returning to V41. Existing data, backup files and staged code remain. Modified units or previous overrides can stop rollback. Investigate before making manual changes. A rollback cannot undo transactions or disclosures.

## Optional provider test on your Mac

    bash release-v420/run.sh sandbox

Only after obtaining Razorpay TEST credentials. Use a private terminal and TEST payment details only. Prompts for the key ID and hidden secret. Creates a synthetic INR 50 test link and checks the result after you complete test checkout. Never share the link or secret. This runs independently of EC2 and does not enable any merchant transactions. The hosted adapter can recover a missing link by reference. It blocks duplicate creation, rejects mismatched amounts and accepts only a single matching link. If the provider returns zero or multiple links, leave the order locked for private merchant review.

## Scope

- V41.1 unifies shortcut and sidebar selection, adds keyboard focus styling and fixes numeric addition on the weekly business chart. Chromium tests cover six member and three demo role/viewport combinations. Safari, physical phones and assistive technology require separate validation.
- V41.2 reads the existing host importer output at /opt/agri210c/.local/mandi-v81/report.json every minute while running. Only approved agricultural fields are published. In visible member tabs after reports are opened, a small stamp is checked every minute. Changes refresh outlook and assistant data. Reopen Crop intelligence for recalculation. There may be two polling cycles of delay after file arrival. Neither poll obtains upstream quotes. National history is bundled separately. Reference dates can differ across markets.
- V41.3 combines the first three open plans by date with the newest exact crop match, breaking ties alphabetically by market. A wholesale quote is a comparison only. Grade, freight, location, retail costs and losses can change the result. The browser compares last value, three-week median and weighted mean using rolling one-step mean absolute error on up to 12 weekly points. It withholds forecasts for quotes older than seven days, gaps or insufficient data. The selected error is historical, with selection bias. No paid AI endpoint or external transfer of plans.
- V41.4 caches only three static assets in the JVM, bounds the request queue and uses caller backpressure. Sessions and marketplace writes still share a lock. See RESULTS.md for limits.
- V41.5 and V42.0 are subject to SECURITY.md. Keep the commercial launch on hold.
