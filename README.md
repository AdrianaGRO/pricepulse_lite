# PricePulse Lite

Monitors product prices across multiple e-commerce retailers and sends an email alert when the price drops.

---

## Why I Built This

I wanted to buy a specific product but the price kept fluctuating across different retailers. Checking each site manually every day was tedious and easy to miss.

So I built PricePulse Lite to do it for me. It checks every retailer every morning, stores the price history, and sends me an email only when the price drops — so I buy at the right moment without thinking about it.

---

## Solution Overview

PricePulse Lite opens each product page using a real headless browser (Playwright), extracts the price and availability, stores the result in a local SQLite database, compares it to the previous day's price, and emails you if any retailer dropped their price.

A daily cron job runs the pipeline automatically at 07:00.

---

## How It Works

```
PRODUCT_URLS (config.py)
    │
    │  for each URL:
    ▼
Compliance check (compliance.py)
    - Fetch robots.txt via urllib, fallback to Playwright
    - Skip URL if scraping is not permitted
    │
    ▼
Fetch page (engine.py)
    - Random polite delay (5–15s)
    - Headless Chromium via Playwright
    - Wait for DOM + 2s JS render buffer
    │
    ▼
Extract data (extractor.py)
    - Product name from <h1>
    - Price: specific selector → generic fallback
    - Handles Romanian/European (1.299,99) and US (1,299.99) formats
    - Availability: in-stock keywords
    │
    ▼
Storage (storage.py)
    - Read previous price BEFORE storing
    - Append new snapshot to prices.db (SQLite)
    │
    ▼
Compare & Alert (main.py + notify.py)
    - Price dropped  → send email alert per retailer
    - End of run     → send best price summary across all retailers
    - Price up/same  → log only, no email
```

---

## Folder Structure

```
pricepulse_lite/
├── main.py          # Orchestrator — runs the full pipeline
├── compliance.py    # robots.txt check before any request
├── engine.py        # Headless browser fetch via Playwright
├── extractor.py     # HTML parser — name, price, availability
├── storage.py       # SQLite price history
├── notify.py        # Email alerts (price drop + daily summary)
├── config.py        # All settings in one place
├── logger.py        # Structured logging to terminal + file
├── .env             # Email credentials (gitignored)
├── .gitignore
├── requirements.txt
├── prices.db        # SQLite database (auto-created, gitignored)
├── pricepulse.log   # Log file (auto-created)
└── cron.log         # Cron output (auto-created)
```

---

## Configuration

Edit `config.py` to set your product URLs and scraping behaviour:

```python
PRODUCT_URLS = [
    "https://www.abc.ro/...",
    "https://www.def.ro/...",
]

DELAY_MIN = 5    # minimum polite delay in seconds
DELAY_MAX = 15   # maximum polite delay in seconds
```

Create a `.env` file in the project root with your Gmail credentials:

```
EMAIL_SENDER=your@gmail.com
EMAIL_PASSWORD=your-app-password
EMAIL_RECEIVER=your@gmail.com
```

> Gmail requires an **App Password** (not your regular password).  
> Enable 2-Step Verification → search "App passwords" in your Google Account → generate one for Mail.

---

## Installation

**Requirements:** Python 3.10+

```bash
git clone https://github.com/yourusername/pricepulse_lite.git
cd pricepulse_lite
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

---

## How to Run

```bash
python3 main.py
```

The script will check compliance for each URL, open each product page, extract the price, store it, compare to the previous day, and email you if the price dropped.

---

## Automation (cron — macOS)

To run every day at 07:00 automatically:

```bash
crontab -e
```

Add:

```
0 7 * * * /path/to/python3 "/path/to/pricepulse_lite/main.py" >> "/path/to/pricepulse_lite/cron.log" 2>&1
```

Find your Python path with `which python3`.

Check output any time with:

```bash
cat cron.log
```

---

## Email Alerts

Two types of emails are sent:

**Price drop alert** (per retailer, sent immediately):
```
🔻 Price Drop: [Product Name] — now 2,999.99 lei

  Previous Price: 3,299.99 lei
  Current Price : 2,999.99 lei
  You Save      : 300.00 lei (9.1%)
  Availability  : In Stock
  Link          : https://www.retailer.ro/...
```

**Daily summary** (sent at the end of every run):
```
💰 Best Price Today: [Product Name] — 2,999.99 lei

  2,999.99 lei  https://www.retailer-a.ro/...  ← BEST
  3,150.00 lei  https://www.retailer-b.ro/...
```

---

## Design Decisions

**Playwright for all page fetches.** Romanian e-commerce sites are heavily JavaScript-rendered. A plain HTTP request returns incomplete HTML with no price. Using a real headless browser ensures the price is fully loaded before extraction.

**Two-stage robots.txt check.** Some sites block urllib requests but allow browser requests. The compliance module tries urllib first (fast), then falls back to Playwright, and only skips the URL if both fail.

**Polite delay.** A random 5–15 second delay before each request avoids hammering servers and mimics human browsing behaviour. This is part of ethical scraping practice.

**Romanian/European number format handling.** Romanian sites use `.` as thousands separator and `,` as decimal (`1.299,99`). The extractor detects the format by finding which separator appears last, making it compatible with both Romanian and international formats.

**Previous price read before store.** The previous price is always fetched from the database before the new snapshot is written. This ensures the comparison is against the last known price, not the current one.

---

## Future Improvements

- **More retailers.** Some sites block robots.txt fetching by any method. If they open access in future, they can be added back to `config.py` without any code changes.
- **Price history chart.** The SQLite database stores every snapshot with a timestamp. A simple matplotlib chart of price over time per retailer could be added to the daily summary email.
- **Availability alert.** Currently availability is stored and displayed but not separately alerted on. An alert when a product comes back in stock would be a useful addition.


---

## Ethical Use Disclaimer

This project was built with ethical scraping as a core design principle, not an afterthought.

**What this tool does:**
- Checks `robots.txt` before every request, using two methods to ensure the check is accurate
- Skips any URL where permission cannot be verified — safe by default
- Sends one request per retailer per run — no crawling, no bulk downloading
- Waits a random 5–15 second delay before each request to avoid server load
- Identifies itself honestly with a custom user agent that includes a contact URL
- Monitors only publicly accessible product pages — no login bypass, no account access
- Stores data locally on your own machine — no third-party data sharing

**What this tool does not do:**
- Bypass authentication, paywalls, or access controls
- Scrape beyond the single product page being monitored
- Run at high frequency or in parallel in ways that could stress a server
- Collect or aggregate data beyond what is needed for personal price monitoring

**Intended use:** Personal price monitoring for a product you genuinely intend to purchase. This tool is designed to reduce manual checking, not to gain commercial advantage, resell data, or circumvent any platform's terms of service.

If a retailer's `robots.txt` or server behaviour indicates they do not want automated access, this tool respects that and skips them without making any request to their product pages.

---

## License

MIT License.
