#!/bin/bash
# Blocks direct edits to promoted strategies, the active bot list and the databases, and any read of secrets.
# Promotion goes through `qlab promote`, which runs outside the Edit/Write tools on purpose.
# Reading the bot list or a strategy file is fine: only .env files are closed to Read.
input=$(cat)
f=$(printf '%s' "$input" | jq -r '.tool_input.file_path // empty')
tool=$(printf '%s' "$input" | jq -r '.tool_name // empty')
case "$f" in
  */.env|*/.env.*|.env|.env.*)
    case "$f" in *.env.example) exit 0 ;; esac
    echo "Secrets are off limits. They are set by the owner with ops/set-secret.sh." >&2; exit 2 ;;
esac
[ "$tool" = "Read" ] && exit 0
case "$f" in
  */config/bots.yaml|*/qlab/strategies/approved.py)
    echo "This file is changed only by the promotion command (qlab promote). Edit the card and run the pipeline instead." >&2; exit 2 ;;
  */var/lab.db|*/var/paper.db)
    echo "Databases are written by the code, never edited by hand." >&2; exit 2 ;;
esac
exit 0
