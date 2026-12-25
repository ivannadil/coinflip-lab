#!/bin/bash
# Install the daily backup as a per-user launchd job. PAPER TRADING ONLY.
# Nothing is changed unless you pass --yes.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.coinfliplab.backup"
TEMPLATE="$REPO/ops/launchd/$LABEL.plist.template"
TARGET="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"

cat <<EOF
This installs a background job for your user account only:

  what     $REPO/.venv/bin/python -m qlab.backup
  when     every day at 21:30 (if the Mac is asleep then, when it next wakes)
  copies   the lab's ledgers (research, fund bots, stock bot, options bot, Stack 2), what their decisions read and the
           small running output git does not keep
  to       ~/coinflip-lab-backups/<day>/ and ~/Desktop/Claude/coinflip-lab/backups/<day>/ (14 days each)
  never    the keys file (.env) or the market-data cache
  then     a comparison of the funds' stored prices with a second source, which only raises a flag (docs/BACKUPS.md)
  writes   $TARGET
  logs     $REPO/var/logs/backup.log (one line a run), backup.out.log and backup.err.log

Remove it any time with:  ops/uninstall.sh   (restoring a copy: docs/BACKUPS.md)
EOF

if [[ "${1:-}" != "--yes" ]]; then
    echo
    echo "Nothing was changed. Re-run as:  ops/install-backup.sh --yes"
    exit 1
fi

[[ -x "$REPO/.venv/bin/python" ]] || { echo "Refusing: $REPO/.venv/bin/python not found."; exit 1; }
[[ -f "$TEMPLATE" ]] || { echo "Refusing: template missing: $TEMPLATE"; exit 1; }
(cd "$REPO" && ./.venv/bin/python -c "import qlab.backup") \
    || { echo "Refusing: 'python -m qlab.backup' is not importable."; exit 1; }

mkdir -p "$HOME/Library/LaunchAgents" "$REPO/var/logs"
sed "s|__REPO__|$REPO|g" "$TEMPLATE" > "$TARGET"
plutil -lint "$TARGET" >/dev/null

launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
launchctl bootstrap "$DOMAIN" "$TARGET"

echo
echo "Installed. Check it with:"
echo "  launchctl print $DOMAIN/$LABEL | head -20"
echo "  tail -3 $REPO/var/logs/backup.log"
