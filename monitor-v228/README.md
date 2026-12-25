# AgriConnect V22.8 • Monitoring the timed Mumbai demo

This release is bound to the current AgriConnect account ending 3857, instance i-0bd3d7e64af4bfc5d, runtime role and HTTPS domains. Keep the existing portal-v2110c directory. No application changes, restarts, user passwords or new inbound ports are required.

## Deploy

1. While the demo is running, use the Mac checkout with your agri-deployer CLI login.

       bash monitor-v228/run.sh test
       bash monitor-v228/run.sh preflight
       bash backup-v227/run.sh status

   Check the backup timer, service result and archive timestamps. A second, newer archive from the timer confirms automatic backup. Leave at least 30 minutes before shutdown for installation and delivery verification.

2. In Mumbai (ap-south-1) use a CloudFormation administrator. Create a standard stack from monitor-v228/AgriMonitor228.json. Use AgriConnectMonitor228 and enter one monitored email address in AlertEmail. Review the IAM capabilities. The template creates a Lambda execution role and adds AgriConnectHeartbeat228 to the existing EC2 role. Confirm that this policy name, /agriconnect/monitor228/ parameters and AgriConnectObserver228 function are unused. Do not replace an existing setup. The host writes only the heartbeat parameter with this policy and reads the evaluation. The observer can describe EC2 instances, read both parameters, write its state, log and publish to the new SNS topic. No EC2 power action is granted.

3. Wait for CREATE_COMPLETE. Check the Amazon SNS email and confirm only the subscription for this new stack. Install promptly. Until the first heartbeat, a running host past its grace period can generate a missing-heartbeat alarm.

       bash monitor-v228/run.sh install

   Expect timer enabled and heartbeat written. A STOP health line means the heartbeat reported a fault. Check it even if the send command exited successfully. No email is sent by the installer itself.

4. In Lambda > Functions > AgriConnectObserver228 open Test. Use a private test event with {"test":true} to send one test to the confirmed inbox. Check actual receipt. SNS acceptance alone cannot verify delivery. Never include secrets. To evaluate immediately use a separate event {} or wait for the next scheduled check. A manual evaluation can also trigger a real alert or recovery if due.

5. After at least one scheduled evaluation, normally 5–7 minutes, run

       bash monitor-v228/run.sh status
       bash monitor-v228/run.sh verify

   For a recent start allow 15 minutes plus the next evaluation. Status prints the last evaluation time and issues. Verify requires a healthy fresh result, reruns private probes and checks public TLS on your Mac. The probe command checks only the host. If status reports stale information, check the EventBridge rule, Lambda Invocations/Errors and function log group. Avoid sharing emails or raw logs.

## What is monitored

* Every three minutes, the host samples CPU over two seconds, available memory and root disk. A sampled value at or above 90 percent is unhealthy. These are samples, not sustained averages.
* The host checks the 12 private and two temporary demo containers for running state, Docker health if defined, and no published ports. SQL SELECT 1, Redis PONG, Kafka broker API discovery and Keycloak signing keys are separate probes. These do not prove every business transaction.
* Checks include agri225 startup, the shutdown and backup timers, backup service result and recent S3 archive (one hour). During a running backup there is a short grace period. Use the separate V22.7 drill for restore validation.
* Every five minutes an EventBridge rule invokes Lambda outside the instance. The observer checks the latest host sample and the homepage, portal marker, unauthorized history, blocked admin and public Keycloak PKCE sign-in form over verified TLS. It never enters credentials or places an order. This checks one AWS network location.
* Non-running instances are skipped. The first 15 minutes after EC2 start are a grace period. A recent heartbeat can also signal a reboot. A missing sample over 10 minutes old is unhealthy during a running window. Two consecutive unhealthy evaluations trigger one incident email. A healthy evaluation sends recovery. Symptoms may change within an open incident. No reminders are sent. A stopped instance clears incident state silently, including an unexpected stop. This design does not monitor an always-on SLA. A separate CloudWatch alarm watches two consecutive five-minute periods of Lambda execution errors. A disabled rule or lost email cannot be detected reliably by this same monitor.
* Health parameters contain only status, percentages, timestamps and component labels. Lambda logs expire after seven days. The rule continues checking EC2 state while stopped, about 8,640 scheduled invocations in a 30-day month. Lambda, SNS, logging, CloudWatch, S3 and parameter requests may consume credits. No fixed cost guarantee or paid-plan upgrade is assumed. Review bash cost-v2261/run.sh report and Billing > Bills after deployment.

## Pause or remove

Disable the stack's EventBridge rule first to avoid missed-heartbeat alerts. While EC2 is running, execute bash monitor-v228/run.sh disable. This disables only the sampling timer. For permanent removal delete only AgriConnectMonitor228 in Mumbai. The local inactive service files remain. No other stack or backup needs removal. To resume a paused configuration run install again and enable the rule. The install command refuses to overwrite different agent or unit files.
