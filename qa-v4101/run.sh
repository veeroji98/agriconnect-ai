#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export AGRI_PROFILE=agri-deployer PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH PWDEBUG DEBUG
py="$HOME/.agriconnect-v350/bin/python"
unset QA41_PROBE
case "${1:-}" in
 probe) export QA41_PROBE=1 ;;
 check|simulated-orders) ;;
 *) echo 'Use probe, check or simulated-orders. Read README.md before creating QA records.'; exit 2 ;;
esac
test -x "$py" || { echo 'STOP missing V35 Chromium environment';exit 1; }
bash boot-v225/run.sh usage
if [[ "$1" == probe ]]; then exec "$py" -IBu qa-v4101/live.py; fi
bash unified-v410/run.sh verify
(cd unified-v410 && python3 -B checks408.py audit)
"$py" -IBu qa-v4101/live.py
echo 'PASS demo browser checks and V41 server verification'
if [[ "$1" == simulated-orders ]]; then
 test -f e2e-v3411/run.sh || { echo 'STOP missing demo order suite';exit 1; }
 (cd unified-v410 && python3 -B checks408.py audit)
 bash e2e-v3411/run.sh live
 bash unified-v410/run.sh rehearsal controlled-window
 echo 'PASS V41 demo and public order suites'
fi
