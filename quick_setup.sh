#!/bin/bash
# quick_setup.sh — One-shot setup for the daily FT personalised-feed sync.
#
# Note: General RSS feeds are handled automatically by Supabase pg_cron.
# This script only sets up the FT personal sync (requires a browser session).
#
# Usage (from the repo root in Terminal):
#   bash quick_setup.sh

set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$(command -v python3)"

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║   Knowledge Nebula — FT Personal Feed Setup         ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""
echo "ℹ️  RSS feeds are auto-ingested hourly by Supabase."
echo "   This script sets up your personalised FT feed only."
echo ""

# ── Step 1: Python deps ──────────────────────────────────────
echo "▶ [1/4] Installing Python dependencies…"
"$PYTHON" -m pip install --quiet --upgrade \
  playwright supabase browser-cookie3

# ── Step 2: Playwright browser ───────────────────────────────
echo "▶ [2/4] Installing Playwright Chromium…"
"$PYTHON" -m playwright install chromium

# ── Step 3: Extract FT cookies from Chrome ───────────────────
echo "▶ [3/4] Extracting FT session from Chrome…"
echo "        (Make sure you're logged in to FT in Chrome)"
"$PYTHON" "$REPO_DIR/scripts/get_ft_cookies.py"

# ── Step 4: Install daily scheduler ──────────────────────────
echo "▶ [4/4] Registering daily 07:00 launchd job…"
bash "$REPO_DIR/scripts/install_daily_sync.sh"

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║   ✅  Done! FT sync runs every morning at 07:00.    ║"
echo "║   Check logs: tail -f scripts/ft_sync.log            ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""
