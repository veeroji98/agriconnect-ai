#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")/.."
if [ "${1:-}" = open ]; then exec open "http://127.0.0.1:18130/auth/"; fi
unset PYTHONOPTIMIZE OPENAI_API_KEY OPENAI_ADMIN_KEY JAVA_TOOL_OPTIONS JDK_JAVA_OPTIONS _JAVA_OPTIONS
ulimit -c 0
if [ "${1:-}" = test ]; then
  python3 -B security-v19/test_secret.py
  python3 -B security-v19/test_research.py
  python3 -B security-v19/test_vectors.py
  python3 -B security-v19/evaluate.py
  if command -v node >/dev/null; then
    node security-v19/test-workspace.cjs
    node security-v19/test-panel.cjs
    node security-v19/test-returns.cjs
    node security-v19/test-quotes.cjs
  fi
  exit 0
fi
if [ "${1:-check}" != verify ];then
  JAVA_HOME="$(/usr/libexec/java_home -v 21)"
  export JAVA_HOME PATH="$JAVA_HOME/bin:$PATH"
fi
exec python3 -B security-v19/launch.py "${1:-check}"
