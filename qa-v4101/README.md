# V41.0.1 test runner

Run bash qa-v4101/run.sh probe first. This signs into the farmer demo, opens Ask AI, submits a fixed irrigation question, checks the answer, closes the panel and checks logout. The probe does not change the service or create orders. It requires a running host. An assistant failure triggers a best-effort logout. Output excludes private URLs, report contents, credentials and CSP nonces.

A blocked connect-src plus unavailable reports indicates a browser policy restriction. HTTP 401 indicates missing authentication on the request. If the report endpoints return 200 but the field never appears, check the payload schema and client initialization. The probe never changes browser policy or skips the assistant.

# AgriConnect V41.0 live verification

Extract alongside unified-v410 on your Mac. Keep the original portal-v2110c, V35 Playwright environment, V35 exchange, e2e-v3411, V39 export keys and pilot-v390, V36.1, boot and monitoring packages. Use a quiet, healthy running window with 30 minutes or more remaining. No restart, redeployment, timer extension, real payment or new AWS resource is requested. Normal metered usage can still apply.

After a passing probe, run one mode from the project root.

- bash qa-v4101/run.sh check runs V41 verification, checks simulation mode and opens separate Chromium sessions for the three demo roles. It uses the existing V35.0.4 invitation helper via AWS SSM and checks the assistant and five exchange views at three widths. It does not create orders or public accounts.
- bash qa-v4101/run.sh simulated-orders includes check, then the existing demo transaction tests and the V41 controlled public rehearsal. Use only with permission to create visible QA listings. It requests the V39 backup passphrase locally. It creates four temporary public identities, exercises two simulated public purchases and attempts to delete those identities. Test transactions, a synthetic dispute and backup data may remain. If interrupted, check the printed QA label and temporary accounts before rerunning. Avoid concurrent tests or real shoppers.

A STOP or nonzero exit means incomplete. Do not send passwords, backup passphrases, private URLs or invitation data to chat. The complete run ends with PASS V41 demo and public order suites.

Local validation during this run used the V41 code with synthetic identities. The public rehearsal used Java, Keycloak and Caddy on loopback, with browser redirects and cookies handled by the local test adapter. Demo dashboard tests used the original V23.13 preview with V41 additions and fixture data. Full authenticated live verification is pending.
