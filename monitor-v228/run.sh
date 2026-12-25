#!/bin/bash
set -eu
cd "$(dirname "$0")"
export AGRI_PROFILE=agri-deployer
if [ "${1:-test}" = test ]; then exec python3 -I -B tests.py; fi
exec python3 -I -B manage.py "$1"
