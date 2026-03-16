"""MAIN - Orchestrates the full PricePulseLite pipeline.

Run with python3 main.py

Pipeline order (per URL):
    1. Compliance check  (compliance. py)
    2. Fetch page        (engine. py)
    3. Extract data      (extractor.py)
    4. Read previous     (storage.py)
    5. Store current     (storage.py)

Then: find lowest price across all URLs and send alert if it dropped.
"""

import sys

from compliance import can_scrape
from engine import open_page
from extractor import extract_product
from storage import store_product, get_previous_prices
from config import PRODUCT_URLS
from logger import get_logger
from notify import send_alert, send_best_price_alert

logger = get_logger("main")


def run() -> None:
    """Loop through all URLs, collect results, then compare and alert."""

    logger.info("=" * 55)
    logger.info("  PricePulseLite — price check started")
    logger.info(f"  Tracking {len(PRODUCT_URLS)} URL(s)")
    logger.info("=" * 55)

    results = []  # collect {url, data, previous_price} for each URL

    for i, url in enumerate(PRODUCT_URLS, start=1):
        logger.info(f"\n--- URL {i}/{len(PRODUCT_URLS)}: {url}")

        #Step 1: Compliance
        logger.info(f"  [1] Compliance check...")
        if not can_scrape(url):
            logger.warning(f"  ⛔ Blocked by robots.txt — skipping this URL.")
            print(f"\n⛔ Skipping (robots.txt blocked): {url}\n")
            continue

        #Step 2: Fetch page
        logger.info(f"  [2] Fetching page...")
        try:
            html = open_page(url)
        except Exception as e:
            logger.error(f"  ❌ Failed to fetch page: {e}")
            print(f"\n❌ Could not load: {url}\n   Reason: {e}\n")
            continue

        if not html:
            logger.error("  ❌ Empty HTML returned — skipping.")
            continue

        #Step 3: Extract data
        logger.info(f"  [3] Extracting data...")
        data = extract_product(html)
        data["url"] = url  # attach the URL to the result

        if data["price"] is None:
            logger.warning(f"  ⚠️  Price extraction failed — skipping.")
            print(f"\n⚠️  Could not extract price from: {url}\n")
            continue

        logger.info(f"  ✅ {data['price']:.2f} lei | {data['availability']}")

        # Step 4: Read previous price
        previous_price = get_previous_prices(data["name"])

        # Step 5: Store current price
        store_product(data)
        logger.info(f"  ✅ Stored.")

        results.append({
            "url": url,
            "data": data,
            "previous_price": previous_price,
        })

    # Summary Output
    if not results:
        print("\n⚠️  No results collected. Check logs for details.")
        logger.warning("No results collected.")
        return

    print()
    print("=" * 55)
    print("  PRICEPULSE LITE — Results")
    print("=" * 55)

    for r in results:
        data = r["data"]
        previous_price = r["previous_price"]
        current_price = data["price"]
        url = r["url"]

        print(f"\n  {url}")
        print(f"     Price        : {current_price:.2f} lei")
        print(f"     Availability : {data['availability']}")

        if previous_price is None:
            print(f"     History      : First run — nothing to compare.")
        elif current_price < previous_price:
            drop = previous_price - current_price
            pct = (drop / previous_price) * 100
            print(f"     Previous     : {previous_price:.2f} lei")
            print(f"     🔻 DROPPED   : -{drop:.2f} lei ({pct:.1f}%)")
            send_alert(data["name"], previous_price, current_price, data["availability"], url)
        elif current_price > previous_price:
            increase = current_price - previous_price
            pct = (increase / previous_price) * 100
            print(f"     Previous     : {previous_price:.2f} lei")
            print(f"     🔺 INCREASED : +{increase:.2f} lei ({pct:.1f}%)")
        else:
            print(f"     Previous     : {previous_price:.2f} lei")
            print(f"     ➡️  No change.")

    # DETECT Lowest price across all URLs and print it out
    best = min(results, key=lambda r: r["data"]["price"])
    best_price = best["data"]["price"]
    best_url = best["url"]

    print()
    print("=" * 55)
    print(f"  💰 BEST PRICE: {best_price:.2f} lei")
    print(f"     {best_url}")
    print("=" * 55)
    print()

    logger.info(f"Best price: {best_price:.2f} lei at {best_url}")
    send_best_price_alert(results)
    logger.info("Pipeline completed.")


if __name__ == "__main__":
    run()