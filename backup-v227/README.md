# AgriConnect V22.7 • PostgreSQL backup and recovery drill

Use the existing Mac checkout with portal-v2110c/mac.py and an authenticated agri-deployer CLI profile. Keep the existing EC2 host running during setup. The backup uses the instance role, not a stored AWS key. Preflight checks the target and reads the database inventory through SSM. It does not export data.

## Provision once

    cd ~/Developer/agriconnect-ai
    bash backup-v227/run.sh test
    bash backup-v227/run.sh preflight

Use the RuntimeRoleName printed by preflight. The instance profile name is different. In the AgriConnect account ending 3857, as a CloudFormation administrator in Mumbai (ap-south-1), create a standard stack from backup-v227/AgriBackup227.json. Name it AgriConnectBackup227 and enter that role name. Check that the inline policy name AgriConnectBackup227 is unused on the role. Review and acknowledge the named IAM resources. This creates a private, TLS-only S3 bucket with AES256 server-side encryption and versioning. The role gains put/get/get-version access under pg227/, prefix listing and bucket protection reads. It receives no delete permission. Anyone able to run shell commands as this host can access these sensitive backups. Keep SSM access restricted.

Wait for CREATE_COMPLETE and allow 15 minutes for first-time S3 versioning propagation. Have at least 20 minutes remaining in the current demo window. If necessary use the next window. Do not extend the existing timer.

    bash backup-v227/run.sh install &&
    bash backup-v227/run.sh status &&
    bash backup-v227/run.sh drill

Install first creates and verifies one real backup, then enables agri227.timer. A repeated install creates another backup. Files that differ are refused. Verify the last line says the temporary database was removed. If installation fails, check the first STOP line and CloudFormation Events. Do not paste dumps, keys, raw logs or secrets. If the lock is busy, let the running job finish before retrying.

## Operations

The timer runs 12 minutes after activation and every 45 minutes afterward, normally near minutes 12, 57 and 102 of a two-hour boot. Jobs skip no safety checks. They refuse to begin after minute 105. There are no jobs when EC2 is stopped. Confirm scheduled execution after 12–15 minutes by checking that status shows a newer archive, an active timer and a successful service result. A successful manual backup alone does not validate scheduling.

    bash backup-v227/run.sh status
    bash backup-v227/run.sh backup
    bash backup-v227/run.sh verify
    bash backup-v227/run.sh drill
    bash backup-v227/run.sh costs

Use backup on demand before changes. Verify reads the latest current archive and checks its S3 checksum, ZIP contents and PostgreSQL catalogs. Drill additionally restores it to an isolated temporary PostgreSQL 16 container with no network, no published ports and no live volume. It checks for app and identity tables, then removes that specific test container. No application credentials are needed. Temporary data uses RAM. Normal cleanup runs on errors. If interrupted by host failure, inspect any agri227-test-* leftovers before repeating. Never delete agri-db. Backups above 96 MiB or a test database exceeding the 256 MiB data mount need a capacity review.

Costs uses the existing V22.6.1 account budget, not a dedicated S3 bill. Status shows current object count and size only. Use Billing > Bills > Amazon S3 for service charges. Storage, versions and requests can consume credits. The seven-day current-object expiration creates a delete marker. Prior versions expire seven days after becoming noncurrent. Cleanup is asynchronous. Long shutdowns can therefore leave no current backups and eventually no recoverable versions. Preserve a separate protected copy before extended shutdowns. Versioning is not immutable storage.

## What is covered

Each archive contains four independent PostgreSQL 16 custom dumps of postgres, agriconnect_v2, agri219 and agri_kc210b. Each database has its own consistent point in time. No cross-database atomic snapshot is claimed. Private identity data is sensitive. The temporary agri224-db is recreated at startup and excluded. This does not back up PostgreSQL global roles or passwords, host secrets, filesystem drafts, report files, Kafka, Redis, temporary demo sessions or deployment configuration. Keep a separate secure recovery plan for those. No automatic production overwrite or traffic switch is provided.

## Recovery if the host is lost

1. In S3 in Mumbai open agri-pg227-965952693857-ap-south-1/pg227/ as an authorized recovery operator. Choose a known good timestamp. Enable Show versions to find an older version if needed. Record its exact version ID and SHA-256 checksum. Download privately onto a trusted encrypted recovery machine. Compare the base64 checksum with openssl dgst -sha256 -binary ARCHIVE.zip | openssl base64 -A before opening it. A checksum checks integrity, not provenance.
2. Use only a trusted archive. PostgreSQL restores can execute code from the source. In a separate disposable environment without live credentials or network access inspect the ZIP for exactly four expected .dump files and run pg_restore --list on each. Use a fresh PostgreSQL 16 cluster with a clean postgres database and create the three other empty databases. As the isolated administrator run pg_restore --exit-on-error --no-owner --no-acl -d agri219 agri219.dump and repeat with each matching database name. Never target a production connection. Do not use --clean.
3. Validate row counts, constraints and application records against a known baseline. Rebuild the application roles, grants, correct ownership and matching secrets separately before integration testing. Test identity bindings, login, orders and inventory in isolation. Plan a reviewed cutover and keep the original recovery copy.

## Disable

    bash backup-v227/run.sh disable

This stops future schedules only. In-flight backups may finish. Removing the CloudFormation stack removes the inline access policy and TLS bucket policy but retains the bucket with its lifecycle. To maintain TLS enforcement leave the stack in place. Deleting the stack does not end storage charges. Avoid deleting or reusing the retained bucket without a recovery review.
