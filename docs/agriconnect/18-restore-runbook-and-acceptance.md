# Restore runbook and acceptance

## Before the incident

Use a quiet window, preferably with an hour left. The exporter rejects starts with under twenty minutes remaining and runs for at most fifty minutes. Keep the original key directory and passphrase in separate protected locations. Verify available storage and the Docker context. The Mac schedule polls about every fifteen minutes while awake and logged in and attempts once per eligible host launch. A failed scheduled attempt needs manual attention.

    bash rescue-v4221/run.sh diagnose
    caffeinate -i bash rescue-v4221/run.sh backup s3
    bash rescue-v4221/run.sh verify
    bash rescue-v4221/run.sh drill
    bash rescue-v4221/run.sh database-drill

Stop on any failure. Diagnose discards a temporary archive. Verify checks ciphertext. Drill checks decrypted contents. The database drill loads the saved image and imports into an isolated PostgreSQL container without original ownership or grants. It checks both identity realms. Keep the manifest and object cache together. Test key recovery on a different machine.

## Rehearse loss of AWS access

1. Freeze writes. Record a UTC cutoff and known synthetic orders, stock, account mappings and totals. Take a final copy and confirm it decrypts. Keep the old system intact and isolated.

2. On a clean offline test target, restore main and demo clusters separately. Review role scripts and issue fresh credentials. Restore realm keys and subjects, the matching member provisioning key, account files, exchange database and approved market snapshot. Never initialize a fresh realm over a restore.

3. Load verified images. Recreate private networks, volumes, configuration and service supervision from reviewed definitions. Replace cloud-only dependencies. Reconcile broker offsets, pending events and derived caches deliberately. Check DNS, issuer, proxy, redirect and cookie settings in isolation.

4. Compare counts and ledger totals. Sign in as two farmers and unrelated buyers. Test ownership, cancellation, dispatch, restore of suspended accounts and logout. Record the newest recovered transaction and time to verified service. Get owner approval before cutover. Keep exactly one writable origin and a tested route back.

The latest evidence has no full independent restore. Recovery point and recovery time remain unmeasured.

---

[Contents](README.md) · [Next chapter](19-engineering-handover.md)
