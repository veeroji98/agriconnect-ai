# V36.1 validation notes

Local development checks ran against Java 21, Nimbus 10.11.1, Keycloak 26.8.4 with a temporary development H2 store, and Caddy 2.10.2. The distribution uses the dependencies already on the host. It does not download these components.

* Fresh realm initialization and repeat configuration passed. The admin API client requires the kc-admin-api scope plus the member realm manage-users permission.
* The HTTP integration test covered enrollment, authorization code exchange, replay rejection, saved preferences after Java restart, original password refusal on mismatch, migration with matching credentials and deletion.
* A 375 px Chromium test exercised creation, login, onboarding, sign-out, another login, profile continuity and deletion through local HTTPS Caddy. The harness routed browser requests locally, copied cookies and followed the returned redirect targets with a test adapter. This is separate from the unmodified live browser test.
* Unit checks simulate installation, upgrade, reboot, cutoff and closure. The application database, systemd startup on the real host, private credentials, deployed S3 backup contents and live domains require independent verification. The automated browser command does not reboot the instance.

The member realm uses the standard Keycloak form. No demo theme or role bindings are imported.
