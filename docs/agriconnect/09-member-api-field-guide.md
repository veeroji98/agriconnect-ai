# Member API field guide

## Contract at the Java boundary

GET /join/ and its ui.js and ui.css load the shell. GET /join/callback handles the authorization response. POST /join/api is a form dispatcher. It expects the configured Origin, X-Join set to 1 and exactly application/x-www-form-urlencoded. A conflicting Sec-Fetch-Site is refused. The request body is limited to 2,048 bytes.

|Action family|What to trace|
|---|---|
|begin, register, recover|Start a login, provision an account or use a recovery code. Use the UI for secrets. Check for an incomplete provisioning record after an interruption.|
|me, save, profile, newCode|Read session and preference context, update preferences or private details and issue a replacement recovery code. Treat all responses as sensitive.|
|board, put, erase, step|Operate on a role-specific plan. Refresh revisions after a conflict. A plan is private until deliberately published.|
|market, publish, close, reserve|Read a filtered view or change availability. The server checks role, owner, listing state and revision.|
|cartSet, drop, checkout|Edit a private cart, remove a line or validate and submit the whole cart.|
|accept, cancel, dispatch, route, receive|Apply participant and state guards. Preserve the distinction between status and delivery activity.|
|pay, decline, receipt, refund|Exercise simulated money flows. gateway and recheck are guarded external paths.|
|rate, dispute, resolve, readAll|Publish a verified review, raise an issue, record operator resolution or update the read cursor.|
|insights408, stamp420|Read filtered data or its change indicator. Both require a session and CSRF.|
|suspend, resume, delete, logout|Apply administrative or account lifecycle controls. Test revocation separately from display changes.|


## Example without personal data

For a cart edit, send action=cartSet, csrf, view, id, rev and kg. Supply the cart version as rev and the lot ID as id. Use the browser's current values. Parse the returned tab-delimited market projection. A 409 requires a fresh view and explicit user review. Never loop retries on a stale revision.

---

[Contents](README.md) · [Next chapter](10-domain-model-and-storage.md)
