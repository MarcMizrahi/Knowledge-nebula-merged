#!/usr/bin/env python3
"""
ft_nebula_sync.py — Daily FT → Knowledge Nebula ingestion agent.

Reads your personalised FT myFT feed (articles from topics you follow),
then inserts each article directly into Supabase (documents + chunks tables).

First-time setup:
    python scripts/setup_ft_auth.py   ← saves your FT session once

Run manually:
    python scripts/ft_nebula_sync.py

Or via the daily 07:00 launchd job:
    bash scripts/install_daily_sync.sh
"""

from __future__ import annotations

import asyncio, hashlib, json, logging, os, sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from playwright.async_api import async_playwright, BrowserContext, Page
except ImportError:
    import subprocess; subprocess.run(["pip", "install", "playwright"], check=True)
    subprocess.run(["playwright", "install", "chromium"], check=True)
    from playwright.async_api import async_playwright, BrowserContext, Page

try:
    from supabase import create_client, Client
except ImportError:
    import subprocess; subprocess.run(["pip", "install", "supabase"], check=True)
    from supabase import create_client, Client

# ── Config ────────────────────────────────────────────────────────────────────

SUPABASE_URL  = os.getenv("SUPABASE_URL", "https://cdsarmotjqmeygdaldmi.supabase.co")
SUPABASE_KEY  = os.getenv("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
SESSION_FILE  = Path(__file__).parent / "ft_session.json"
SEEN_FILE     = Path(__file__).parent / "ft_seen_articles.json"
LOG_FILE      = Path(__file__).parent / "ft_sync.log"
MAX_ARTICLES  = int(os.getenv("FT_MAX_ARTICLES", "30"))
CHUNK_SIZE    = 1000
CHUNK_OVERLAP = 200

FEED_URLS = [
    "https://www.ft.com/myft",
    "https://www.ft.com/myft/saved-articles",
]

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
    ],
)
log = logging.getLogger("ft-sync")

# ── Helpers ───────────────────────────────────────────────────────────────────

def _load_seen() -> set[str]:
    return set(json.loads(SEEN_FILE.read_text())) if SEEN_FILE.exists() else set()

def _save_seen(seen: set[str]) -> None:
    SEEN_FILE.write_text(json.dumps(sorted(seen), indent=2))

def _article_id(url: str) -> str:
    return hashlib.sha1(url.encode()).hexdigest()

def _chunk_text(text: str) -> list[str]:
    chunks, start = [], 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunks.append(text[start:end])
        start += CHUNK_SIZE - CHUNK_OVERLAP
        if start >= len(text): break
    return chunks

# ── FT Scraping ───────────────────────────────────────────────────────────────

async def _extract_articles(page: Page, url: str) -> list[dict]:
    log.info("Fetching %s", url)
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        await page.wait_for_timeout(2_500)
    except Exception as exc:
        log.warning("Could not load %s: %s", url, exc); return []

    articles = await page.evaluate("""
        () => {
            const seen = new Set(), results = [];
            for (const sel of ['a.js-teaser-heading-link','a[data-trackable="heading-link"]','.o-teaser__heading a','a[href*="/content/"]']) {
                document.querySelectorAll(sel).forEach(el => {
                    const href = el.href || '';
                    if (!href.includes('ft.com/content/') && !href.includes('ft.com/stream/')) return;
                    if (seen.has(href)) return;
                    seen.add(href);
                    results.push({ url: href, title: (el.innerText||'').trim() });
                });
            }
            return results;
        }
    """)
    section = url.split("ft.com")[-1].strip("/") or "myft"
    for a in articles:
        a["tags"] = ["ft", section.replace("/", "-")]
    log.info("  Found %d articles", len(articles))
    return articles

async def _collect_topic_articles(page: Page) -> list[dict]:
    articles = []
    try:
        await page.goto("https://www.ft.com/myft/following", wait_until="domcontentloaded", timeout=20_000)
        await page.wait_for_timeout(2_000)
        topic_links = await page.evaluate("""
            () => Array.from(document.querySelectorAll('a[href]'))
                .filter(a => a.href.includes('/stream/') || a.href.includes('/myft/following/'))
                .map(a => ({ name: a.innerText.trim(), url: a.href }))
                .filter(t => t.name && t.name.length > 1)
                .slice(0, 20)
        """)
        log.info("Found %d followed topics", len(topic_links))
        for topic in topic_links:
            ta = await _extract_articles(page, topic["url"])
            for a in ta: a["tags"] = ["ft", "topic", topic["name"].lower().replace(" ", "-")]
            articles.extend(ta)
    except Exception as exc:
        log.warning("Topic scrape error: %s", exc)
    return articles

# ── Supabase Ingestion ────────────────────────────────────────────────────────

def _ingest_to_supabase(db: Client, article: dict) -> bool:
    try:
        content  = article.get("content", "") or f"Financial Times article: {article['title']}"
        preview  = content[:500]
        chunks   = _chunk_text(content)

        result = db.table("documents").insert({
            "title":           article.get("title") or article["url"],
            "source_type":     "url",
            "source_path":     article["url"],
            "content":         content,
            "content_preview": preview,
            "tags":            article.get("tags", ["ft"]),
            "chunk_count":     max(len(chunks), 1),
        }).execute()

        doc_id = result.data[0]["id"]
        if chunks:
            db.table("chunks").insert([
                {"doc_id": doc_id, "chunk_index": i, "content": c}
                for i, c in enumerate(chunks)
            ]).execute()

        log.info("  ✓ %s", (article.get("title") or article["url"])[:80])
        return True
    except Exception as exc:
        log.warning("  ✗ %s: %s", article["url"], exc)
        return False

# ── Main ──────────────────────────────────────────────────────────────────────

async def main() -> None:
    log.info("=" * 60)
    log.info("FT → Knowledge Nebula  |  %s", datetime.now(timezone.utc).isoformat())
    log.info("=" * 60)

    if not SESSION_FILE.exists():
        log.error("No FT session. Run: python scripts/setup_ft_auth.py"); sys.exit(1)
    if not SUPABASE_KEY:
        log.error("SUPABASE_ANON_KEY not set in .env"); sys.exit(1)

    db: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    seen = _load_seen()
    session_state = json.loads(SESSION_FILE.read_text())

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        ctx: BrowserContext = await browser.new_context(
            storage_state=session_state,
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
        )
        page: Page = await ctx.new_page()
        all_articles: list[dict] = []
        for u in FEED_URLS: all_articles.extend(await _extract_articles(page, u))
        all_articles.extend(await _collect_topic_articles(page))
        await browser.close()

    unique = []
    for a in all_articles:
        aid = _article_id(a["url"])
        if aid not in seen: unique.append(a); seen.add(aid)
    unique = unique[:MAX_ARTICLES]

    log.info("New articles: %d", len(unique))
    if not unique:
        log.info("Nothing new."); _save_seen(seen); return

    ingested = sum(_ingest_to_supabase(db, a) for a in unique)
    _save_seen(seen)
    log.info("Done. %d / %d ingested.", ingested, len(unique))

if __name__ == "__main__":
    asyncio.run(main())
