#!/bin/bash
set -eu
cd "$(dirname "$0")"
exec python3 -I -B mac.py "${1:-test}"
