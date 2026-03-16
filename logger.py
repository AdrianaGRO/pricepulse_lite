"""Logger MODULE — Centralised logging for PricePulseLite."""

import logging
from config import LOG_FILE

def get_logger(name: str) -> logging.Logger:
    """Create and return a configured logger.
    
    Args:
        name (str): this is typically the module name, e.g. "scraper", "storage", etc.
        
    Returns:
        logging.Logger: a configured logger instance that writes to both terminal and log file."""
        
    logger = logging.getLogger(name)
    
    #Guard: only add handlers once, even if get_logger is called multiple times.
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)-8s] %(name)s — %(message)s",
            datefmt= "%Y-%m-%d %H:%M:%S"
        )
        #File handler - appends to pricepulse.log
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        
        #CLI handler - prints to terminal
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
    return logger