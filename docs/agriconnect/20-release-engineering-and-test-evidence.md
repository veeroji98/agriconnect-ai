# Release engineering and test evidence

## Promotion checklist

Pin reviewed sources, compare dependency hashes, compile from a fresh checkout and run local tests. Exercise fixture roles at narrow and wide viewport sizes. Take a verified backup, ensure sufficient uptime remains and confirm the prior override. Use the V42 release runner's deploy, schedule and verify actions in order only for an approved change.

A post-switch failure can leave new code active. Inspect the actual service and route. The reviewed rollback path removes matching V42 timer configuration and returns to V41. Verify V41 afterwards. A rollback of code cannot reverse orders. Rehearse forward-compatible schema changes and data repair before future migrations.

## Evidence matrix
|Layer|Evidence available|What would close the gap|
|---|---|---|
|Local browser|Six member and three demo role/viewport combinations in V42 results|Safari, physical phones, slow links, keyboard and screen readers|
|Member flow|Two recorded local four-account runs, plus operator-reported V42 controlled rehearsal|Redacted end-to-end results tied to a remote commit and a clean restart|
|Concurrency|Synthetic last-stock, duplicate payment and refund checks|Multiple processes against a transactional store under load|
|Payment provider|Local synthetic adapter tests and a sandbox command|External sandbox receipts, event replay, refunds, reconciliation and settlement sign-off|
|Backup|Earlier partial drills and six fresh dump preparations|Full snapshot, decrypt, separate-machine recovery and service proof|


## Git and change control

V42.1 rebuilds the deployed tree from pinned sources and compares it with RELEASE-SHA256.json. Unlisted files can block the next sync. Enroll documentation in that manifest. Keep docs-only changes separate from claims of a new deployment. A commit hash proves which bytes were published. It cannot establish who is running those bytes.

Release record template — version, parent commit, candidate digest, reviewer, environment, test data scope, pass/fail evidence, deployment time, rollback result, known issues and next owner. Keep sensitive logs out of Git.

---

[Contents](README.md) · [Next chapter](21-performance-and-capacity-planning.md)
