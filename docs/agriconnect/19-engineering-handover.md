# Engineering handover

## Source reading order

Paths refer to release folders in the development checkout or verified-source package. The Mac recovery and publication helpers are separate local packages. Check the remote manifest before relying on a path.

|Start here|What to inspect|
|---|---|
|release-v420/Join.java|Lines 28–108 identity, 143 onward plans, 183 onward Market, 254 onward activity, 365 onward provider, 470 onward basket, 660 onward persistence, 703 onward HTTP. Line numbers refer to the reviewed V42 snapshot.|
|release-v420/web/ui.js|Trace actions from the forms. Compare trend40 and estimate42. Inspect signals42 match selection and speech fallbacks.|
|release-v420/reports.py and feed.py|Allowed fields, size checks, date regression, last-good publication and locking.|
|release-v420/host.py and launch.py|Baseline checks, compile, overrides and startup. Read schedule.py before touching timers.|
|release-v420/qa and tests.py|Session and market scenarios. Review race_test.py, browser40.py, test420.py and gateway_test.py for negative cases.|
|java-v3411 and verify-v3504|Demo integration and regression tooling. Look at the separate SQLite worker before changing member storage.|
|join-v361 and boot-v225|Provisioning and startup dependencies. The platform boot version and member product version advance independently.|
|portable/member.py|Build and launch a member-only recovery process. Smoke does not authenticate real users.|
|git-v421/sync.py and rescue-v4221|Source manifest publishing and encrypted data recovery live on the operator Mac.|


## Local development

Use Java 21 and Python 3.10 or newer, with the reviewed Nimbus dependency. From the source snapshot run python3 -IB portable/member.py smoke. The first run may need dependency download. For V42 regression use bash release-v420/run.sh test in the full development checkout with its Playwright environment and prerequisites.

A development smoke pass covers a much smaller surface than the hosted application. Bring up isolated identity, service and proxy dependencies before attempting a complete sign-in. Keep fixture accounts and credentials separate from member data.

---

[Contents](README.md) · [Next chapter](20-release-engineering-and-test-evidence.md)
