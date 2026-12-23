#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
python3 -I -B ecr-v217/test.py
exec python3 -I -B ecr-v217/registry.py "${1:-test}"
