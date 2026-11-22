#!/bin/bash
# Remove the tick job. The paper book, reports and data are left alone.
set -euo pipefail

LABEL="com.coinfliplab.tick"
TARGET="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"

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
