"""
config.py - Centralized Configuration Module
=============================================
Manages all configuration settings for the crypto data pipeline.
Uses environment variables with sensible defaults for flexibility.

Environment Variables:
    COINGECKO_API_URL : Base URL for the CoinGecko API
    CRYPTO_COINS      : Comma-separated list of coin IDs to track
    CURRENCY          : Target fiat currency for price conversion
    DB_PATH           : Path to the SQLite database file
    LOG_LEVEL         : Logging verbosity (DEBUG, INFO, WARNING, ERROR)
    LOG_DIR           : Directory for log files
    API_RETRY_COUNT   : Number of retry attempts on API failure
    API_RETRY_DELAY   : Seconds to wait between retries
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Load environment variables from .env file (if present)
# ---------------------------------------------------------------------------
load_dotenv()

# ---------------------------------------------------------------------------
# Project paths — all paths are relative to the project root
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = PROJECT_ROOT / "db"
LOG_DIR = Path(os.getenv("LOG_DIR", str(PROJECT_ROOT / "logs")))

# Ensure required directories exist at import time
DB_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# API Configuration
# ---------------------------------------------------------------------------
COINGECKO_API_URL = os.getenv(
    "COINGECKO_API_URL",
    "https://api.coingecko.com/api/v3"
)

# Coins to track — can be overridden via environment variable
CRYPTO_COINS = os.getenv(
    "CRYPTO_COINS",
    "bitcoin,ethereum,solana,cardano,polkadot,chainlink,avalanche-2,polygon-pos"
).split(",")

# Target fiat currency
CURRENCY = os.getenv("CURRENCY", "usd")

# ---------------------------------------------------------------------------
# Database Configuration
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("DB_PATH", str(DB_DIR / "crypto_data.db"))

# ---------------------------------------------------------------------------
# Retry / Resilience Configuration
# ---------------------------------------------------------------------------
API_RETRY_COUNT = int(os.getenv("API_RETRY_COUNT", "3"))
API_RETRY_DELAY = int(os.getenv("API_RETRY_DELAY", "5"))

# ---------------------------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------------------------
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()


def setup_logging(name: str = "crypto_pipeline") -> logging.Logger:
    """
    Configure and return a named logger with both file and console handlers.

    Args:
        name: Logger name (appears in log messages for identification).

    Returns:
        A configured logging.Logger instance.
    """
    logger = logging.getLogger(name)

    # Avoid adding duplicate handlers if called multiple times
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    # Formatter — includes timestamp, logger name, level, and message
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(name)-20s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # --- File handler (rotating logs are overkill for this project) ---
    log_file = LOG_DIR / f"{name}.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)          # capture everything to file
    file_handler.setFormatter(formatter)

    # --- Console handler ---
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
