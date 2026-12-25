# AgriConnect recovery branch

Read ACTIVE_RELEASE for the verified release directory. RELEASE-SHA256.json lists exact file hashes. Files under release-v420 are the original V42.0 member package. Other release folders are supporting versions and references, not proof that every older service matches production. The archive deliberately excludes user records, login secrets, database contents, market snapshots from the host and cloud credentials. Do not merge this independent branch into main by default.

## Restore on a clean computer

Use Git, Python 3.10 or newer and Java 21 with its compiler. From the root of a checkout run

    python3 -IB portable/member.py smoke

The script verifies the pinned Nimbus 10.11.1 jar from Maven Central. For offline use point NIMBUS_JAR at a separately saved copy with the matching SHA-256 digest. Keep Java and Python installers available offline too. Smoke compiles V42, serves the exact member page and assets on localhost port 18360, checks anonymous API denial, and exits. It does not test sign-in or restore user data. Check the active release's own build guide if a later release has replaced V42.

## Move the V42 member service to another Linux provider

1. Keep control of the existing domain. The Java issuer, callback, allowed origins, Keycloak clients and Caddy routes depend on app.agriconnectai.com and auth.agriconnectai.com. A new domain requires coordinated code and identity configuration changes.
2. On the new host use a dedicated unprivileged member service account. Set AGRI_HOME to a private persistent directory outside the checkout, mode 0700. Default is ~/.agriconnect-portable. Keep the deployment directory read-only. Provide Java 21, Python, Caddy and a compatible Keycloak with persistent PostgreSQL. Development testing used Keycloak 26.8.4. Bind its private HTTP endpoint to 127.0.0.1 port 18182, configure its public HTTPS hostname and trust forwarded headers only from the local proxy. Keep administration and database ports private.
3. For a new empty installation only, run python3 -IB portable/member.py init against that private Keycloak with a local administrator. This creates the agri-members realm and provisioner and writes the key into AGRI_HOME. If initialization fails inspect the realm and key before proceeding. Never run init over restored identity data.
4. For migration, restore the original Keycloak database preserving subject IDs and clients, the matching member-provision secret as AGRI_HOME/key and the member files as AGRI_HOME/members. Preserve private file modes. Verify backup completeness, operator assignment and access isolation on a separate host first. Creating fresh accounts with the same usernames will not reconnect the original subject IDs.
5. Supply AGRI_REPORT as the absolute path to a privately restored compatible mandi report for insights. Run python3 -IB portable/member.py run as a supervised service. This compiles and serves the member portal with simulated payments and an optional startup snapshot. The existing AWS market timer uses AWS-host-specific paths. Adapt those paths and the upstream importer separately.
6. Use portable/Caddyfile as a starting point after reviewing the routes. Validate local TLS, cookies, private endpoints, backups, merchant settings and the three role workflows before moving DNS. Test using an isolated environment and keep the old host available for rollback. This proxy covers the member portal and login resources only.

## Recovery boundaries

The full original microservice repository, ECR images, homepage, invite-only demo host, IAM, Kafka, Redis, live secrets and runtime state cannot be reconstructed from these packages alone. Preserve the main development branch and its dependencies too. Before AWS access ends, export the deployed container images with their digests and deployment definitions. Copy database dumps, the Keycloak database, encrypted member and demo exchange backups, relevant S3 objects, configuration and keys to independent encrypted storage. Keep recovery keys separately. Verify an isolated restore. Some backup scripts cover only one service. Never commit these archives, production records or credentials to Git.

Production cutover requires a successful data and identity restore, end-to-end tests, monitored service management and a rollback plan. See release-v420/SECURITY.md.

## Project documentation

[Open the AgriConnect AI handbook](docs/agriconnect/README.md)
