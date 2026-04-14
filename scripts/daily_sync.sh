#!/bin/bash
# daily_sync.sh — Daily FT personalised-feed sync.
# RSS feeds are handled automatically by Supabase pg_cron (hourly).
# This script handles the FT content that requires a logged-in browser session.
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-$(command -v python3)}"
echo "=== FT → Knowledge Nebula sync — $(date) ==="
if [ -f "$REPO_DIR/scripts/ft_session.json" ]; then
  "$PYTHON" "$REPO_DIR/scripts/ft_nebula_sync.py" 2>&1 | tee -a "$REPO_DIR/scripts/ft_sync.log"
else
  echo "⚠️  No FT session. Run: python scripts/setup_ft_auth.py"
fi
echo "=== Done ==="
