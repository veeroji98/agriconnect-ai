# V39.0.1 operator helper
Use from the existing project root alongside pilot-v390 and release-v380. The portal code stays unchanged. Use the existing V35 Playwright environment on your Mac.

- bash admin-v3901/run.sh test runs Chromium against local V38 files and simulated browser redirects. The sign-in instructions during this automated test need no action.
- bash admin-v3901/run.sh status checks for the operator configuration file via SSM. File presence alone does not prove the account is active.
- bash admin-v3901/run.sh login opens a fresh browser session for an optional login-only check.
- bash admin-v3901/run.sh admin runs the unchanged V39 audit first. In the new Chromium window click Sign in with Keycloak, use a dedicated account, save any preferences and wait. Do not close the window or switch to Safari. The script opens Marketplace and closes the first context once it reads your member ID. Confirm only the intended account in Terminal. GRANT can restart the member service and interrupt sessions. Sign in again as the same account when asked.
- bash admin-v3901/run.sh verify checks that the signed-in account has a visible administrator panel. It cannot grant privileges.

If already assigned, verify first. Never remove a working assignment just to retry. Keep usernames, passwords, browser URLs and session data private. If a check fails share only the CHECK and STOP labels. The two-hour shutdown and 20-minute deployment guard are unchanged.
