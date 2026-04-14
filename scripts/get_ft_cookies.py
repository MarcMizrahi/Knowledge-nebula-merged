#!/usr/bin/env python3
"""
get_ft_cookies.py — Extract your FT session from Chrome's cookie database
and save it as ft_session.json (Playwright storage_state format).

Run on macOS (once) instead of setup_ft_auth.py if you're already logged in:
    python scripts/get_ft_cookies.py

Requires:   pip install browser-cookie3
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SESSION_FILE = Path(__file__).parent / "ft_session.json"

FT_DOMAINS = {".ft.com", "ft.com", "www.ft.com", "accounts.ft.com"}

try:
    import browser_cookie3
except ImportError:
    import subprocess
    print("Installing browser-cookie3…")
    subprocess.run([sys.executable, "-m", "pip", "install", "browser-cookie3"], check=True)
    import browser_cookie3


def main() -> None:
    print("Reading FT cookies from Chrome…")

    # browser_cookie3 decrypts Chrome cookies transparently on macOS
    jar = browser_cookie3.chrome(domain_name=".ft.com")

    cookies = []
    for c in jar:
        if not any(c.domain.endswith(d.lstrip(".")) for d in FT_DOMAINS):
            continue
        cookies.append({
            "name":     c.name,
            "value":    c.value,
            "domain":   c.domain,
            "path":     c.path,
            "expires":  c.expires or -1,
            "httpOnly": bool(getattr(c, "_rest", {}).get("HttpOnly", False)),
            "secure":   bool(c.secure),
            "sameSite": "None",
        })

    if not cookies:
        print("❌  No FT cookies found. Make sure you're logged in to FT in Chrome.")
        sys.exit(1)

    # Playwright storage_state format
    storage_state = {"cookies": cookies, "origins": []}
    SESSION_FILE.write_text(json.dumps(storage_state, indent=2))

    print(f"✅  Saved {len(cookies)} FT cookies → {SESSION_FILE}")
    print("You can now run the daily sync:")
    print("    python scripts/ft_nebula_sync.py")


if __name__ == "__main__":
    main()
