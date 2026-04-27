"""
store_data.py - Data Storage Module
=====================================
Handles all SQLite database operations for the crypto data pipeline.

Responsibilities:
    • Create and manage the database schema
    • Append new records (preserving historical data)
    • Provide query utilities for the dashboard
    • Ensure data integrity with transactions
"""

import sqlite3
import pandas as pd
from typing import Optional
from contextlib import contextmanager

from scripts.config import DB_PATH, setup_logging

# Initialize module-level logger
logger = setup_logging("store_data")

# ---------------------------------------------------------------------------
# Database Schema Definition
# ---------------------------------------------------------------------------
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS crypto_prices (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    coin_id             TEXT    NOT NULL,
    symbol              TEXT    NOT NULL,
    name                TEXT    NOT NULL,
    price_usd           REAL    NOT NULL,
    market_cap          REAL,
    total_volume        REAL,
    pct_change_1h       REAL    DEFAULT 0.0,
    pct_change_24h      REAL    DEFAULT 0.0,
    pct_change_7d       REAL    DEFAULT 0.0,
    market_cap_rank     INTEGER,
    volatility_indicator REAL   DEFAULT 0.0,
    timestamp           TEXT    NOT NULL
);
"""

# Index for faster time-series queries on the dashboard
CREATE_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_crypto_prices_coin_ts
ON crypto_prices (coin_id, timestamp);
"""


@contextmanager
def get_db_connection(db_path: Optional[str] = None):
    """
    Context manager for SQLite connections with automatic commit/rollback.

    Usage::

        with get_db_connection() as conn:
            conn.execute("SELECT * FROM crypto_prices")

    Args:
        db_path: Override path to the SQLite database file.
    """
    db = db_path or DB_PATH
    conn = None
    try:
        conn = sqlite3.connect(db)
        conn.execute("PRAGMA journal_mode=WAL;")   # better concurrency
        conn.execute("PRAGMA foreign_keys=ON;")
        yield conn
        conn.commit()
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()


def initialize_database(db_path: Optional[str] = None) -> None:
    """
    Create the database schema if it doesn't already exist.

    This is safe to call multiple times — uses IF NOT EXISTS.

    Args:
        db_path: Override path to the SQLite database file.
    """
    logger.info("Initializing database at: %s", db_path or DB_PATH)

    with get_db_connection(db_path) as conn:
        conn.execute(CREATE_TABLE_SQL)
        conn.execute(CREATE_INDEX_SQL)

    logger.info("Database schema initialized successfully.")


def store_dataframe(
    df: pd.DataFrame,
    db_path: Optional[str] = None,
) -> int:
    """
    Append a DataFrame of crypto price records to the database.

    Args:
        df: Transformed DataFrame from transform_data module.
        db_path: Override path to the SQLite database file.

    Returns:
        Number of rows successfully inserted.

    Raises:
        ValueError: If the DataFrame is empty.
        sqlite3.Error: On database write failures.
    """
    if df.empty:
        logger.warning("Received empty DataFrame — nothing to store.")
        raise ValueError("Cannot store an empty DataFrame.")

    logger.info("Storing %d records to database...", len(df))

    # Ensure the schema exists before writing
    initialize_database(db_path)

    # Select only columns that match our schema
    schema_columns = [
        "coin_id", "symbol", "name", "price_usd", "market_cap",
        "total_volume", "pct_change_1h", "pct_change_24h",
        "pct_change_7d", "market_cap_rank", "volatility_indicator",
        "timestamp",
    ]
    available = [col for col in schema_columns if col in df.columns]
    df_to_store = df[available].copy()

    with get_db_connection(db_path) as conn:
        rows_before = conn.execute(
            "SELECT COUNT(*) FROM crypto_prices"
        ).fetchone()[0]

        # Use pandas to_sql for robust insertion
        df_to_store.to_sql(
            "crypto_prices",
            conn,
            if_exists="append",  # IMPORTANT: append mode preserves history
            index=False,
        )

        rows_after = conn.execute(
            "SELECT COUNT(*) FROM crypto_prices"
        ).fetchone()[0]

    inserted = rows_after - rows_before
    logger.info(
        "Successfully inserted %d rows. Total rows in DB: %d",
        inserted, rows_after,
    )
    return inserted


def query_latest_prices(db_path: Optional[str] = None) -> pd.DataFrame:
    """
    Retrieve the most recent price record for each coin.

    Returns:
        DataFrame with the latest price snapshot per coin.
    """
    sql = """
    SELECT * FROM crypto_prices
    WHERE (coin_id, timestamp) IN (
        SELECT coin_id, MAX(timestamp)
        FROM crypto_prices
        GROUP BY coin_id
    )
    ORDER BY market_cap_rank;
    """
    with get_db_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn)


def query_price_history(
    coin_id: str,
    limit: int = 500,
    db_path: Optional[str] = None,
) -> pd.DataFrame:
    """
    Retrieve historical price data for a specific coin.

    Args:
        coin_id: CoinGecko coin identifier (e.g., "bitcoin").
        limit: Maximum number of records to return.
        db_path: Override path to the SQLite database file.

    Returns:
        DataFrame with historical prices sorted by timestamp.
    """
    sql = """
    SELECT * FROM crypto_prices
    WHERE coin_id = ?
    ORDER BY timestamp DESC
    LIMIT ?;
    """
    with get_db_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=[coin_id, limit])


def query_all_data(db_path: Optional[str] = None) -> pd.DataFrame:
    """
    Retrieve all records from the crypto_prices table.

    Returns:
        Full DataFrame of all historical data.
    """
    sql = "SELECT * FROM crypto_prices ORDER BY timestamp DESC, market_cap_rank;"
    with get_db_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn)


def get_available_coins(db_path: Optional[str] = None) -> list[str]:
    """
    Get a list of all unique coin IDs in the database.

    Returns:
        Sorted list of coin ID strings.
    """
    sql = "SELECT DISTINCT coin_id FROM crypto_prices ORDER BY coin_id;"
    with get_db_connection(db_path) as conn:
        result = conn.execute(sql).fetchall()
    return [row[0] for row in result]


# ---------------------------------------------------------------------------
# Standalone execution — initialize the database
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    initialize_database()
    print(f"Database ready at: {DB_PATH}")

    # Show current state
    df = query_all_data()
    print(f"Total records: {len(df)}")
    if not df.empty:
        print(df.head(10).to_string(index=False))
