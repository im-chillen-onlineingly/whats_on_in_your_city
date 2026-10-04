#!/bin/bash
# Run one digest headlessly. Used by cron / launchd, or by hand:
#   scripts/run-digest.sh <profile>
# Logs go to logs/<profile>-<date>.log (gitignored).
set -euo pipefail

PROFILE="${1:?usage: run-digest.sh <profile>}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"

# cron and launchd start with a bare PATH; add the usual install locations for claude.
export PATH="$HOME/.local/bin:$HOME/.claude/local:/opt/homebrew/bin:/usr/local/bin:$PATH"

if [ ! -d "profiles/$PROFILE" ]; then
  echo "No profile at profiles/$PROFILE. Run /onboard first." >&2
  exit 1
fi

# Optional secrets for the SMTP email adapter (export DIGEST_SMTP_...=...).
# Kept outside the repo on purpose.
if [ -f "$HOME/.city-digest.env" ]; then
  # shellcheck disable=SC1091
  source "$HOME/.city-digest.env"
fi

mkdir -p logs
LOG="logs/$PROFILE-$(date +%F).log"

# Only the tools a digest run needs. Edits (Edit covers every file write) are
# limited to the profile folder.
# An array, because some rules contain spaces.
ALLOWED=(
  "WebSearch"
  "WebFetch"
  "Read"
  "Edit(profiles/$PROFILE/**)"
  "Bash(python3 tools/digest.py:*)"
)

# Connector-based adapters (Notion, Google Calendar, Gmail) need their MCP tools
# allowed too. List them in profiles/<name>/allowed-tools.txt, one per line.
if [ -f "profiles/$PROFILE/allowed-tools.txt" ]; then
  while IFS= read -r tool; do
    [[ -z "$tool" || "$tool" == \#* ]] && continue
    ALLOWED+=("$tool")
  done < "profiles/$PROFILE/allowed-tools.txt"
fi

{
  echo "=== digest run for $PROFILE at $(date) ==="
  claude -p "/digest $PROFILE" --allowedTools "${ALLOWED[@]}" < /dev/null
  echo "=== finished at $(date) (exit $?) ==="
} >> "$LOG" 2>&1
