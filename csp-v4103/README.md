# AgriConnect V41.0.3 demo report access

Keep unified-v410 and qa-v4101 installed. Extract alongside them on your Mac. Run during a quiet window with at least 30 minutes remaining. No new services, restart of EC2, real payments or timer changes. Existing metered use continues.

    bash csp-v4103/run.sh diagnose &&
    bash csp-v4103/run.sh deploy &&
    bash csp-v4103/run.sh verify &&
    bash qa-v4101/run.sh probe

The Java patch appends one connect-src directive to the nonce-bearing signed-in demo dashboard. The allowed destinations are https://app.agriconnectai.com/auth/quotes and https://app.agriconnectai.com/auth/outlook. Existing authentication and role checks still apply. Anonymous sign-in and member pages remain unchanged. The probe can print “connect-src self False none False” because exact paths are used. Look for HTTP 200 on both reports, an answer, then successful logout.

The tool checks the original and boot-generated sources, recompiles against the current classes, refuses class drift and updates the startup source and the running copy. Deployment restarts agri224.service, ending demo sessions. It verifies all three authenticated dashboard headers through the existing role checks. An internal verification failure triggers restoration. If communication is interrupted, run verify first. If the separate browser test fails, the patch can still be installed. Recheck after your next planned cold start.

Before removing V41, or to reverse this update only, run

    bash csp-v4103/run.sh rollback

This restores the earlier default for dashboard connections and restarts the demo service. The initial assistant problem may return.

After a passing probe, use bash qa-v4101/run.sh simulated-orders only in a controlled test window. See qa-v4101/README.md for credentials, backup prerequisites and QA data retention. This update does not itself run the order tests.

Local validation included Java 21 compilation against reconstructed V24.0.1 session-aware Portal.java and its HTTPS adaptation, browser fixtures for all three roles with CSP enforcement and unrelated request denial, and simulated rollback. AWS verification is still required.
