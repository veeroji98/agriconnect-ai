# V21.10c | Private AWS portal

This is a private rehearsal of the V19 Java dashboard on the V21.8 host. It uses your V21.9 gateway, V21.10a reports and V21.10b Keycloak identities. The role-specific portal supports demo marketplace writes, simulated payments, forecasts, planning and local guide retrieval. Paid AI generation, registration and public access stay off. Only use synthetic data. Existing unresolved security findings still apply.

## Before deployment

On EC2 in the browser Session Manager shell check sudo systemctl list-timers agri-stop.timer. If under 15 minutes remain, allow EC2 to stop or stop it from the console, start it again and reconnect. Do not terminate it. After a new boot, run these one at a time on EC2.

    sudo python3 /opt/agri219/host.py up
    sudo python3 /opt/agri219/reports/reports.py verify
    sudo python3 /opt/agri219/identity/identity.py up

If the reports were lost after container recreation, run sudo python3 /opt/agri219/reports/reports.py restore. The timer counts from each boot. Stopped instances still retain billable storage.

## On the Mac

Use a named AWS CLI profile for the correct account, preferably a non-root identity. CLI v2.32+ supports aws login --profile agri-demo --region ap-south-1 with the appropriate sign-in permissions. Use your usual aws sso login for IAM Identity Center. If using a different configured profile, export AGRI_PROFILE=your-profile. Do not paste AWS access keys into this package. Install the AWS CLI and Session Manager plugin if missing.

Required access includes cloudformation:DescribeStacks for AgriConnectRuntime218, ec2:DescribeInstances, ssm:SendCommand on this specific instance and AWS-RunShellScript, ssm:GetCommandInvocation, and ssm:StartSession with AWS-StartPortForwardingSession and the instance. Session termination may need ssm:TerminateSession. Run Command conveys administrator control on the instance. Do not add these rights to the GitHub ECR role. If denied, review the exact failed action and intended instance before any IAM changes.

From ~/Developer/agriconnect-ai run

    bash portal-v2110c/run.sh test
    bash portal-v2110c/run.sh deploy

Review the code before deployment. The package contains a self-contained adaptation of the V19 sources. It does not copy subsequent local edits. Deployment uses AWS Run Command to transfer reviewed source files and invoke a root installer. Only run against your own private demo. Deployment downloads the Corretto 21 JDK, PostgreSQL client and checksum-verified Nimbus dependency on the server. It creates an unprivileged Linux service account, restricted database reader and view, and two systemd units bound to loopback. It stages only the three gateway role keys and the identity bindings for the portal. The reader can see selected demo table columns. Ownership filtering occurs in application SQL, not database row-level security. Verification uses the existing private credentials on EC2. No passwords go to Run Command output. The units are not enabled at boot. No security group edits, additional EC2 hosts, inbound public ports or new paid AI keys are needed.

    bash portal-v2110c/run.sh verify
    bash portal-v2110c/run.sh open

Open starts two private SSM forwarding processes and launches http://127.0.0.1:18130/auth/ in your browser. Keep that Mac terminal open. Stop any old Mac portal on 18130 or Keycloak on 18180 first. Do not substitute localhost for 127.0.0.1. Ctrl+C closes the tunnels. For a demo username use farmer, consumer or business. In a trusted private EC2 shell only, display one generated demo password with

    sudo python3 -c 'import json; print(json.load(open("/opt/agri219/identity/state/accounts.json"))["farmer"])'

Session logging may retain displayed output. Never send credentials, tokens, environment files or unfiltered logs to chat. These passwords are only for disposable test accounts. Portal sessions last about three minutes. Portal sign-out clears the app session. Use separate browser profiles to test concurrent roles.

## Recovery

After reboot or a backend IP change repeat the EC2 checks above, then bash portal-v2110c/run.sh restart on the Mac to refresh private addresses, then open. After a failed transfer rerun deploy. Do not remove the identity database or keys. To stop just these portal services run bash portal-v2110c/run.sh stop. The installation preserves existing demo data and leaves its read-only role and local files in place. No automatic rollback. For a failed check report only the STOP line and which command ran.
