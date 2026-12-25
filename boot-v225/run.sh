#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export AGRI_PROFILE=agri-deployer
exec python3 -I -B boot-v225/manage.py "${1:-status}"
