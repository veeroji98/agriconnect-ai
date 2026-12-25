# Operations and incident response

## Routine health check from the full Mac checkout

Run these checks in order during a planned window. Some supporting folders are absent from the portable source snapshot. A stopped demo is an expected cost control. Starting it consumes metered time. Never replace a normal stop with termination.

    bash boot-v225/run.sh usage
    bash boot-v225/run.sh status
    bash boot-v225/run.sh verify
    bash backup-v227/run.sh status
    bash monitor-v228/run.sh verify

A successful boot test exercises the invite-only experience. For member checks, review the release hook before using bash release-v420/run.sh verify. An enrolled hook publishes after success. Record the branch tip and test result separately.

## What the alarms mean

The host samples resources and services. Every five minutes an external observer evaluates state, heartbeat and HTTPS probes. The design allows a 15-minute warm-up and regards a heartbeat over 10 minutes old as stale during running checks. Two consecutive unhealthy evaluations open an incident. A healthy observation signals recovery. Stopped hosts are skipped, which can hide an unexpected outage.

|Signal|Immediate action|
|---|---|
|SSM failed|Check power state, uptime, timer, command status and permission detail. Exit code 1 alone is ambiguous. Do not grant broad access or expose stderr publicly.|
|Private preview after boot|Check reports, identity readiness and pinned containers. Allow bounded retries. Keep the demo route closed on failure.|
|Backup stale after restart|Compare newest object time and next scheduled run. Confirm a new successful archive before dismissing the alert.|
|Portal loads, assistant empty|Check protected report response, session expiry, browser policy and report availability. Do not loosen all content restrictions.|
|Payment timeout|Freeze the uncertain attempt. Look up the original reference and reconcile before accepting another operation.|


## Incident record

Record first symptom and timezone, affected roles, last verified change, timeline, decision owner, customer impact, rollback, recovery evidence and prevention test. Separate observed symptoms from hypotheses. Remove identifiers before sharing.

---

[Contents](README.md) · [Next chapter](17-recovery-boundaries-and-backup-layers.md)
