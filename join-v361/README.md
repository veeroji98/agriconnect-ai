# AgriConnect AI V36.1 · Persistent member identity

Use the Mac project root. This release targets the existing Mumbai host and its V21.10b private Keycloak, V22.5+ startup, V22.7 backup, V22.8 monitor, Java 21 and existing Nimbus JAR. Deploy works during the V36.0.1 window or after a normal boot with that route absent. No additional cloud service, image pull, DNS, IAM permission, subscription, SMS, email or EC2 start. Standard compute, traffic and backup storage billing still apply. Keep the existing shutdown schedule.

## Preflight and deployment

    export AGRI_PROFILE=agri-deployer
    bash join-v361/run.sh test
    bash backup-v227/run.sh status
    bash monitor-v228/run.sh verify
    bash join-v361/run.sh diagnose
    bash join-v361/run.sh deploy
    bash join-v361/run.sh verify

Stop at any failure. Confirm a fresh successful PostgreSQL archive before deploying. Allow at least twenty minutes on the timer. Avoid active sign-ups during the upgrade. The member Java process changes and Caddy briefly restarts. Test and diagnose do not create a realm. Deploy uses the private instance's existing local bootstrap admin to create a separate agri-members realm and set up a client for managing users in that realm. It never sends admin credentials to the Mac. If the bootstrap account was retired, stop and arrange a reviewed realm import. Do not enable the public administration console.

The member client uses authorization code, PKCE S256, state, nonce, a single HTTPS callback and signed ID tokens. A separate service client has manage-users in agri-members and no interactive sign-in. Its secret is held in /etc/agri361/key and passed with systemd LoadCredential. Only three member sign-in paths are routed to the private identity service. The existing demo supplies version-matched public theme assets. Caddy terminates TLS. Internal requests use the host's private container network.

## User journey

Open https://app.agriconnectai.com/join/ in a fresh window. A first-time user registers, then selects Sign in with Keycloak. An existing V36.0 or V36.0.1 user selects Upgrade a V36.0 account, confirms consent, enters the original username and passphrase once and signs in through Keycloak. The profile keeps its preferences and replaces its previous password verifier with a subject binding. No automatic matching by username. Upgraded profiles cannot use V36.0 password sign-in. Portal sign-out clears the local session and requests Keycloak logout using the server-held refresh token. Every new sign-in requires a fresh Keycloak login. This is not global SSO logout.

Optional live test with the installed V35 Playwright environment

    bash join-v361/run.sh browser

This creates a disposable public member, signs in twice, checks a saved preference and deletes the account. A failed run may leave a QA profile. Keep the generated QA username for cleanup. Never post passwords, command payloads, private URLs or tokens. The checker does not create orders or grant marketplace roles.

## Persistence and recovery

Credentials live in agri_kc210b in the existing PostgreSQL database. A successful subsequent V22.7 backup includes that database. Local subject bindings and preferences stay in /var/lib/agri360/members. These files, /etc/agri361/key and deployment files are outside the database dumps. The pilot does not provide full disaster recovery. A crash between a Keycloak user operation and a file update can require manual reconciliation. Never relink by username alone. The 100-profile pilot limit remains. No verified email, password recovery, trading or live payment privileges are added. The placeholder address is internal and unverified.

After a successful demo startup the enabled agri361-boot unit discovers the current Keycloak IP and restores the temporary proxy route and member service. It never powers up EC2. Verify after the next normal start and sign in with the same account. Do not deploy the older member package over V36.1.

    bash join-v361/run.sh rollback

Rollback disables the member boot unit, removes the member route and stops the new member service. It leaves the database, service client, secret, installed files and profiles intact. A subsequent deploy reuses them. It does not undo user migrations. If edge configuration has drifted the command stops for review. Check the demo separately using bash monitor-v228/run.sh verify.
