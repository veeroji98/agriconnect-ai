#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
exec python3 -I -B oidc-v213/setup.py "${1:-test}"
