# Claude Code scheduling, agents, hooks and permissions: fact sheet

_Compiled 2026-11-21 by a research agent for the lab. Sources were opened by the agent unless an item is marked UNVERIFIED; several numbers come from abstracts or index pages rather than full texts. These are leads. Re-open a source before relying on it, and add newer evidence below the original notes with a date._

## Three facts most likely to surprise you

1. **Desktop scheduled tasks run only while the app is open and the Mac is awake.** A run that falls during sleep is skipped. On wake, Desktop runs one catch-up for the latest missed time, and misses older than 7 days are dropped. Closing the lid sleeps the Mac. ([desktop-scheduled-tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks.md))
2. **Cloud routines cannot read your project folder.** They run on a fresh clone of the repo, the minimum interval is 1 hour, and they need a claude.ai subscription login, not an API key. ([routines](https://code.claude.com/docs/en/routines.md))
3. **In `claude -p`, a call that would prompt is denied, not paused.** Since v2.1.302, a run with no permission mode set starts in Manual, so an unlisted Bash command fails inside the run. ([permission-modes](https://code.claude.com/docs/en/permission-modes.md), [headless](https://code.claude.com/docs/en/headless.md))

## 1. Scheduling

**(a) Desktop scheduled tasks.** Created in the Code tab under Scheduled, or by asking Claude in any Desktop session. Turn on "Only on this computer." Stored at `~/.claude/scheduled-tasks/<name>/SKILL.md`. Runs locally with file access. Minimum interval: 1 minute if Claude sets it, 1 hour in the forms. Custom cron is `0 9 * * *` in local time, and more-than-hourly is rejected. Recurring expiry: not documented. One-time tasks disable after they fire. Unattended: each task has a permission mode, and a stalled prompt waits until you answer it in the run's session. Allow rules from `~/.claude/settings.json` apply. The page names `update_scheduled_task`; `create_scheduled_task` is not named.

**(b) Cloud routines (`/schedule`, claude.ai/code/routines, API and GitHub triggers).** Run in Anthropic's cloud, so they work with the laptop off. Local files: no. Minimum interval: 1 hour. Cron expressions are UTC. Limit: 100 scheduled runs per hour per account. Permissions: auto mode by default. A prompt appears only after repeated blocks. Expiry: not documented. Connectors are the claude.ai ones; locally added MCP servers do not carry over.

**(c) Session-scoped `/loop` and cron tools.** `/loop 5m <prompt>` or natural language. Tools: `CronCreate` (5-field cron, recurring or one-shot), `CronList`, `CronDelete`. Runs only while the session is open and idle. Minimum 1 minute. Max 50 per session. Recurring tasks expire after 7 days. `--resume` and `--continue` restore unexpired tasks. Disable with `CLAUDE_CODE_DISABLE_CRON=1`. ([scheduled-tasks](https://code.claude.com/docs/en/scheduled-tasks.md))

**(d) Headless `claude -p` from launchd or cron.** Anthropic documents no launchd-specific behaviour; plist details are not documented.

```bash
claude -p "$(cat prompts/daily.md)" \
  --permission-mode dontAsk \
  --allowedTools "Read" "Edit" "Bash(python3 scripts/daily.py *)" \
  --disallowedTools "WebFetch" "WebSearch" \
  --max-turns 30 --max-budget-usd 5 \
  --model haiku --output-format json \
  --append-system-prompt-file ./rules.txt \
  --add-dir /Users/ishanv/Desktop/Claude/project
```

- `--allowedTools` takes space- or comma-separated rules (the docs show both).
- `--max-turns` has no default limit. `--add-dir` grants file access but does not load most `.claude/` config from that directory.
- `--permission-prompts none` (v2.1.259+) denies prompts with no host.
- **Auth:** without `--bare`, `-p` uses the `/login` subscription credential unless a higher-precedence one exists. `ANTHROPIC_API_KEY` is always used in `-p` when set. `--bare` never reads OAuth or the Keychain, so it needs an API key. For unattended use, `claude setup-token` makes a one-year token for `CLAUDE_CODE_OAUTH_TOKEN` ([authentication](https://code.claude.com/docs/en/authentication.md)). Subscription logins expire: check `claude auth status --text`. `-p` warns on stderr when under 10 days remain.
- **Keychain:** on macOS credentials live in the Keychain. If the write is rejected, they fall back to `~/.claude/.credentials.json` (mode 0600). Whether a launchd job can read the Keychain is not documented.
- **Exit codes:** 0 on success, non-zero on failure, 143 on SIGTERM. Other codes are not documented.

**Permission modes** (`--permission-mode` or `permissions.defaultMode`):
- `default` (alias `manual`): reads in working directories, then prompts.
- `acceptEdits`: also edits and `mkdir`/`touch`/`mv`/`cp`/`rm`/`sed` inside working directories.
- `plan`: reads only.
- `auto`: a classifier reviews actions.
- `dontAsk`: denies anything that would prompt. Allowed tools still run.
- `bypassPermissions`: everything. Isolated environments only.

## 2. Subagents

- **Files:** `.claude/agents/<name>.md` (project), `~/.claude/agents/` (user), `--agents '<json>'` (session), or a plugin's `agents/`. Precedence: managed > `--agents` > project > user > plugin.
- **Frontmatter:** `name` and `description` are required. Also: `tools`, `disallowedTools`, `model`, `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory`, `background`, `effort`, `isolation`, `color`, `omitClaudeMd`, `initialPrompt`, `autoCompactWindow`, `experimental`.
- **Read-only example.** `Bash` in `tools` can still change files, so deny it:

```markdown
---
name: market-reader
description: Read-only analysis of strategy files. Use for review.
tools: Read, Grep, Glob
disallowedTools: Bash, Edit, Write, WebFetch, WebSearch
model: haiku
---
```

- **Invocation:** automatic delegation by `description`, natural language, `@agent-<name>`, or `claude --agent <name>`.
- **Nesting:** allowed by default, three layers deep. `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` disables it. Omit `Agent` from `tools` to stop one subagent from spawning.
- **Parallelism:** up to 20 at once (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`). Subagents spawned from the main conversation start in the background by default.

## 3. Skills and commands

- **Locations:** `~/.claude/skills/<name>/SKILL.md`, `.claude/skills/<name>/SKILL.md`, `<plugin>/skills/<name>/SKILL.md`, or nested `<subdir>/.claude/skills/`.
- **Frontmatter:** `name`, `description`, `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context` (`fork`), `agent`, `background`, `hooks`, `paths`, `shell`.
- **Commands:** `.claude/commands/*.md` still works. It is merged into skills, and new work should use skills.
- **Arguments:** `$ARGUMENTS`, `$0` / `$ARGUMENTS[N]`, or named via `arguments: [component, from, to]`.
- **Only you:** `disable-model-invocation: true`. **Only Claude:** `user-invocable: false`.

## 4. Hooks

Events: `SessionStart`, `SessionEnd`, `Setup`, `UserPromptSubmit`, `Stop`, `StopFailure`, `PreToolUse`, `PermissionRequest`, `PermissionDenied`, `PostToolUse`, `PostToolUseFailure`, `PreCompact`, `PostCompact`, `SubagentStart`, `SubagentStop`, `Notification`, and others.

```json
{
  "hooks": {
    "PreToolUse": [{
      "matcher": "Edit|Write|Read",
      "hooks": [{ "type": "command",
        "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/guard.sh" }]
    }]
  }
}
```

- **Matchers:** letters, digits, `_`, `-`, and `|` or `,` give an exact name or list. Anything else is a regex. MCP tools are `mcp__<server>__<tool>`.
- **Blocking:** exit 2 blocks, and stderr is shown to Claude. Or exit 0 with `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"..."}}`. Exit 0 with no output is no decision, so normal permissions still apply.
- **Guard script** (`chmod +x`, needs `jq`):

```bash
#!/bin/bash
f=$(jq -r '.tool_input.file_path // empty')
case "$f" in
  *strategies/approved/*)   echo "strategies/approved/ is locked for agents" >&2; exit 2 ;;
  */.env|*/.env.*|.env|.env.*) echo ".env files are off limits" >&2; exit 2 ;;
esac
exit 0
```

- `--bare` skips hooks. A plain `-p` run executes project hooks.
- Full stdin schemas for `Stop` and `SessionStart` were not in the part of the page I read.

## 5. Permissions and sandbox

- **Files:** `~/.claude/settings.json` (user), `.claude/settings.json` (shared, commit it), `.claude/settings.local.json` (personal, gitignored by Claude's global excludes when Claude writes it), and managed settings. Precedence: managed > `--settings` > local > project > user. Lists merge.
- **Rules:**

```json
"permissions": {
  "allow": ["Bash(npm run test *)", "Read", "WebFetch(domain:example.com)"],
  "ask":   ["Bash(git push *)"],
  "deny":  ["Read(./.env)", "Read(./.env.*)", "Edit(/strategies/approved/**)"],
  "defaultMode": "default",
  "additionalDirectories": ["../shared"]
}
```

- **Bash:** `Bash(ls *)` needs the space before `*`. Compound commands need each part allowed.
- **Paths** (gitignore syntax): `//` is absolute, `~/` is home, `/` is the settings-source root, and `./` or a bare name is the working directory. Bare names match at any depth.
- **Edit covers Write** and NotebookEdit. Deny rules beat allow rules.
- **Sandbox:** `sandbox.enabled`, `sandbox.filesystem.allowWrite` / `denyRead` / `denyWrite`, and `sandbox.network.allowedDomains` / `deniedDomains` ([settings-reference](https://code.claude.com/docs/en/settings-reference.md); [sandboxing](https://code.claude.com/docs/en/sandboxing.md) not read).

## 6. CLAUDE.md

- **Load order:** managed policy, `~/.claude/CLAUDE.md`, then every directory from the filesystem root down to the working directory. Each folder contributes `CLAUDE.md`, `.claude/CLAUDE.md`, and `CLAUDE.local.md`. Subdirectory files load on demand. `--bare` skips them.
- **Import:** `@path/to/file.md`, relative to the importing file, up to 4 hops deep. Code spans and fences are not imported.
- **Size:** target under 200 lines per file.
- **Rules:** `.claude/rules/**/*.md` load at launch. A `paths:` frontmatter list (YAML glob) loads a rule only for matching files. `~/.claude/rules/` applies to every project.
- **AGENTS.md:** read when no CLAUDE.md is present in the chain.

## 7. Long-running work

- **Compaction:** automatic. `/compact <focus>` steers it. A "Compact Instructions" section in CLAUDE.md is kept. Persistent rules belong in CLAUDE.md.
- **Checkpoints:** `/rewind`, `/undo`, or Esc Esc. Restore code, conversation, or summarize. The last 100 checkpoints are kept, and snapshots are swept about 30 days after last use (`cleanupPeriodDays`). Not tracked: Bash-only file changes, most subagent edits, external edits. Use git for durable history.
- **Resume:** `claude --continue` (`-c`), `claude --resume <id|name>` (`-r`), `--fork-session`, `/branch`. In scripts: `claude -p "…" --resume "$session_id"`.
- **Background:** `claude agents` opens the agent view. `-p` waits up to 10 minutes for background work (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`).
- **Caps:** `--max-turns`, `--max-budget-usd` (client-side estimate).

## 8. Model selection

- **Aliases:** `default`, `best` (= `opus`), `opus` (Opus 5.5 on the API), `sonnet` (Sonnet 5.5), `haiku` (Haiku 5.5), `fable`, `sonnet[1m]`, `opus[1m]`, `opusplan`. Pin a full ID such as `claude-haiku-5-5` to stop drift.
- **Set it:** `claude --model haiku`, `ANTHROPIC_MODEL=haiku`, `"model": "haiku"` in settings, or `/model`.
- **Subagents:** `model: haiku` in frontmatter. Order: per-invocation, definition, `CLAUDE_CODE_SUBAGENT_MODEL` (exact behaviour not on the page I read), then the parent model ([env-vars](https://code.claude.com/docs/en/env-vars.md)).
- **Scheduled runs:** `--model` for `-p`. Desktop tasks have a per-task model menu. Routine model selection is not documented in what I read.
- **Cost:** Haiku 5.5 costs more on API prompts over 100K tokens ([model-config](https://code.claude.com/docs/en/model-config.md)).

**Not verified:** launchd behaviour, `create_scheduled_task`, full hook stdin schemas, sandbox details, and `CLAUDE_CODE_SUBAGENT_MODEL`. The docs map was truncated, so I read pages individually. For the rest, see https://code.claude.com/docs.
