#!/usr/bin/env python3
"""
setup_ft_auth.py — Run this ONCE to save your FT session.

It opens a real browser window so you can log in normally.
Your session is saved to ft_session.json and reused every day.

Usage:
    python scripts/setup_ft_auth.py
"""

import asyncio
import json
from pathlib import Path

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("Installing playwright…")
    import subprocess
    subprocess.run(["pip", "install", "playwright"], check=True)
    subprocess.run(["playwright", "install", "chromium"], check=True)
    from playwright.async_api import async_playwright

SESSION_FILE = Path(__file__).parent / "ft_session.json"


async def main():
    print("=" * 60)
    print("  FT Session Setup")
    print("=" * 60)
    print()
    print("A browser window will open. Please:")
    print("  1. Log in to your FT account")
    print("  2. Navigate to your myFT page")
    print("  3. Come back here and press ENTER")
    print()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=100)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        page = await context.new_page()

        print("Opening FT login page…")
        await page.goto("https://www.ft.com/login", wait_until="domcontentloaded")

        input("\n✅  Log in, then press ENTER to save your session… ")

        # Save cookies + storage state
        storage = await context.storage_state()
        SESSION_FILE.write_text(json.dumps(storage, indent=2))

        # Also grab the list of topics/follows for reference
        print("\nCapturing your followed topics…")
        await page.goto("https://www.ft.com/myft/following", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)

        topics_data = await page.evaluate("""
            () => {
                const links = Array.from(document.querySelectorAll('a[href]'));
                return links
                    .filter(a => a.href.includes('/stream/') || a.href.includes('/topics/'))
                    .map(a => ({ name: a.innerText.trim(), url: a.href }))
                    .filter(t => t.name.length > 0);
            }
        """)

        follows_file = Path(__file__).parent / "ft_topics.json"
        follows_file.write_text(json.dumps(topics_data, indent=2))

        await browser.close()

    print(f"\n✅  Session saved → {SESSION_FILE}")
    print(f"✅  Topics saved  → {follows_file}")
    print("\nYou can now run the daily sync:")
    print("    python scripts/ft_nebula_sync.py")


if __name__ == "__main__":
    asyncio.run(main())
