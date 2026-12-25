# AgriConnect AI V41.0 • Unified dashboards

Use the demo's green navigation rail, typography, field illustration and produce artwork in the member portal. On phones open Menu for the navigation drawer. See previews/ for six synthetic member examples. The farmer view brings weight and harvest plans together, the consumer view groups available produce, and the business view charts seven days of planned quantities in IST. Marketplace reloads listings when selected. Use Refresh market for changes from other users.

The existing demo remains the visual reference. The two portals use separate sign-ins and permissions. Demo data stays in the demo. New members start with their own empty plans and order history. Menus reflect the actions each service supports. This is a design update with the global assistant included. It does not migrate accounts or enable real payments.

Requires the existing V38, V40.8 or V40.9 member installation and the demo exchange with V24.3 voice support. No separate V40.9 installation is needed. Keep all earlier dependencies. No new AWS services or paid APIs are provisioned. Existing metered use continues, including transfer and storage.

## How to use it

- Open https://app.agriconnectai.com/auth/ with a demo invitation or https://app.agriconnectai.com/join/ with a registered account. Complete onboarding. Click Ask AI on the lower right. A side panel opens on desktop and a bottom sheet opens on mobile. Close with × or Escape. Other modal forms must be closed first.
- Select a crop in member analytics, click a planner or listing row, or change the demo marketplace crop. A suggested question can fill the input for review. You choose what to send. The assistant cannot inspect balances, place orders or modify records.
- Full view opens the existing assistant. The member panel and full view use the same conversation in memory until a refresh, sign-out, profile reset or expiry. On the demo site the last ten text exchanges can follow you across dashboard and intelligence pages in the same tab for up to ten minutes. This requires browser storage, Web Crypto and the same session. Restored text is for reference. Calculation context, voice and comparison controls restart on a new document. New chat clears the visible conversation.
- The four languages apply to the assistant. Some portal labels and contextual prompts remain English. Speech input on a demo dashboard may be unavailable under existing microphone policy. Use Full view for the authenticated intelligence page. Device voice support varies.
- Use archived information as a reference. The assistant uses local retrieval, guide topics and calculations. Payments remain simulated.

## Installation on the Mac

Keep portal-v2110c, join-v361, release-v380, monitor-v228, boot-v225, pilot-v390, admin-v3901 and the V35 Chromium environment. Use a clean unified-v410 directory. Commands use agri-deployer. No credentials belong in this folder. Use an existing running session, allow the backup and monitor to become healthy, and reserve a quiet period. The service restart ends member sessions. Deployment refuses the last 20 minutes of a two-hour session. Never disable this check.

    cd ~/Developer/agriconnect-ai
    unzip -n ~/Downloads/AgriConnect_V41_0_Unified.zip
    export AGRI_PROFILE=agri-deployer
    bash boot-v225/run.sh usage

If stopped, the local command below can run without AWS. Schedule deployment during the next planned running window. The add-on never starts the host.

    bash unified-v410/run.sh test

Allow at least 30 minutes for checks and activation. Both Java services restart and users may need to sign in again. Deploy repeats the local checks. It validates the existing monitor and V38 service, verifies the report before switching, takes a V38 same-host snapshot, drills it, compiles the Java member service and installs a reversible systemd override. Keep your current independent backup. If you initialized V39 encryption keys, run bash pilot-v390/run.sh export before deployment as well.

    bash unified-v410/run.sh diagnose &&
    bash unified-v410/run.sh deploy &&
    bash unified-v410/run.sh verify

Look for PASS V41.0 active after the Mumbai SSM line, asset checks and the original monitor checks. Offline test messages alone cannot establish deployment. V36.1 messages refer to the underlying Keycloak integration. If an error follows a successful activation, verify first. Use the new verify command since the old V38 verifier and V39 performance test expect the previous page. Admin UI verification remains available via bash admin-v3901/run.sh verify. Keep using the original V38 backup tooling.

## Member walkthrough

1. Open /join/ in a fresh tab. Register or sign in using the existing member identity. Save a role and assistant language under Preferences. The main interface is English. The active view selects the planner. It does not confer administrator rights.
2. Farmers see harvest dates, quantities and projected gross revenue. Add a harvest and publish it to share it. Consumers see shopping needs, quantities and grocery budgets. Businesses see procurement requirements and planned spend. Each view prioritizes the next open item. Switch views with Preferences.
3. In Mandi prices select a crop, state, market and variety. Inspect dates, weekly evidence, forecast error and national projections. A farmer can choose a market crop, add a candidate, enter per-acre yield, total cost and irrigation, then repeat with a second crop. The shortlist excludes over-budget and over-water choices and compares net returns after a 20 percent price fall. Confirm agronomic suitability independently.
4. The scenario lab uses either an archived price or a private plan. Selecting another market resets the scenario price. Farmer returns assume loss before sale. Buyer scenarios assume the full quantity was purchased before loss. Consumer budget and business freight are separate assumptions. Scenarios are temporary. Plan priorities match crop titles exactly, ignoring case, and compare markets across locations. Check distance, quality, grade and date before acting.
5. AI assistant supports English, Telugu, Hindi and Tamil. Try “Tomato price in Andhra Pradesh”, “What about 100 kg?” and “Compare tomato prices”. Answers use local intent matching, archive retrieval, guide topics and arithmetic. There is no paid generative model or live weather connection. Voice input is optional, requires permission and may use the browser provider's speech service. Review the transcript before submitting. Read-aloud depends on installed voices. Typed questions work without microphone access. Avoid sensitive voice content.
6. Use Marketplace, Orders, Activity and Profile to open the existing member marketplace, seller listings or buyer cart, order history, transaction receipts, notifications, addresses and eligible operator controls. Notifications refresh on market reload. Payments remain simulated.

## Data boundary

Only authenticated, account-bound, unsuspended sessions with valid CSRF can request the reference report. The Java endpoint refuses extra fields. A field allowlist imports the host's existing /opt/agri210c/.local/mandi-v81/report.json at first installation. No identity, demo history or other account's planner is included. National data is the archived V23.4 India series with 68 measures. Sources and licensing are in sources.html and the analytics panel. The deployed archive is a snapshot taken at installation. The offline fixture is excluded from server transfer. A missing or malformed host report stops installation.

Mandi values in the archive are rupees per quintal, numerically equal to paise per kg. The weekly baseline averages the four most recent qualifying weeks, using six to twelve consecutive weeks including at least two holdouts. The displayed historical mean absolute error is a backtest. Sparse data can suppress forecasts. Recommendations and forecasts are estimates.

## Optional controlled live test

    bash unified-v410/run.sh rehearsal controlled-window

This requires the existing V39 off-host key pair. Reserve a quiet window with no other shoppers. The command verifies the deployment and simulation guard, asks for the local export passphrase, creates four disposable member accounts and a member-visible QA listing, walks through two simulated orders and attempts cleanup. Anonymized transactions and a synthetic dispute can remain. On interruption check the printed QA account names and listing before retrying. The final sample is 18 page reads with three workers. This is a pilot check only. No real funds are used.

## Rollback

    bash unified-v410/run.sh rollback

Rollback removes the V41.0 service override and the matching additions to both demo templates. It leaves the V38.0, V40.8 or V40.9 member override in place. Member profiles, orders and previous program files stay on disk. Recheck both URLs after rollback. A demo template mismatch stops the change. The two service switches are sequential. If connectivity fails during the switch, run verify to inspect the result before retrying. A failed public check can leave the update installed. Use rollback if needed. Run verify again after the next planned cold start. Older version-specific verifiers may reject the changed templates.
