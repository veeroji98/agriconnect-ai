V23.5.1 adds a read-only diagnose command and safe failure messages. No change to the 20-minute minimum.

# AgriConnect AI V23.5 | Sign-in

Run from the AgriConnect project root on your Mac. Keep the original portal-v2110c, boot-v225, boot-v2251, farmer-v231, consumer-v232 and business-v233 directories. V23.4 uses its own insights template and stays in place. The commands use the agri-deployer profile and the existing Mumbai demo instance.

## Preview

Open login-v2351/preview.html directly for an offline two-screen illustration. The second screen approximates the inherited Keycloak layout. All inputs are disabled and no credentials are needed.

    bash login-v2351/run.sh test
    bash login-v2351/run.sh preview

## Release

Use a running healthy demo with V22.5.1 installed and at least 20 minutes remaining on its original timer. Save work and finish pending reviews first. A changed template restarts agri224.service, ending current portal sessions. This does not recreate Keycloak.

    bash login-v2351/run.sh deploy && bash login-v2351/run.sh verify

The welcome screen replaces the original sign-in panel on the public portal and the source used for future boots. The private portal picks up the template on its next restart. The native login POST, Java code, account bindings, client, cookies and role dashboards remain unchanged. The portal accepts no passwords. Enter credentials only on auth.agriconnectai.com.

The installer adds a systemd override named 60-login235.conf. It retains the V22.5.1 integrity check, checks the new files, then runs the same startup script with a demo-only loginTheme setting and read-only Docker theme mount. The original startup files stay in place. Keycloak inherits its own forms and validation messages. No new containers, AWS resources, scheduled jobs, permissions or network routes are added.

## After the next normal EC2 start

Allow startup to finish. An already active demo keeps its existing Keycloak theme. The verify command distinguishes staging from activation. The following stricter check requires the CSS on all three sign-in flows and downloads it over verified HTTPS.

    bash login-v2351/run.sh check-theme

Open https://app.agriconnectai.com/auth/ in a private window. Check the welcome screen, password visibility control if present, keyboard focus and dashboard. The demo recreates passwords on a fresh start. Use the existing clipboard helper with farmer, consumer or business.

    bash boot-v225/run.sh farmer

## Rollback

    bash login-v2351/run.sh rollback

The previous portal returns immediately on a healthy running demo. The previous Keycloak theme returns on the next fresh start. The override is removed. Inactive theme assets stay on disk to avoid breaking a running mount. Roll back before replacing V22.5.1 or reverting earlier dashboard templates. If the public route failed to start, rollback can restore the persistent template and remove the override while the host is running. Then run bash boot-v2251/run.sh activate and verify the demo. A failed external check after deploy does not automatically revert the change. Unknown templates and startup overrides are refused.
