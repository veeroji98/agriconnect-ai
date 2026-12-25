#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
unset PYTHONPATH PYTHONOPTIMIZE
export AGRI_PROFILE=agri-deployer
case "${1:-}" in
 test|diagnose|verify|deploy|rollback) python3 -Bu manage.py "$1" ;;
 *) echo 'Use test, diagnose, deploy, verify or rollback'; exit 2 ;;
esac
