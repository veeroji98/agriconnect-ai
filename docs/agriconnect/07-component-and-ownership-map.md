# Component and ownership map

|Component|Responsibility and failure boundary|
|---|---|
|DNS and Caddy|Apex serves the landing page. www redirects. app hosts the portals. auth exposes selected Keycloak paths. Test TLS names and allowed routes independently.|
|Member service|Java 21 Join.java serves HTML, CSS, JavaScript, callback and form actions on loopback. In-memory flows and sessions die on restart. Private files persist independently.|
|Invite-only portal|A separate Java portal uses the demo realm. Its Field exchange launches an isolated Python process for each local SQLite request. This isolates worker failures but adds process startup and disk costs.|
|Shared infrastructure|Main PostgreSQL includes application and persistent identity databases. A separate demo PostgreSQL container backs the demo identity service. The temporary demo lifecycle differs from member recovery.|
|Original services|API, gateway, inventory, orders, payment, relay, consumer and analytics make up the eight application containers. Redis and a Kafka broker support the older service stack. Container presence alone does not establish a V42 checkout dependency.|
|Host services|Startup, edge, portal, member service, market update, monitoring, backup and shutdown units operate outside the 14-container count.|
|Operator Mac|Runs local tests, browser automation, AWS CLI and SSM workflows, source publishing and recovery. A sleeping laptop can miss scheduled copies.|
|External observer|A host heartbeat feeds Systems Manager parameters. A scheduled Lambda evaluates host state and heartbeat and can notify via SNS. Confirm delivery separately.|


## Counting resources

Eight application containers plus main PostgreSQL, primary Keycloak, Redis and Kafka yield twelve. Adding demo PostgreSQL and demo Keycloak yields fourteen. Image inventory deduplicates by image ID, so the measured twelve images need not match the number of containers. Monitoring, registry and object storage have lifecycles independent of EC2 shutdown.

## Failure domains

A proxy outage can affect both portals. A broken demo realm can spare members. Loss of the shared host can affect everything local, including local recovery copies. A green external observer cannot prove that a customer can receive an order. Pair it with a synthetic transaction in an isolated account.

---

[Contents](README.md) · [Next chapter](08-identity-and-trust-boundaries.md)
