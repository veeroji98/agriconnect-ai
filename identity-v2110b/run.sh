#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
python3 -I -B identity-v2110b/send.py "${1:-test}"
