#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
python3 -I -B state-v215/test_plan.py
exec python3 -I -B state-v215/setup.py "${1:-test}"
