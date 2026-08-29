"""
OSINT Multi-Source Scraper CLI Tool.

Scrapes live public data from Reddit, Telegram, Facebook, and Web matching given keywords,
and outputs normalized threat intelligence records (or exports to JSON).

Usage:
    python scripts/scraper.py --keyword "weapons" --source all
    python scripts/scraper.py --keyword "cyber attack" --source reddit --limit 10
    python scripts/scraper.py --keyword "security" --source telegram --channels "dawn_news,bbcurdu"
    python scripts/scraper.py --keyword "malware" --source facebook --limit 5
    python scripts/scraper.py --keyword "data breach" --source web --limit 10
    python scripts/scraper.py --keyword "extremism" --source all --output results.json
"""
import argparse
import asyncio
import json
import os
import sys
from datetime import datetime

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from app.implementations.adapters.reddit_scraper import RedditScraperCollector
from app.implementations.adapters.telegram import TelegramCollector
from app.implementations.adapters.web import WebCollector
from app.implementations.adapters.facebook import FacebookCollector


async def run_scraper(keyword: str, source: str, channels: list[str] | None, limit: int, output_file: str | None):
    print("=" * 70)
    print(f"[*] OSINT Scraper: Querying '{keyword}' across [{source.upper()}]")
    print("=" * 70)

    all_results = []
    keywords = [keyword]

    # Reddit Scraper
    if source in ("all", "reddit"):
        print("\n[*] Scraping Reddit public feeds...")
        try:
            reddit_scraper = RedditScraperCollector()
            reddit_results = await reddit_scraper.search(keywords, search_id="cli_scrape")
            print(f"    [+] Found {len(reddit_results)} Reddit posts.")
            all_results.extend(reddit_results[:limit])
        except Exception as exc:
            print(f"    [-] Reddit scraper error: {exc}")

    # Telegram Scraper
    if source in ("all", "telegram"):
        print("\n[*] Scraping Telegram public channels...")
        try:
            tg_scraper = TelegramCollector(channels=channels)
            tg_results = await tg_scraper.search(keywords, search_id="cli_scrape")
            print(f"    [+] Found {len(tg_results)} Telegram messages.")
            all_results.extend(tg_results[:limit])
        except Exception as exc:
            print(f"    [-] Telegram scraper error: {exc}")

    # Facebook Scraper
    if source in ("all", "facebook"):
        print("\n[*] Scraping Facebook public updates & pages...")
        try:
            fb_scraper = FacebookCollector()
            fb_results = await fb_scraper.search(keywords, search_id="cli_scrape")
            print(f"    [+] Found {len(fb_results)} Facebook public items.")
            all_results.extend(fb_results[:limit])
        except Exception as exc:
            print(f"    [-] Facebook scraper error: {exc}")

    # Web Search Scraper
    if source in ("all", "web"):
        print("\n[*] Searching Web feeds (DuckDuckGo / Web Index)...")
        try:
            web_scraper = WebCollector(provider="duckduckgo")
            web_results = await web_scraper.search(keywords, search_id="cli_scrape")
            print(f"    [+] Found {len(web_results)} Web articles.")
            all_results.extend(web_results[:limit])
        except Exception as exc:
            print(f"    [-] Web scraper error: {exc}")

    print("\n" + "=" * 70)
    print(f"[*] Total Records Collected: {len(all_results)}")
    print("=" * 70)

    # Print summary
    for i, item in enumerate(all_results, 1):
        print(f"\n[{i}] Source: {item.source.value.upper()} | Author: {item.author or 'Unknown'}")
        print(f"    Title: {item.title or '(No title)'}")
        print(f"    URL:   {item.url}")
        print(f"    Date:  {item.published_at}")
        snippet = item.content.replace("\n", " ")[:140]
        print(f"    Body:  {snippet}...")

    # Optional JSON output
    if output_file:
        data = [
            {
                "source": item.source.value,
                "source_id": item.source_id,
                "author": item.author,
                "title": item.title,
                "content": item.content,
                "url": item.url,
                "published_at": item.published_at.isoformat() if item.published_at else None,
            }
            for item in all_results
        ]
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"\n[+] Exported {len(all_results)} records to '{output_file}'")


def main():
    parser = argparse.ArgumentParser(description="OSINT Multi-Source Web Scraper")
    parser.add_argument("--keyword", "-k", type=str, required=True, help="Keyword to search/scrape for")
    parser.add_argument(
        "--source",
        "-s",
        choices=["all", "reddit", "telegram", "facebook", "web"],
        default="all",
        help="Target source (default: all)",
    )
    parser.add_argument("--channels", "-c", type=str, default=None, help="Comma-separated list of Telegram channels")
    parser.add_argument("--limit", "-l", type=int, default=20, help="Max results per source (default: 20)")
    parser.add_argument("--output", "-o", type=str, default=None, help="Output JSON file path")

    args = parser.parse_args()
    channels_list = [c.strip() for c in args.channels.split(",") if c.strip()] if args.channels else None

    asyncio.run(
        run_scraper(
            keyword=args.keyword,
            source=args.source,
            channels=channels_list,
            limit=args.limit,
            output_file=args.output,
        )
    )


if __name__ == "__main__":
    main()
