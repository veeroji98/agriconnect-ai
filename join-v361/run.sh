#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
unset PYTHONOPTIMIZE PYTHONPATH PWDEBUG DEBUG
export AGRI_PROFILE=agri-deployer PYTHONDONTWRITEBYTECODE=1
case "${1:-help}" in
 test|deploy)
    python3 -B tests.py
    if [ "$1" = test ]; then exit 0; fi
    bash ../monitor-v228/run.sh verify
    ;;
 browser) exec "$HOME/.agriconnect-v350/bin/python" -IB -c 'import sys;sys.path.insert(0,".");import browser;browser.smoke()' ;;
 verify|rollback|diagnose) ;;
 *) echo "Usage: bash join-v361/run.sh test|diagnose|deploy|verify|browser|rollback";exit 2;;
esac
exec python3 -Bu manage.py "$1"
