#!/bin/bash
# Runs one supervised Claude session without a person present.
#   ops/claude-session.sh morning-check | evening-review | weekly-research | monthly-review
# Not installed anywhere by default: see OPERATIONS.md. A tool call outside the allow-list is denied, not asked.
set -euo pipefail
cd "$(dirname "$0")/.."
NAME="${1:?session name}"
CLAUDE="${CLAUDE_BIN:-$HOME/.local/bin/claude}"
READ=("Read" "Grep" "Glob")
QLAB=("Bash(.venv/bin/python -m qlab.cli *)")
case "$NAME" in
  morning-check|evening-review)
    MODEL=haiku; BUDGET=1; MINUTES=10; TOOLS=("${READ[@]}" "${QLAB[@]}" "Bash(claude auth status *)") ;;
  monthly-review)
    MODEL=sonnet; BUDGET=5; MINUTES=45
    TOOLS=("${READ[@]}" "${QLAB[@]}" "Edit" "Write" "Agent" "Bash(git add *)" "Bash(git commit *)" "Bash(git status *)" "Bash(git diff *)" "Bash(df -h *)") ;;
  weekly-research)
    MODEL=opus; BUDGET=25; MINUTES=180
    TOOLS=("${READ[@]}" "${QLAB[@]}" "Edit" "Write" "Agent" "WebSearch" "WebFetch" "Bash(.venv/bin/python -m pytest *)" "Bash(.venv/bin/python research/audits/*)" "Bash(git add *)" "Bash(git commit *)" "Bash(git status *)" "Bash(git diff *)" "Bash(git log *)") ;;
  *) echo "unknown session: $NAME" >&2; exit 2 ;;
esac
mkdir -p var/logs
OUT="var/logs/claude-$NAME-$(date +%Y%m%d-%H%M).json"
"$CLAUDE" -p "$(cat "prompts/$NAME.md")" --permission-mode dontAsk --allowedTools "${TOOLS[@]}" \
  --model "$MODEL" --max-budget-usd "$BUDGET" --output-format json > "$OUT" 2>> var/logs/claude-sessions.err &
PID=$!
( sleep $((MINUTES * 60)); kill "$PID" 2>/dev/null && echo "$(date) $NAME stopped after $MINUTES minutes" >> var/logs/claude-sessions.err ) &
WATCH=$!
wait "$PID" || echo "$(date) $NAME exited with an error" >> var/logs/claude-sessions.err
kill "$WATCH" 2>/dev/null || true
