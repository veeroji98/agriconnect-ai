# Domain model and storage

![Domain model and storage](diagrams/domain.png)

## Where to look

The member account file maps a username to an identity subject. Subject-scoped files include plans, profiles, blocked markers, seen cursors and recovery digests. Buyer carts are split by subject and view. The account lookup scans files during callback. That is affordable under the pilot cap and a poor path for mass sign-in.

market363.tsv contains lots and orders. simulation365.tsv records simulated payment transitions. activity380.tsv records activity such as dispatch and review. Reconstruct projected balances from validated records. These are sensitive business records. Do not attach them to issues.

## Identity survival

Restoring a fresh Keycloak user with the same display name produces a different subject. Restore identity data with the original issuer, subject mapping and matching provisioning configuration. For an intentional realm move, design an audited mapping from the old issuer and subject to the new identity, check for collisions and rehearse rollback.

---

[Contents](README.md) · [Next chapter](11-checkout-and-the-last-kilogram.md)
