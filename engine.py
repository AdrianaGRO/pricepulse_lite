"""ENGINE MODULE - Core logic for PricePulseLite."""

import random
import time

from playwright.sync_api import sync_playwright

from config import USER_AGENT, DELAY_MIN, DELAY_MAX
from logger import get_logger

logger = get_logger("engine")

def open_page(url: str) -> str:
    """Open a product page with a Chromium browser and return the full HTML.

    Process:
      1. Wait a random polite delay (5–15 s) before touching the server.
      2. Launch Chromium with your custom user agent.
      3. Navigate to the URL and wait for the DOM to be ready.
      4. Add a short extra wait for JavaScript-rendered content.
      5. Capture the full page HTML.
      6. Close the browser immediately — one request, then done.

    Args:
        url (str): Full product page URL.

    Returns:
        str: Full rendered HTML of the page.

    Raises:
        Exception: Propagates any Playwright error so main.py can handle it.
    """
    
    #Polite delay - for the server's sake, we wait a random amount of time before opening the browser.
    delay = random.uniform(DELAY_MIN,DELAY_MAX)
    logger.info(f"Polite delay: waiting {delay:.1f}s before opening browser...")
    time.sleep(delay)
    
    logger.info(f"Launching browser for: {url}")
    
    with sync_playwright() as pw:
        #headless=False > browser window is visiible 
        #set headless=True once is working well
        browser = pw.chromium.launch(headless=True)
        
        #new_context lets us set the user agent per-session
        context = browser.new_context(user_agent=USER_AGENT)
        page = context.new_page()
        
        #wait_until= "domcontentloaded" means we wait until the base DOM is ready
        #timeout = 30000 means wait 30seconds 
        
        page.goto(url,wait_until="domcontentloaded", timeout=30000)
        
        #extra 2-second pause for JavaScript to finish rendering prices
        page.wait_for_timeout(2000)
        
        html = page.content()
        browser.close()
        
    logger.info(f"Page fetched. HTML size: {len(html):,} characters.")
    return html


# Test
if __name__ == "__main__":
    from config import PRODUCT_URLS

    print("=" * 60)
    print(" PRICEPULSE LITE — Engine Test")
    print("=" * 60)
    try:
        html = open_page(PRODUCT_URLS[0])
        print(f"\n✅ SUCCESS: Page opened and HTML retrieved. Length: {len(html):,} characters.")
    except Exception as e:
        print(f"\n❌ ERROR: Failed to open page or retrieve HTML. Reason: {e}")     