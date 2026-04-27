"""
fetch_data.py - Data Ingestion Module
======================================
Fetches real-time cryptocurrency market data from the CoinGecko public API.

Features:
    • Automatic retry with exponential back-off on transient failures
    • Rate-limit awareness (CoinGecko free tier: ~10-30 req/min)
    • Structured JSON output ready for transformation
    • Comprehensive logging for debugging and audit trails

CoinGecko API endpoint used:
    GET /coins/markets?vs_currency=usd&ids=bitcoin,ethereum,...
    Returns: price, market cap, volume, 24h change, etc.
"""

import time
import requests
from typing import Optional

from scripts.config import (
    COINGECKO_API_URL,
    CRYPTO_COINS,
    CURRENCY,
    API_RETRY_COUNT,
    API_RETRY_DELAY,
    setup_logging,
)

# Initialize module-level logger
logger = setup_logging("fetch_data")


def fetch_crypto_data(
    coins: Optional[list] = None,
    currency: Optional[str] = None,
) -> list[dict]:
    """
    Fetch current market data for the specified cryptocurrencies.

    Args:
        coins: List of CoinGecko coin IDs (e.g., ["bitcoin", "ethereum"]).
               Defaults to CRYPTO_COINS from config.
        currency: Target fiat currency (e.g., "usd").
                  Defaults to CURRENCY from config.

    Returns:
        A list of dictionaries, each containing market data for one coin.

    Raises:
        requests.exceptions.RequestException: If all retry attempts fail.

    Example response element::

        {
            "id": "bitcoin",
            "symbol": "btc",
            "name": "Bitcoin",
            "current_price": 67234.0,
            "market_cap": 1324567890123,
            "total_volume": 23456789012,
            "price_change_percentage_24h": 2.34,
            ...
        }
    """
    coins = coins or CRYPTO_COINS
    currency = currency or CURRENCY

    # Build the API request URL and parameters
    endpoint = f"{COINGECKO_API_URL}/coins/markets"
    params = {
        "vs_currency": currency,
        "ids": ",".join(coins),
        "order": "market_cap_desc",         # sort by market cap
        "per_page": len(coins),             # one page is enough
        "page": 1,
        "sparkline": "false",               # we don't need sparkline data
        "price_change_percentage": "1h,24h,7d",  # additional % change metrics
    }

    logger.info(
        "Fetching data for %d coins: %s (currency=%s)",
        len(coins), ", ".join(coins), currency,
    )

    # ----- Retry loop with exponential back-off -----
    last_exception = None
    for attempt in range(1, API_RETRY_COUNT + 1):
        try:
            logger.debug("Attempt %d/%d — GET %s", attempt, API_RETRY_COUNT, endpoint)

            response = requests.get(endpoint, params=params, timeout=30)

            # Handle HTTP-level errors
            if response.status_code == 429:
                # Rate limited — wait longer before retrying
                wait_time = API_RETRY_DELAY * attempt * 2
                logger.warning(
                    "Rate limited (429). Waiting %d seconds before retry...",
                    wait_time,
                )
                time.sleep(wait_time)
                continue

            response.raise_for_status()  # raises HTTPError for 4xx/5xx

            data = response.json()

            # Validate response structure
            if not isinstance(data, list):
                raise ValueError(
                    f"Unexpected API response type: {type(data).__name__}. "
                    "Expected a list of coin objects."
                )

            logger.info(
                "Successfully fetched data for %d coins on attempt %d.",
                len(data), attempt,
            )
            return data

        except requests.exceptions.ConnectionError as exc:
            last_exception = exc
            logger.error("Connection error on attempt %d: %s", attempt, exc)
        except requests.exceptions.Timeout as exc:
            last_exception = exc
            logger.error("Request timed out on attempt %d: %s", attempt, exc)
        except requests.exceptions.HTTPError as exc:
            last_exception = exc
            logger.error("HTTP error on attempt %d: %s", attempt, exc)
        except ValueError as exc:
            last_exception = exc
            logger.error("Data validation error on attempt %d: %s", attempt, exc)
        except Exception as exc:  # noqa: BLE001 — catch-all for unexpected errors
            last_exception = exc
            logger.error("Unexpected error on attempt %d: %s", attempt, exc)

        # Wait before the next retry (exponential back-off)
        if attempt < API_RETRY_COUNT:
            wait_time = API_RETRY_DELAY * (2 ** (attempt - 1))
            logger.info("Retrying in %d seconds...", wait_time)
            time.sleep(wait_time)

    # All retries exhausted
    logger.critical(
        "All %d attempts failed. Last error: %s", API_RETRY_COUNT, last_exception
    )
    raise requests.exceptions.RequestException(
        f"Failed to fetch crypto data after {API_RETRY_COUNT} attempts. "
        f"Last error: {last_exception}"
    )


# ---------------------------------------------------------------------------
# Standalone execution — useful for quick testing
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import json

    result = fetch_crypto_data()
    print(json.dumps(result, indent=2))
