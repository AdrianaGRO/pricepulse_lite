"""CONFIGURATION FILE - Central place for all configurable settings."""


# Product to monitor
PRODUCT_URLS = [
    "https://www.retailer-a.ro/your-product-url-here",
    "https://www.retailer-b.ro/your-product-url-here",
]

#Identify your bot honestly — this is part of ethical scraping.
USER_AGENT = "Mozilla/5.0 (compatible:PricePulseLite/1.0; +http://www.adrianagropan.com/bot)"

# Polite delay(seconds) - Random delay between DELAY_MIN and DELAY_MAX before each request. This avoids hammering the server and mimics human behaviour.
DELAY_MIN = 5
DELAY_MAX = 15

#Storage
DB_PATH = "prices.db"

#Logging
LOG_FILE = "pricepulse.log"

#Email alert settings (for price drops)
from dotenv import load_dotenv
import os
load_dotenv()

EMAIL_SENDER   = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER")