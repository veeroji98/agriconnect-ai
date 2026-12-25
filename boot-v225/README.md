# AgriConnect V22.5 | Automatic recovery for the timed AWS demo

This is a boot installer for the existing AgriConnectRuntime218 instance in Mumbai. It does not provision new infrastructure, add permissions or firewall rules, remove the two-hour timer, or power the instance back on after a scheduled stop. The website stays offline while EC2 is stopped. Automatic startup runs when the instance next boots.

## Install once

Keep portal-v2110c, launch-v2241, edge-v223 and boot-v225 together in the Mac repository. Use an authenticated agri-deployer profile. Stop any concurrent release work. If the demo is live, finish saving drafts before installation. The installer snapshots existing public drafts once. Draft changes made during the rest of the old session will not transfer. No passwords are copied to persistent storage by this installer.

    cd ~/Developer/agriconnect-ai
    bash boot-v225/run.sh test
    bash boot-v225/run.sh status
    bash boot-v225/run.sh install
    bash boot-v225/run.sh status

Use install with more than 20 minutes left in a running window. If the instance has already stopped before first installation, start the existing instance from EC2, wait for Systems Manager and Docker, then run install. The installer supports the V22.3 preview after a normal reboot and the active V22.4.1 session. It refuses an incomplete launch, unexpected network or container, unclean exit or changed role binding. If it reports STOP, keep the exact diagnostic and avoid modifying the containers. Re-running install is blocked once installed.

Installation enables agri225.service and records the current 12 container IDs, image references, software hashes and public demo account IDs. It does not interrupt an active V22.4.1 demo. An inactive boot service before the first activation is expected. With an active invite-only site, run verify now. If only the V22.3 preview is running after installation, use activate and then verify.

    bash boot-v225/run.sh activate
    bash boot-v225/run.sh verify

## Verify after a genuine EC2 stop and start

Wait for the normal shutdown. When needed, launch the existing metered instance and wait for startup and external HTTPS checks.

    bash boot-v225/run.sh start
    bash boot-v225/run.sh status
    bash boot-v225/run.sh verify

Confirm enabled, active, new boot since installation True, demo route configured True and all three role checks. The start command also requests the systemd unit if it is inactive. To test unattended startup independently, start EC2 in the AWS console instead and run only status and verify. Expect several minutes for Keycloak. A failure during login deployment attempts to restore the preview. Check status for the filtered boot journal. The fresh boot checks are essential. An install or a check during the initial session does not demonstrate reboot recovery.

## How it works

V22.5 starts existing, cleanly exited private containers without recreating them. A previous-release copy must stay stopped with restart=no. It verifies Redis, reports and private identity, refreshes the private units and database address, then checks private roles. It reuses the tested V22.4.1 invite-only flow, building temporary login services from local images and verifying login and logout for all roles. Public role IDs and drafts persist on this instance's disk. A temporary identity database is rebuilt on launch. Sessions and passwords are intentionally renewed. The original marketplace database remains shared by demo users. This is not a backup or personal account system. Only invite trusted users and use simulated data.

    bash boot-v225/run.sh farmer
    bash boot-v225/run.sh consumer
    bash boot-v225/run.sh business

Use one command at a time. Each copies the current password to the Mac clipboard. Paste only at https://auth.agriconnectai.com and clear with pbcopy </dev/null. Never share credentials or OAuth callbacks.

## Operations and recovery

- status is read-only. usage shows the instance type, disk count and time comparison. It does not retrieve bills, credits or prices.
- stop requests a normal EC2 shutdown. It disconnects users. Run status until stopped. Avoid stopping during setup.
- disable prevents the boot launch on future starts without interrupting this session. enable restores automatic startup. activate starts the enabled service when the instance is already running.
- rollback disables automatic startup, removes the temporary public demo and checks the V22.3 preview. It leaves the private services, persistent draft storage and installer intact. It does not reverse marketplace activity. Use enable then activate to return.
- Use these operations one at a time. Avoid the older start, launch and rollback commands after enabling this version. A future container replacement will need a reviewed update to the pinned inventory.
- Installation stores root-owned software in /opt/agri225, a unit in /etc/systemd/system and drafts under /var/lib/agri225. Private systemd units and portal.env get refreshed using the current bridge addresses. No background AWS scheduler is created.

## Validation limits

Tests simulate Docker, systemd, role continuity, startup refusal, payload transfer and installation. The systemd unit was syntax checked with a stand-in Docker unit. Only a real AWS reboot and execution of verify confirm this host's startup. This does not enable round-the-clock uptime or public self-registration.
