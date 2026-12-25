#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
unset PYTHONPATH PYTHONOPTIMIZE DEBUG PWDEBUG
export AGRI_PROFILE=agri-deployer PYTHONDONTWRITEBYTECODE=1
browser="$HOME/.agriconnect-v350/bin/python"
case "${1:-}" in
 status) exec "$browser" -B admin.py status ;;
 test) exec "$browser" -B test.py ;;
 login|verify) exec "$browser" -B admin.py "$1" ;;
 admin) bash ../pilot-v390/run.sh audit && "$browser" -B admin.py admin && bash ../release-v380/run.sh verify ;;
 *) echo 'Use status, test, login, admin or verify';exit 2 ;;
esac
