#!/bin/bash
# Store one secret in .env without ever showing it.
#   ops/set-secret.sh DISCORD_WEBHOOK_URL
#   ops/set-secret.sh ALPACA_PAPER_KEY_ID
#   ops/set-secret.sh ALPACA_PAPER_SECRET_KEY
# Run it yourself in a terminal. Never paste a secret into a chat or a commit.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$REPO/.env"
NAME="${1:-}"

case "$NAME" in
    DISCORD_WEBHOOK_URL|ALPACA_PAPER_KEY_ID|ALPACA_PAPER_SECRET_KEY) ;;
    *)
        echo "usage: ops/set-secret.sh DISCORD_WEBHOOK_URL | ALPACA_PAPER_KEY_ID | ALPACA_PAPER_SECRET_KEY"
        exit 2 ;;
esac

if [[ ! -t 0 ]]; then
    echo "Run this in a terminal window: the value is read from the keyboard, not from a pipe."
    exit 2
fi

printf 'Paste the value for %s (it will not be shown), then press Return: ' "$NAME"
IFS= read -r -s VALUE
echo

if [[ -z "$VALUE" ]]; then
    echo "Nothing entered. Nothing was changed."
    exit 1
fi
case "$VALUE" in
    *[[:space:]]*) echo "The value contains spaces or line breaks. Nothing was changed."; unset VALUE; exit 1 ;;
esac
case "$NAME" in
    DISCORD_WEBHOOK_URL)
        case "$VALUE" in
            https://discord.com/api/webhooks/*|https://discordapp.com/api/webhooks/*) ;;
            *) echo "That does not look like a Discord webhook URL. Nothing was changed."; unset VALUE; exit 1 ;;
        esac ;;
    ALPACA_PAPER_KEY_ID)
        case "$VALUE" in
            PK*) ;;
            *) echo "Paper key ids start with PK. This one does not, so it was refused (live keys are never accepted)."
               unset VALUE; exit 1 ;;
        esac ;;
esac

umask 077
touch "$ENV_FILE"
chmod 600 "$ENV_FILE"
TMP="$(mktemp "$REPO/.env.tmp.XXXXXX")"
grep -v "^${NAME}=" "$ENV_FILE" > "$TMP" || true
printf '%s=%s\n' "$NAME" "$VALUE" >> "$TMP"
chmod 600 "$TMP"
mv "$TMP" "$ENV_FILE"
unset VALUE

echo "Saved $NAME to .env (readable only by you). The value was not displayed or logged."
