#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
unset OPENAI_API_KEY OPENAI_ADMIN_KEY AGRI_AI_KEY_FILE JAVA_TOOL_OPTIONS JDK_JAVA_OPTIONS _JAVA_OPTIONS PYTHONPATH PYTHONOPTIMIZE
if [[ "$(uname)" == Darwin ]]; then
  JAVA_HOME="$(/usr/libexec/java_home -v 21)"
  export JAVA_HOME PATH="$JAVA_HOME/bin:$PATH"
fi
exec python3 -I -B ci-v20/pipeline.py "${1:-test}"
