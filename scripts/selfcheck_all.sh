#!/usr/bin/env bash
# Run every selfcheck with empty API keys and a temp Gemini quota ledger. Exit 1 if any FAIL.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python
CC=$HOME/.capcut-mcp/venv/bin/python
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export GROQ_API_KEY= GEMINI_API_KEY= PIXABAY_API_KEY= PEXELS_API_KEY= DRIVE_FOLDER_ID= SPREADSHEET_ID= BUFFER_API_KEY= \
  TTS_PROVIDER=edge GEMINI_TTS_USAGE_FILE="$T/gemini_usage.json"
cd "$ROOT" || exit 1
fail=0; summary=""
run() { # name, command...
  local name=$1; shift
  if "$@" >"$T/out.log" 2>&1; then summary+="PASS  $name"$'\n'
  else summary+="FAIL  $name"$'\n'; fail=1; echo "--- $name"; tail -n 20 "$T/out.log"; fi
}
for f in scripts/selfcheck_*.py; do run "$f" "$PY" "$f"; done
run "script_review.py --selftest" "$PY" script_review.py --selftest
if [ -x "$CC" ]; then run "tools/capcut-mcp/selfcheck.py" "$CC" tools/capcut-mcp/selfcheck.py
else summary+="SKIP  tools/capcut-mcp/selfcheck.py (no ~/.capcut-mcp/venv)"$'\n'; fi
printf '\n%s' "$summary"
exit $fail
