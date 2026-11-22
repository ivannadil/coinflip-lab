#!/bin/bash
# Blocks direct edits to promoted strategies and the active bot list, and any read of secrets.
# Promotion goes through `qlab promote`, which runs outside the Edit/Write tools on purpose.
f=$(jq -r '.tool_input.file_path // empty')
case "$f" in
  */config/bots.yaml|*/qlab/strategies/approved.py)
    echo "This file is changed only by the promotion command (qlab promote). Edit the card and run the pipeline instead." >&2; exit 2 ;;
  */.env|*/.env.*|.env|.env.*)
    case "$f" in *.env.example) exit 0 ;; esac
    echo "Secrets are off limits. They are set by the owner with ops/set-secret.sh." >&2; exit 2 ;;
  */var/lab.db|*/var/paper.db)
    echo "Databases are written by the code, never edited by hand." >&2; exit 2 ;;
esac
exit 0
