"""STORAGE MODULE — Handles saving and retrieving product data. Price history is stored in a local SQLite database (prices.db)."""


import sqlite3
from datetime import datetime

from config import DB_PATH
from logger import get_logger

logger = get_logger("storage")


def _ensure_table(cursor) -> None:
    """Create the price_history table and url column if they don't exist yet."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS price_history (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT    NOT NULL,
            price        REAL,
            availability TEXT,
            url          TEXT,
            timestamp    TEXT    NOT NULL
        )
    """)
    try:
        cursor.execute("ALTER TABLE price_history ADD COLUMN url TEXT")
    except Exception:
        pass  # Column already exists

#Store the data

def store_product(data:dict) -> None:
    """Append a price snapshot to the database.
    
    Args:
        data (dict): Must contain keys "name", "price", "availability".
        
    """
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    _ensure_table(cursor)

    # Add url column if database already existed without it
    try:
        cursor.execute("ALTER TABLE price_history ADD COLUMN url TEXT")
    except Exception:
        pass
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    #Duplicate guard: same product name + same timestamp
    cursor.execute(
        "SELECT id FROM price_history WHERE name = ? AND timestamp = ?",
        (data["name"], timestamp)
    )
    
    if cursor.fetchone():
        logger.warning(f"Duplicate row skipped: '{data['name']}' @ {timestamp}")
        conn.close()
        return
    
    cursor.execute(
    """
    INSERT INTO price_history (name, price, availability, url, timestamp)
    VALUES (?, ?, ?, ?, ?)
    """
    , (data["name"], data["price"], data["availability"], data.get("url", ""), timestamp)
    )
    
    conn.commit()
    conn.close()
    
    logger.info(f"Stored -> {data['name']} | {data['price']} lei | {data['availability']}")


#Retrieve

def get_previous_prices(name: str) -> float | None:
    """Return the most recent price for a given product name.
    Used by main.py to compare against the freshly scraped price.

    Args:
        name (str): Product name to search for.
    Returns:
        float | None: The most recent price if found, else None.
    """

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    _ensure_table(cursor)

    cursor.execute(
        """
        SELECT price FROM price_history
        WHERE name = ?
        ORDER BY timestamp DESC
        LIMIT 1
        """,
        (name,)
    )

    result = cursor.fetchone()
    conn.close()

    if result:
        logger.info(f"Previous price for '{name}': {result[0]} lei")
        return result[0]

    logger.info(f"No previous price found for '{name}' — this is the first entry.")
    return None


def get_all_latest_prices() -> list[dict]:
    """Return the most recent price snapshot for every tracked product name.

    Returns:
        list[dict]: Each dict has keys: name, price, availability, url, timestamp.
                    Sorted by price ascending (cheapest first).
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    _ensure_table(cursor)

    cursor.execute("""
        SELECT name, price, availability, url, timestamp
        FROM price_history
        WHERE id IN (
            SELECT MAX(id) FROM price_history GROUP BY name
        )
        ORDER BY price ASC
    """)

    rows = cursor.fetchall()
    conn.close()

    results = [
        {
            "name": row[0],
            "price": row[1],
            "availability": row[2],
            "url": row[3] or "",
            "timestamp": row[4],
        }
        for row in rows
    ]

    logger.info(f"get_all_latest_prices: {len(results)} retailer(s) found.")
    return results


if __name__ == "__main__":
    import time

    print("Testing storage.py...\n")

    test_data = {
        "name": "Product Name [TEST]",
        "price": 1299.99,
        "availability": "In Stock",
    }

    # Store first entry
    store_product(test_data)

    # Retrieve and print
    prev = get_previous_prices(test_data["name"])
    print(f"Previous price retrieved: {prev}")

    # Simulate a price drop
    time.sleep(1)   # ensure different timestamp
    test_data["price"] = 1199.99
    store_product(test_data)

    prev2 = get_previous_prices(test_data["name"])
    print(f"After second store, previous price: {prev2}")

    print("\n✅ Storage test complete. Check prices.db to inspect the rows.")
