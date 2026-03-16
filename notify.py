"""NOTIFY MODULE — Sends email alerts for price drops and best price summary."""

import smtplib
from email.mime.text import MIMEText

from config import EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER
from logger import get_logger

logger = get_logger("notify")


def _send_email(subject: str, body: str) -> None:
    """Internal helper — sends a plain text email."""
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECEIVER
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.send_message(msg)
        logger.info(f"Email sent to {EMAIL_RECEIVER}: {subject}")
    except Exception as e:
        logger.error(f"Failed to send email: {e}")


def send_alert(name: str, previous_price: float, current_price: float, availability: str, url: str = "") -> None:
    """Send an email alert only if the price has dropped.

    Args:
        name (str): Product name.
        previous_price (float): Last recorded price.
        current_price (float): Freshly scraped price.
        availability (str): Current availability status.
        url (str): Product page URL.
    """

    # Price went up — log it, but do not email
    if current_price > previous_price:
        increase = current_price - previous_price
        pct = (increase / previous_price) * 100
        logger.info(f"Price increased by {increase:.2f} lei ({pct:.1f}%) — no alert sent.")
        return

    # Price unchanged — nothing to do
    if current_price == previous_price:
        logger.info("Price unchanged — no alert sent.")
        return

    # Price dropped — send the alert
    drop = previous_price - current_price
    pct = (drop / previous_price) * 100
    logger.info(f"Price dropped by {drop:.2f} lei ({pct:.1f}%) — sending alert...")

    subject = f"🔻 Price Drop: {name} — now {current_price:.2f} lei"
    body = f"""\
Hello Adriana,

Good news! A product you are tracking just dropped in price.

  Product       : {name}
  Previous Price: {previous_price:.2f} lei
  Current Price : {current_price:.2f} lei
  You Save      : {drop:.2f} lei ({pct:.1f}%)
  Availability  : {availability}
  Link          : {url if url else 'N/A'}

PricePulse Lite
"""
    _send_email(subject, body)


def send_best_price_alert(results: list[dict]) -> None:
    """Send a daily summary email highlighting the lowest price across all retailers.

    Args:
        results (list[dict]): Each dict must have keys: url, data (with name, price, availability).
    """
    if not results:
        logger.warning("send_best_price_alert: no results to report.")
        return

    sorted_results = sorted(results, key=lambda r: r["data"]["price"])
    best = sorted_results[0]
    best_price = best["data"]["price"]
    best_url = best["url"]
    best_availability = best["data"]["availability"]
    name = best["data"]["name"]

    # Build comparison table
    rows = ""
    for r in sorted_results:
        price = r["data"]["price"]
        url = r["url"]
        marker = "  ← BEST" if price == best_price else ""
        rows += f"  {price:.2f} lei  {url}{marker}\n"

    subject = f"💰 Best Price Today: {name} — {best_price:.2f} lei"
    body = f"""\
Hello Adriana,

Here is today’s price comparison for: {name}

{rows}
Best deal    : {best_price:.2f} lei
Availability : {best_availability}
Link         : {best_url}

PricePulse Lite
"""
    _send_email(subject, body)


# Test
if __name__ == "__main__":
    print("=" * 60)
    print(" PRICEPULSE LITE — Notify Test")
    print("=" * 60)
    send_alert(
        name="Product Name [TEST]",
        previous_price=1299.99,
        current_price=1199.99,
        availability="In Stock",
        url="https://www.retailer-a.ro/your-product-url-here",
    )
