#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
unset PYTHONOPTIMIZE PYTHONPATH PWDEBUG DEBUG
export AGRI_PROFILE=agri-deployer PYTHONDONTWRITEBYTECODE=1
browser="$HOME/.agriconnect-v350/bin/python"
offline_checks(){
    echo 'OFFLINE TESTS • local fixtures only'
    python3 -B tests.py
    "$browser" -B browser40.py
    "$browser" -B test_demo.py
}
validate_member(){
    python3 -Bu manage.py verify
    bash ../join-v361/run.sh verify
    bash ../monitor-v228/run.sh verify
}
case "${1:-help}" in
 test) offline_checks ;;
 lab) python3 -B race_test.py "${NIMBUS_JAR:?Set NIMBUS_JAR to the existing pinned Nimbus 10.11.1 jar}" ;;
 diagnose) bash ../monitor-v228/run.sh verify; python3 -Bu manage.py diagnose ;;
 deploy)
    offline_checks
    bash ../monitor-v228/run.sh verify
    python3 -Bu manage.py diagnose
    bash ../release-v380/run.sh backup
    bash ../release-v380/run.sh drill
    echo 'AWS • applying V41.0 to both portals'
    python3 -Bu manage.py deploy
    ;;
 verify) validate_member ;;
 rollback) python3 -Bu manage.py rollback; bash ../monitor-v228/run.sh verify ;;
 rehearsal)
    test "${2:-}" = controlled-window || { echo 'STOP read README.md before creating test accounts';exit 2; }
    validate_member
    python3 -B checks408.py audit
    bash ../pilot-v390/run.sh export
    "$browser" -B flow408.py controlled-window
    python3 -B checks408.py perf
    validate_member
    echo 'PASS V41.0 controlled member rehearsal. Simulation only.'
    ;;
 *) echo 'Use test, lab, diagnose, deploy, verify, rehearsal controlled-window or rollback';exit 2;;
esac
