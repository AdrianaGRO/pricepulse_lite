"""EXTRACTOR MODULE — Parses HTML and extracts product name, price, availability.
"""

import re
from bs4 import BeautifulSoup

from logger import get_logger

logger = get_logger("extractor")

MIN_PRICE = 1000.00

#Price Cleaner

def clean_price(price_str: str) -> float:
    """Convert the raw price into a float. Take cares of the different formats used by Romanian e-commerce sites:
    
    "1.299,99 lei"  →  1299.99"
    "1,299.99 RON"  →  1299.99
    "1299.99"       →  1299.99
    "1 299,99"      →  1299.99  (space as thousands separator)
    
    Args:
        price_str (str): The raw price string scraped from the page.
        
    returns:
        float: The normalised price.
    """
    #Keep only digits, commas, dots and spaces
    cleaned = re.sub(r"[^\d.,\s]", "", price_str.strip())
    
    #Remove spaces (thousands separator variant: "1 299,99")
    cleaned = cleaned.replace(" ", "")
    
    if not cleaned:
        return None
    
    if "," in cleaned and "." in cleaned:
        # Determine format by which separator appears last:
        # Last separator is the decimal → e.g. "1.299,99" (European) or "1,299.99" (US)
        last_comma = cleaned.rfind(",")
        last_dot = cleaned.rfind(".")
        if last_dot > last_comma:
            # US format: "1,299.99" → comma is thousands, dot is decimal
            cleaned = cleaned.replace(",", "")
        else:
            # European format: "1.299,99" → dot is thousands, comma is decimal
            cleaned = cleaned.replace(".", "").replace(",", ".")
        
    elif "," in cleaned:
        #Only a comma: treat as decimal separator  →  1299,99 → 1299.99
        cleaned = cleaned.replace(",", ".")
    #If only dots remain, it's already standard float format.
    try:
        return float(cleaned)
    except ValueError:
        return None


#Main Extractor

def extract_product(html: str) -> dict:
    """Extract product name, price and availability from a page's HTML.

    Strategy: try specific selectors first, then fall back to generic ones.
    This makes the extractor resilient across different retailers.

    Args:
        html (str): Full rendered HTML of the product page.
        
    Returns:
        dict:{
            "name": str,
            "price": float,
            "availability": str
        } 
    """
    
    soup = BeautifulSoup(html, "html.parser")
    
    #Product name:
    name = None
    
    #specific selectors for name
    title = soup.find("h1", class_= re.compile(r"page-header", re.I))
    
    #generic fallback for name
    generic_title = (
        soup.find(itemprop="name")
        or soup.find("h1", class_=re.compile(r"product.?title|product.?name", re.I))
        or soup.find("h1")
    )
    
    for candidate in [title, generic_title]:
        if candidate:
            text = candidate.get_text(strip=True)
            if text:
                name = text
                break
    logger.info(f"Extracted name: {name}")
    
    #Price:
    price = None
    price_str = None

    # Generic corner case: price split between integer and decimal spans
    price_int = soup.find("span", class_=re.compile(r"price", re.I))
    price_dec = soup.find("span", class_=re.compile(r"decimal", re.I))
    if price_int and price_dec:
        int_part = price_int.get_text(strip=True)
        dec_part = price_dec.get_text(strip=True)
        price_str = f"{int_part},{dec_part}"
        logger.info(f"Combined price string from separate spans: {price_str!r}")
        # Guard: discard if price below MIN_PRICE
        if price_str:
            candidate = clean_price(price_str)
            if candidate is not None and candidate < MIN_PRICE:
                logger.warning(f"Combined-span price {candidate} below MIN_PRICE — discarding.")
                price_str = None

    #specific selectors for price
    if not price_str:
        price_block = soup.find("p", class_=re.compile(r"product-new-price", re.I))
        if price_block:
            parts = [t.strip() for t in price_block.stripped_strings if t.strip()]
            raw = "".join(parts)
            if any(c.isdigit() for c in raw):
                price_str = raw
                logger.info(f"Raw price string extracted: {raw!r}")

    #generic fallback for price
    if not price_str:
        generic_price_candidates = [
            soup.find(itemprop="price"),
            soup.find("span", class_=re.compile(r"price", re.I)),
            soup.find("p", class_=re.compile(r"price", re.I)),
        ]
        for candidate in generic_price_candidates:
            if candidate:
                raw = candidate.get_text(strip=True)
                if raw and any(c.isdigit() for c in raw):
                    price_str = raw
                    logger.info(f"Generic price string extracted: {raw!r}")
                    break
    if price_str:
        price = clean_price(price_str)
        if price is not None:
            logger.info(f"Cleaned price: {price}")
        else:
            logger.warning(f"Failed to clean price string {price_str!r}")
            
            
#   Availability:
    availability = "Unknown"
    
    IN_STOCK_KEYWORDS = {"stoc", "in stoc", "disponibil", "in_stock", "available"}
    OUT_OF_STOCK_KEYWORDS = {"indisponibil", "out of stock", "out_of_stock", "unavailable"}
    
    availability_candidates = [
        soup.find(itemprop="availability"),
        soup.find(class_ = re.compile(r"availability|stock|status", re.I)),
        soup.find("span", class_ = re.compile(r"stoc|stock")),
    ]
    
    for candidate in availability_candidates:
        if candidate:
            text = (
                candidate.get("content", "") or candidate.get_text(strip=True)
            ).lower()
            
            if any(term in text for term in IN_STOCK_KEYWORDS):
                availability = "In Stock"
                break
            elif any(term in text for term in OUT_OF_STOCK_KEYWORDS):
                availability = "Out of Stock"
                break
    logger.info(f"Extracted availability: {availability}")
    
    if price is not None and price < MIN_PRICE:
        logger.warning(f"Extracted price {price} is below MIN_PRICE ({MIN_PRICE}) — discarding.")
        price = None
    
    result = {
        "name" : name or "Unknown",
        "price" : price,
        "availability" : availability
    
    }
    
    return result

#Test
if __name__ == "__main__":
    print("=" * 60)
    print(" PRICEPULSE LITE — Extractor Test")
    print("=" * 60)
    
    tests = [
        ("1.299,99 lei", 1299.99),
        ("1,299.99 RON", 1299.99),
        ("1299.99", 1299.99),
        ("8299,99 LEI ", 8299.99),
        ("invalid price", None),
    ]
    
    all_ok = True
    for raw, expected in tests:
        try:
            got = clean_price(raw)
        except Exception as e:
            got = None
        status = "✅" if got == expected else "❌"
        print(f"  {status}  clean_price({raw!r}) = {got}  (expected {expected})")
        if got != expected:
            all_ok = False
            
    print("\nAll price tests passed!" if all_ok else "\n⚠️  Some price tests failed.")
    
    
    #Test extract_product with a sample HTML snippet
    sample_html = """
    <html><body>
    <h1 class="page-header">Product Name [TEST]</h1>
    <p class="product-new-price">1.299,99 lei</p>
    <span class="stoc">In stoc</span>
    </body></html>
    """
    
    print("\nTesting extract_product() with sample HTML:")
    result = extract_product(sample_html)
    print(f"  Name         : {result['name']}")
    print(f"  Price        : {result['price']}")
    print(f"  Availability : {result['availability']}")


