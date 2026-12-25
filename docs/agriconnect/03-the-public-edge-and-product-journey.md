# The public edge and product journey

## From a private system to a timed pilot
|Release|Change and operational lesson|
|---|---|
|V22.1–22.3|Elastic IP, DNS mappings, public HTTP and TLS ingress, Caddy and a preview page. Apex, www, app and auth have distinct route policies. Early preview deliberately kept login private.|
|V22.4–22.4.1|An isolated invite-only realm and Java portal enabled farmer, consumer and business flows. A launch timeout led to rollback and more explicit authentication checks.|
|V22.5–22.5.1|Startup recovery and bounded readiness. A running Redis container did not prove reporting dependencies were ready. A later boot passed on attempt three.|
|V22.6–22.6.1|Budget verification and credit reporting. The configured monthly warning thresholds are separate from the system shutdown timer.|
|V22.7–22.8|Four main PostgreSQL databases to a versioned vault, isolated restore drills, host health samples and an external observer. A warming state requires a later observation.|
|V23.1–23.5.1|Farmer, consumer and procurement dashboards, crop intelligence and branded login. Staging the Keycloak theme after the container was created required a later boot to mount it.|
|V23.6–23.9|Order views, discovery, cart, checkout, payment history and receipts for the demo experience. A screen showing success gives no evidence of bank settlement.|
|V23.10–23.13|Profile, preferences, activity, mobile navigation, consistency and accessibility polish. A visual review alone cannot certify accessibility.|


## Why the split matters

The landing page can be reachable while protected routes deliberately stay closed. A successful root page check is only the first layer. Verify the sign-in form, callback, role dashboard, private data access, transaction workflow and logout in order. The protected history response of 401 without a session is a successful negative check.

## Incident lesson

A new theme file on the host and an enabled launcher were insufficient. Comparing boot, container creation and installation times explained the missing mount. Record both desired configuration and effective runtime state after every rollout.

---

[Contents](README.md) · [Next chapter](04-intelligence-exchange-and-membership.md)
