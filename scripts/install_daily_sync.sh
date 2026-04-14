#!/bin/bash
# install_daily_sync.sh — Wire up the daily FT → Knowledge Nebula job.
# Run from the repo root:   bash scripts/install_daily_sync.sh
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PLIST_SRC="$REPO_DIR/scripts/com.knowledgenebula.ft-sync.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.knowledgenebula.ft-sync.plist"
echo "==> Knowledge Nebula — Daily Sync Installer"
echo "    Repo   : $REPO_DIR"
echo "    Script : $REPO_DIR/scripts/daily_sync.sh"
echo

# Make scripts executable
chmod +x "$REPO_DIR/scripts/daily_sync.sh"

# Unload previous version if it exists
if launchctl list 2>/dev/null | grep -q "com.knowledgenebula.ft-sync"; then
  echo "==> Unloading previous job…"
  launchctl unload "$PLIST_DST" 2>/dev/null || true
fi

# Patch the plist with the real repo path
sed \
  -e "s|REPLACE_WITH_FULL_PATH/knowledge-nebula|$REPO_DIR|g" \
  "$PLIST_SRC" > "$PLIST_DST"

echo "==> Plist written to $PLIST_DST"

# Load the job
launchctl load "$PLIST_DST"
echo "==> Job loaded. It will run every day at 07:00."

echo
echo "Useful commands:"
echo "  Run now  : launchctl start com.knowledgenebula.ft-sync"
echo "  Check log: tail -f /tmp/ft-nebula-sync.log"
echo "  Uninstall: launchctl unload $PLIST_DST && rm $PLIST_DST"
