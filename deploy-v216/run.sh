#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
exec python3 -I -B deploy-v216/bootstrap.py "${1:-test}"
