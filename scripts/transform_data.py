"""
transform_data.py - Data Transformation Module
================================================
Converts raw JSON API responses into clean, structured Pandas DataFrames
with calculated metrics and proper typing.

Transformations performed:
    1. Flatten nested JSON into a tabular DataFrame
    2. Add ingestion timestamp (UTC)
    3. Rename & select relevant columns
    4. Calculate derived metrics (percentage changes, rankings)
    5. Handle missing values and type casting
"""

import pandas as pd
from datetime import datetime, timezone
from typing import Optional

from scripts.config import setup_logging

# Initialize module-level logger
logger = setup_logging("transform_data")


def transform_crypto_data(
    raw_data: list[dict],
    timestamp: Optional[datetime] = None,
) -> pd.DataFrame:
    """
    Transform raw CoinGecko API data into a clean, analysis-ready DataFrame.

    Args:
        raw_data: List of coin dictionaries from the CoinGecko API.
        timestamp: Optional override for the ingestion timestamp.
                   Defaults to the current UTC time.

    Returns:
        A Pandas DataFrame with the following columns:
            - coin_id        : CoinGecko identifier (e.g., "bitcoin")
            - symbol         : Ticker symbol (e.g., "btc")
            - name           : Full coin name (e.g., "Bitcoin")
            - price_usd      : Current price in USD
            - market_cap     : Market capitalization in USD
            - total_volume   : 24-hour trading volume in USD
            - pct_change_1h  : Price change percentage (1 hour)
            - pct_change_24h : Price change percentage (24 hours)
            - pct_change_7d  : Price change percentage (7 days)
            - market_cap_rank: Global market cap ranking
            - timestamp      : UTC ingestion timestamp

    Raises:
        ValueError: If raw_data is empty or None.
    """
    # ----- Input validation -----
    if not raw_data:
        logger.error("Received empty or None data for transformation.")
        raise ValueError("Cannot transform empty data. Check the fetch step.")

    logger.info("Transforming data for %d coins...", len(raw_data))

    # ----- Step 1: Create DataFrame from raw JSON -----
    df = pd.DataFrame(raw_data)
    logger.debug("Raw DataFrame shape: %s", df.shape)

    # ----- Step 2: Select and rename relevant columns -----
    # Map API field names to our clean schema
    column_mapping = {
        "id": "coin_id",
        "symbol": "symbol",
        "name": "name",
        "current_price": "price_usd",
        "market_cap": "market_cap",
        "total_volume": "total_volume",
        "price_change_percentage_1h_in_currency": "pct_change_1h",
        "price_change_percentage_24h_in_currency": "pct_change_24h",
        "price_change_percentage_7d_in_currency": "pct_change_7d",
        "market_cap_rank": "market_cap_rank",
    }

    # Only select columns that actually exist in the response
    available_cols = {k: v for k, v in column_mapping.items() if k in df.columns}
    missing_cols = set(column_mapping.keys()) - set(available_cols.keys())

    if missing_cols:
        logger.warning("Missing columns in API response: %s", missing_cols)

    df = df[list(available_cols.keys())].rename(columns=available_cols)

    # ----- Step 3: Handle fallback percentage change columns -----
    # CoinGecko sometimes returns 24h change under a different key
    if "pct_change_24h" not in df.columns and "price_change_percentage_24h" in pd.DataFrame(raw_data).columns:
        df["pct_change_24h"] = pd.DataFrame(raw_data)["price_change_percentage_24h"]
        logger.debug("Used fallback column for pct_change_24h.")

    # ----- Step 4: Add ingestion timestamp -----
    ingestion_time = timestamp or datetime.now(timezone.utc)
    df["timestamp"] = ingestion_time.strftime("%Y-%m-%d %H:%M:%S")
    logger.debug("Ingestion timestamp set to: %s", df["timestamp"].iloc[0])

    # ----- Step 5: Type casting and missing value handling -----
    numeric_cols = [
        "price_usd", "market_cap", "total_volume",
        "pct_change_1h", "pct_change_24h", "pct_change_7d",
        "market_cap_rank",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Fill missing percentage changes with 0.0 (indicates no data, not zero change)
    pct_cols = ["pct_change_1h", "pct_change_24h", "pct_change_7d"]
    for col in pct_cols:
        if col in df.columns:
            df[col] = df[col].fillna(0.0).round(4)

    # ----- Step 6: Calculate additional derived metrics -----
    # Volatility indicator: absolute spread between 1h and 24h change
    if "pct_change_1h" in df.columns and "pct_change_24h" in df.columns:
        df["volatility_indicator"] = (
            (df["pct_change_24h"] - df["pct_change_1h"]).abs().round(4)
        )
        logger.debug("Calculated volatility indicator.")

    # ----- Step 7: Sort by market cap rank -----
    if "market_cap_rank" in df.columns:
        df = df.sort_values("market_cap_rank").reset_index(drop=True)

    logger.info(
        "Transformation complete. Output shape: %s. Columns: %s",
        df.shape, list(df.columns),
    )

    return df


# ---------------------------------------------------------------------------
# Standalone execution — useful for testing with sample data
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Sample data for quick local testing
    sample = [
        {
            "id": "bitcoin",
            "symbol": "btc",
            "name": "Bitcoin",
            "current_price": 67500.0,
            "market_cap": 1330000000000,
            "total_volume": 25000000000,
            "price_change_percentage_24h": 1.23,
            "market_cap_rank": 1,
        },
        {
            "id": "ethereum",
            "symbol": "eth",
            "name": "Ethereum",
            "current_price": 3200.0,
            "market_cap": 385000000000,
            "total_volume": 12000000000,
            "price_change_percentage_24h": -0.45,
            "market_cap_rank": 2,
        },
    ]

    df = transform_crypto_data(sample)
    print(df.to_string(index=False))
