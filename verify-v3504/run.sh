#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export AGRI_PROFILE=agri-deployer PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH DEBUG PWDEBUG
python=python3
envdir="$HOME/.agriconnect-v350"
case "${1:-verify}" in
 verify|browser) ;;
 *) echo 'STOP Use verify or browser only'; exit 1 ;;
esac
python="$envdir/bin/python"
exec "$python" -B -u release.py "${1:-verify}"
