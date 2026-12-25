#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
unset PYTHONPATH PYTHONOPTIMIZE DEBUG PWDEBUG
export AGRI_PROFILE=agri-deployer PYTHONDONTWRITEBYTECODE=1
browser="$HOME/.agriconnect-v350/bin/python"
preflight(){
    bash ../release-v380/run.sh verify
    bash ../monitor-v228/run.sh verify
    python3 -B checks.py audit
}
case "${1:-help}" in
 test) python3 -B test390.py ;;
 lab|sandbox) python3 -B sandbox.py "$1" ;;
 keys|drill) python3 -B copy390.py "$1" ;;
 extract) python3 -B copy390.py extract "${2:?new private directory required}" ;;
 audit) preflight ;;
 export) bash ../release-v380/run.sh backup && python3 -B copy390.py export ;;
 admin) preflight; "$browser" -B activate390.py; bash ../release-v380/run.sh verify ;;
 perf) preflight; python3 -B checks.py perf ;;
 rehearsal)
    test "${2:-}" = controlled-window || { echo 'STOP reserve a quiet QA window. See README.md';exit 2; }
    preflight
    bash run.sh export
    "$browser" -B orders.py controlled-window
    python3 -B checks.py perf
    bash ../release-v380/run.sh verify
    bash ../monitor-v228/run.sh verify
    echo 'PASS pilot rehearsal only. Commercial launch and real payments remain disabled.'
    ;;
 *) echo 'Use test | lab | keys | audit | export | drill | extract DIR | admin | perf | rehearsal controlled-window | sandbox';exit 2 ;;
esac
