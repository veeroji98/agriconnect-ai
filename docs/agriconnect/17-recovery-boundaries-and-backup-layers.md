# Recovery boundaries and backup layers

![Recovery boundaries and backup layers](diagrams/recovery.png)

## Three different recovery products

V22.7 copies four main PostgreSQL databases to a versioned S3 prefix with a configured seven-day expiration policy. V38 handles member files. V35 covers the demo SQLite exchange. Verify lifecycle behavior for noncurrent versions separately. An isolated test that restores a single layer cannot certify a complete system.

V42.2.1 uses an SSM port forward and short-lived loopback exporter with mutual TLS. The Mac checks stream hashes, encrypts using the recovery certificate and reuses completed images and unchanged objects. The exporter accepts the main four databases and the demo cluster with one or two databases. The demo default postgres is saved as demo_postgres.dump to avoid a name collision.

## What remains outside the snapshot

The S3 mode covers current matching pg227 archives. It does not clone unrelated buckets, historical versions, registry history, an entire OS, broker logs, Redis memory or all deployment infrastructure. Role exports omit passwords. Capture separately reviewed runtime settings and secret recovery procedures. A per-database dump and stable member-file check cannot guarantee a common point in time across systems.

---

[Contents](README.md) · [Next chapter](18-restore-runbook-and-acceptance.md)
