#!/bin/bash
# Remove the lab's jobs: the 2-minute tick and the daily backup (added 2026-12-04).
# The paper book, reports, data and existing backup copies are left alone.
set -euo pipefail

DOMAIN="gui/$(id -u)"

for LABEL in com.coinfliplab.tick com.coinfliplab.backup; do
    TARGET="$HOME/Library/LaunchAgents/$LABEL.plist"
    if launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null; then
        echo "Stopped $LABEL."
    else
        echo "$LABEL was not loaded."
    fi
    if [[ -f "$TARGET" ]]; then
        rm "$TARGET"
        echo "Removed $TARGET."
    else
        echo "No plist at $TARGET."
    fi
done
