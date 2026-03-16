"""COMPLIANCE MODULE - Checks if a product page can be scraped according to the robots.txt file.

Strategy:
  1. Try to fetch robots.txt with urllib (fast, no browser needed).
  2. If that fails (timeout, 403, etc.) fall back to Playwright — some sites
     block plain HTTP requests but allow real browser requests.
  3. If both fail, do NOT scrape (safe default).
"""

import urllib.robotparser
import urllib.request
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from config import USER_AGENT


def _fetch_robots_urllib(robots_url: str, timeout: int = 5) -> str | None:
    """Try to fetch robots.txt using urllib. Returns the text or None on failure."""
    try:
        with urllib.request.urlopen(robots_url, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except Exception:
        return None


def _fetch_robots_playwright(robots_url: str) -> str | None:
    """Fetch robots.txt using a headless Playwright browser. Used as fallback."""
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            context = browser.new_context(user_agent=USER_AGENT)
            page = context.new_page()
            response = page.goto(robots_url, wait_until="domcontentloaded", timeout=15000)
            if response and response.status == 200:
                text = page.content()
                # page.content() returns full HTML — extract the body text
                text = page.evaluate("() => document.body.innerText")
                browser.close()
                return text
            browser.close()
            return None
    except Exception:
        return None


def can_scrape(url: str) -> bool:
    """Check if the URL can be legally and ethically scraped.

    Tries urllib first, then Playwright as fallback.

    Args:
        url (str): The full product URL.

    Returns:
        bool: True if scraping is allowed, False otherwise.
    """
    parsed_url = urlparse(url)
    base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
    robots_url = f"{base_url}/robots.txt"

    # Attempt 1: urllib (fast)
    robots_text = _fetch_robots_urllib(robots_url)

    if robots_text is None:
        print(f"   ⚠️  urllib failed — trying Playwright for {base_url}/robots.txt ...")
        # Attempt 2: Playwright (handles JS-protected or browser-only sites)
        robots_text = _fetch_robots_playwright(robots_url)

    if robots_text is None:
        print(f"   ❌  Could not read robots.txt for {base_url} by any method — skipping.")
        return False

    # Parse and check permission
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(robots_text.splitlines())
    allowed = rp.can_fetch(USER_AGENT, url)
    return allowed



# How to use it
if __name__ == "__main__":
    test_urls = [
        "https://www.retailer-a.ro/your-product-url-here",
        "https://www.retailer-b.ro/your-product-url-here",
    ]

    print("=" * 60)
    print(" PRICEPULSE LITE — Compliance Check")
    print("=" * 60)

    allowed_count = 0
    blocked_count = 0

    for url in test_urls:
        domain = urlparse(url).netloc
        print(f"\n⏳ Checking: {domain}")
        print(f"   URL: {url}")
        if not can_scrape(url):
            print(f"   ❌ SKIPPED — cannot verify compliance, will not scrape.")
            blocked_count += 1
        else:
            print(f"   ✅ ALLOWED — Safe to proceed.")
            allowed_count += 1

    print("\n" + "=" * 60)
    print(f" Results: {allowed_count} allowed / {blocked_count} failed out of {len(test_urls)} URLs")
    print("=" * 60)
    