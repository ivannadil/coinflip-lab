#!/bin/bash
# Install the 2-minute tick as a per-user launchd job. PAPER TRADING ONLY.
# Nothing is changed unless you pass --yes.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.coinfliplab.tick"
TEMPLATE="$REPO/ops/launchd/$LABEL.plist.template"
TARGET="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"

cat <<EOF
This installs a background job for your user account only:

  what     $REPO/.venv/bin/python -m qlab.cli tick
  when     every 2 minutes while this Mac is awake and you are logged in
           (the tick itself decides from New York time whether anything is due),
           at app priority so macOS does not slow it down when the Mac is busy
  writes   $TARGET
  logs     $REPO/var/logs/tick.out.log and tick.err.log
  mode     paper trading only: simulated orders in a local book

It does not wake the Mac. With the lid closed nothing runs, and a missed order
window is skipped, not made up. Remove it any time with:  ops/uninstall.sh
EOF

if [[ "${1:-}" != "--yes" ]]; then
    echo
    echo "Nothing was changed. Re-run as:  ops/install.sh --yes"
    exit 1
fi

case "$REPO" in
    "$HOME/Desktop"*|"$HOME/Documents"*|"$HOME/Downloads"*)
        echo "Refusing: $REPO is inside a folder macOS protects from background jobs (and iCloud may sync)."
        echo "Keep the project somewhere like ~/coinflip-lab."
        exit 1 ;;
esac
[[ -x "$REPO/.venv/bin/python" ]] || { echo "Refusing: $REPO/.venv/bin/python not found."; exit 1; }
[[ -f "$TEMPLATE" ]] || { echo "Refusing: template missing: $TEMPLATE"; exit 1; }
(cd "$REPO" && ./.venv/bin/python -c "import qlab.cli") \
    || { echo "Refusing: 'python -m qlab.cli' is not importable yet."; exit 1; }

mkdir -p "$HOME/Library/LaunchAgents" "$REPO/var/logs"
sed "s|__REPO__|$REPO|g" "$TEMPLATE" > "$TARGET"
plutil -lint "$TARGET" >/dev/null

launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
launchctl bootstrap "$DOMAIN" "$TARGET"

echo
echo "Installed. Check it with:"
echo "  launchctl print $DOMAIN/$LABEL | head -20"
echo "  $REPO/.venv/bin/python -m qlab.cli status"
