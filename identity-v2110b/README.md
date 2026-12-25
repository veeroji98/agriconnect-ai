# V21.10b | Private Keycloak rehearsal for the existing EC2 demo

This step does not publish a website or change security group rules. It stages a fresh agri-v13 realm with isolated synthetic accounts, not a copy of any personal profile. Registration is off. The browser origin and callback expect the future loopback portal at ports 18180 and 18130. No ports are mapped now. No actual browser session or marketplace permissions are granted by this test.

## Mac

From ~/Developer/agriconnect-ai run bash identity-v2110b/run.sh send. The local checks use mock tokens and a temporary local HTTP server. Review the code before transferring. Paste the short source blocks one by one into the existing EC2 Session Manager shell. After PASS for each part, press Return on the Mac. Use r to retry or q to pause. Resume via bash identity-v2110b/run.sh resume. Only code is transferred. The final confirmation is PASS transfer complete.

## EC2

Check sudo systemctl list-timers agri-stop.timer first. Allow at least 15 minutes. If the machine has stopped, start it in EC2, reconnect, run sudo python3 /opt/agri219/host.py up and verify the reports again. A normal reboot retains the EC2 disk. Do not terminate this instance.

After transfer run sudo python3 /opt/agri219/identity/identity.py up. This requires the existing V21.9 host and V21.10a current.json. The script pulls quay.io/keycloak/keycloak:26.8.4 from the public registry on first use and saves its digest for reuse. The new image is outside the prior ECR checks. It creates a private internal Docker bridge agri210b-id, attaches the existing agri-db container to that additional network and creates a dedicated agri_kc210b login and database. It starts agri210b-keycloak with a 1400 MiB container limit, local cache and internal HTTP. No host port, TLS endpoint, public administrator account or automatic app access is provided. Demo passwords, service credentials and the import file stay on the instance. Root and Docker administrators can access them. Do not share raw docker inspect output or the identity state folder.

Up includes readiness, discovery, simulated browser sign-ins for all three roles via S256, identity and role consistency and attempted code reuse. The test parses direct token responses for diagnostics only. It does not verify token signatures or authorize actions. The Java portal must independently verify signatures and permissions when integrated. For a repeat test run sudo python3 /opt/agri219/identity/identity.py verify. To stop only Keycloak run sudo python3 /opt/agri219/identity/identity.py stop. Start again with up. The V21.9 stop command does not stop this separate container. If startup fails, partial state can remain. Preserve the identity folder and database together. Do not remove the database, credentials, network or existing containers to retry. Stop EC2 when done. Its existing guest timer remains unchanged and disk charges continue.
