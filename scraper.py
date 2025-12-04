#!/usr/bin/env python3
"""
OpenRouter Rankings Scraper

This script scrapes ranking data from https://openrouter.ai/rankings
and extracts category-based model usage information across different timespans.

Categories available:
- Roleplay, Programming, Marketing, Technology, Science, Translation,
- Legal, Finance, Health, Trivia, Academia, and subcategories

Timespans: day, week, month
"""

import asyncio
import json
import os
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple

from playwright.async_api import async_playwright, Page, Browser


# Known categories from OpenRouter rankings
CATEGORIES = [
    "",  # Overall/All categories
    "roleplay",
    "programming",
    "programming/scripting",
    "marketing",
    "marketing/seo",
    "technology",
    "technology/web",
    "science",
    "translation",
    "legal",
    "finance",
    "health",
    "trivia",
    "academia",
]

# Available timespans
TIMESPANS = ["day", "week", "month"]


class OpenRouterRankingsScraper:
    """Scrapes rankings data from OpenRouter."""

    BASE_URL = "https://openrouter.ai/rankings"

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def start(self):
        """Start the browser."""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=['--no-sandbox', '--disable-setuid-sandbox']
        )
        self.page = await self.browser.new_page()
        await self.page.set_viewport_size({"width": 1920, "height": 1080})

        # Set a user agent to appear more like a real browser
        await self.page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })

    async def close(self):
        """Close the browser."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    def _build_url(self, category: str = "", timespan: str = "week") -> str:
        """Build URL for a specific category and timespan."""
        if category:
            url = f"{self.BASE_URL}/{category}"
        else:
            url = self.BASE_URL

        if timespan and timespan != "week":  # week seems to be default
            url += f"?view={timespan}"

        return url

    async def navigate_to_page(self, category: str = "", timespan: str = "week") -> bool:
        """Navigate to a specific rankings page."""
        url = self._build_url(category, timespan)
        print(f"Navigating to {url}...")

        try:
            await self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await self.page.wait_for_timeout(2000)  # Wait for JS to render
            return True
        except Exception as e:
            print(f"Error navigating to {url}: {e}")
            return False

    async def extract_models_from_page(self) -> List[Dict[str, Any]]:
        """Extract model rankings from the current page."""
        models = []

        try:
            # Wait for content to load
            await self.page.wait_for_selector('body', timeout=10000)

            # Get page content for debugging
            content = await self.page.content()

            # Try to find model entries using various selectors
            # The actual selectors may vary based on the page structure

            # Strategy 1: Look for table rows
            rows = await self.page.query_selector_all('table tbody tr')
            if rows:
                for row in rows:
                    try:
                        cells = await row.query_selector_all('td')
                        if len(cells) >= 2:
                            rank_text = await cells[0].text_content()
                            model_text = await cells[1].text_content() if len(cells) > 1 else ""
                            tokens_text = await cells[-1].text_content() if len(cells) > 2 else ""

                            models.append({
                                "rank": rank_text.strip() if rank_text else "",
                                "model": model_text.strip() if model_text else "",
                                "tokens": tokens_text.strip() if tokens_text else "",
                            })
                    except Exception:
                        continue

            # Strategy 2: Look for list items or divs with model info
            if not models:
                # Try to find any element containing model names
                elements = await self.page.query_selector_all('[class*="model"], [class*="ranking"], [class*="item"]')
                for elem in elements[:50]:
                    try:
                        text = await elem.text_content()
                        if text and len(text) < 500:
                            models.append({"text": text.strip()})
                    except Exception:
                        continue

            # Strategy 3: Extract all visible text and parse it
            if not models:
                body_text = await self.page.evaluate("() => document.body.innerText")
                models.append({"raw_text": body_text[:10000]})

        except Exception as e:
            print(f"Error extracting models: {e}")

        return models

    async def intercept_api_responses(self) -> List[Dict[str, Any]]:
        """Intercept XHR/Fetch responses to capture API data."""
        captured_responses = []

        async def handle_response(response):
            url = response.url
            # Look for API endpoints that might contain ranking data
            if any(keyword in url.lower() for keyword in ['api', 'ranking', 'stats', 'models', 'usage']):
                try:
                    content_type = response.headers.get('content-type', '')
                    if 'json' in content_type:
                        body = await response.json()
                        captured_responses.append({
                            "url": url,
                            "status": response.status,
                            "data": body
                        })
                except Exception:
                    pass

        self.page.on("response", handle_response)

        # Reload to capture fresh responses
        try:
            await self.page.reload(wait_until="networkidle", timeout=30000)
            await self.page.wait_for_timeout(3000)
        except Exception as e:
            print(f"Error during reload: {e}")

        return captured_responses

    async def scrape_category(self, category: str = "", timespan: str = "week") -> Dict[str, Any]:
        """Scrape rankings for a specific category and timespan."""
        result = {
            "category": category if category else "all",
            "timespan": timespan,
            "timestamp": datetime.now().isoformat(),
            "models": [],
            "api_data": [],
            "success": False
        }

        if await self.navigate_to_page(category, timespan):
            # Try to intercept API calls
            api_data = await self.intercept_api_responses()
            result["api_data"] = api_data

            # Extract visible model data
            models = await self.extract_models_from_page()
            result["models"] = models
            result["success"] = True

            # Get page title for verification
            try:
                result["page_title"] = await self.page.title()
            except Exception:
                pass

        return result

    async def scrape_all_categories(self, timespans: List[str] = None) -> Dict[str, Any]:
        """Scrape rankings for all categories and timespans."""
        if timespans is None:
            timespans = TIMESPANS

        all_data = {
            "scrape_timestamp": datetime.now().isoformat(),
            "categories": {},
        }

        for category in CATEGORIES:
            category_name = category if category else "all"
            all_data["categories"][category_name] = {}

            for timespan in timespans:
                print(f"\n--- Scraping {category_name} / {timespan} ---")
                data = await self.scrape_category(category, timespan)
                all_data["categories"][category_name][timespan] = data

                # Small delay between requests to be polite
                await asyncio.sleep(1)

        return all_data


def parse_token_count(token_str: str) -> int:
    """Parse token count from string (handles K, M, B suffixes)."""
    if not token_str:
        return 0

    token_str = token_str.strip().upper().replace(',', '')

    try:
        if 'B' in token_str:
            return int(float(token_str.replace('B', '')) * 1_000_000_000)
        elif 'M' in token_str:
            return int(float(token_str.replace('M', '')) * 1_000_000)
        elif 'K' in token_str:
            return int(float(token_str.replace('K', '')) * 1_000)
        else:
            return int(float(token_str))
    except ValueError:
        return 0


async def main():
    """Main entry point."""
    output_dir = "data"
    os.makedirs(output_dir, exist_ok=True)

    print("=" * 60)
    print("OpenRouter Rankings Scraper")
    print("=" * 60)

    async with OpenRouterRankingsScraper(headless=True) as scraper:
        # Scrape all categories
        data = await scraper.scrape_all_categories()

        # Save raw data
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = os.path.join(output_dir, f"rankings_{timestamp}.json")

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=str, ensure_ascii=False)

        print(f"\n{'=' * 60}")
        print(f"Data saved to {output_file}")
        print(f"{'=' * 60}")

        # Print summary
        print("\n=== Summary ===")
        for cat_name, cat_data in data.get("categories", {}).items():
            print(f"\nCategory: {cat_name}")
            for ts, ts_data in cat_data.items():
                success = ts_data.get("success", False)
                models_count = len(ts_data.get("models", []))
                api_count = len(ts_data.get("api_data", []))
                print(f"  {ts}: success={success}, models={models_count}, api_responses={api_count}")


if __name__ == "__main__":
    asyncio.run(main())
