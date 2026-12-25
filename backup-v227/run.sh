#!/bin/bash
set -eu
cd "$(dirname "$0")"
export AGRI_PROFILE=agri-deployer
case "${1:-test}" in
 test) exec python3 -I -B tests.py ;;
 costs) exec bash ../cost-v2261/run.sh report ;;
 *) exec python3 -I -B manage.py "$1" ;;
esac
