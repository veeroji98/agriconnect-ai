# Security and privacy review

## Threats at each boundary
|Risk|Pilot control|Evidence still needed|
|---|---|---|
|Cross-account access|Subject lookup, party checks, role-specific records, owner-only mutations|Run two same-role accounts plus an unrelated operator on every endpoint. Test account replacement.|
|Sign-in replay|One-time flow, state, nonce, PKCE, expiry and verified identity claims|Exercise clock drift, signing key rotation, provider downtime and repeated callbacks.|
|Cross-site mutation|Origin, custom header, form type, session CSRF and Fetch Metadata checks|Test actual proxy headers, unexpected origins, preflight policy and invalid CSRF on every mutation.|
|Abusive signup|Body bounds, attempt windows and account caps|Measure legitimate shared-IP users, enforce durable limits before replicas and alert on spikes.|
|Operator misuse|Explicit subject assignment and dispute participation restrictions|Require MFA, periodic access review, logged changes and separation of payout authority.|
|Sensitive data leakage|Scoped projections, restricted routes, private file modes and encrypted export|Review browser caches, logs, backup retention, third-party speech and staff access.|


## Recovery and deletion

A new code stores a digest on disk. Code consumption, identity logout and password change cross different systems. A consumed code followed by a failed password change needs assisted recovery. Issue a replacement only after verified identity checks. Validate active session invalidation.

Account closure may anonymize records and leave transaction history. Inventory usernames, profiles, address details, plans, commerce history, identity data, browser speech, logs and all backup copies. Assign a purpose, owner, visibility, retention window and deletion process to each. After a restore, reconcile previous deletions and suspensions before admitting traffic.

## Review before publishing

Do not commit certificates with private keys, local databases, member exports, access tokens, client secrets, login URLs with queries, production screenshots or cloud account details. Store operating procedures separately from emergency credentials. Use test identities for demos. Recheck IAM, dependency provenance, proxy policy, logging and privacy obligations with qualified reviewers before commerce.

---

[Contents](README.md) · [Next chapter](16-operations-and-incident-response.md)
