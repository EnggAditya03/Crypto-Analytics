"""
pipeline.py - End-to-End Pipeline Orchestrator
================================================
Runs the complete crypto data pipeline: Fetch → Transform → Store.

This module can be executed:
    1. Directly via command line: `python -m scripts.pipeline`
    2. Imported by the Airflow DAG for task-level execution
    3. Called programmatically from other scripts

Each step is isolated into its own function so Airflow can run
them as independent tasks with proper dependency tracking.
"""

import sys
import traceback
from datetime import datetime, timezone

from scripts.config import setup_logging
from scripts.fetch_data import fetch_crypto_data
from scripts.transform_data import transform_crypto_data
from scripts.store_data import store_dataframe, initialize_database

# Initialize module-level logger
logger = setup_logging("pipeline")


def run_fetch() -> list[dict]:
    """
    Pipeline Step 1: Fetch raw data from CoinGecko API.

    Returns:
        Raw JSON data as a list of dictionaries.

    Raises:
        Exception: Propagates any fetch errors after logging.
    """
    logger.info("=" * 60)
    logger.info("STEP 1: DATA INGESTION")
    logger.info("=" * 60)

    try:
        raw_data = fetch_crypto_data()
        logger.info(
            "Fetch complete — received %d coin records.", len(raw_data)
        )
        return raw_data
    except Exception as exc:
        logger.error("Fetch step failed: %s", exc)
        raise


def run_transform(raw_data: list[dict]):
    """
    Pipeline Step 2: Transform raw data into a clean DataFrame.

    Args:
        raw_data: Output from run_fetch().

    Returns:
        Cleaned Pandas DataFrame ready for storage.

    Raises:
        Exception: Propagates any transformation errors after logging.
    """
    logger.info("=" * 60)
    logger.info("STEP 2: DATA TRANSFORMATION")
    logger.info("=" * 60)

    try:
        import pandas as pd
        df = transform_crypto_data(raw_data)
        logger.info("Transform complete — DataFrame shape: %s", df.shape)

        # Log a preview of the transformed data
        logger.debug("\n%s", df.to_string(index=False))
        return df
    except Exception as exc:
        logger.error("Transform step failed: %s", exc)
        raise


def run_store(df) -> int:
    """
    Pipeline Step 3: Store transformed data in SQLite.

    Args:
        df: Output from run_transform().

    Returns:
        Number of rows inserted.

    Raises:
        Exception: Propagates any storage errors after logging.
    """
    logger.info("=" * 60)
    logger.info("STEP 3: DATA STORAGE")
    logger.info("=" * 60)

    try:
        initialize_database()
        rows_inserted = store_dataframe(df)
        logger.info("Store complete — %d rows inserted.", rows_inserted)
        return rows_inserted
    except Exception as exc:
        logger.error("Store step failed: %s", exc)
        raise


def run_pipeline() -> dict:
    """
    Execute the full pipeline: Fetch → Transform → Store.

    Returns:
        A summary dictionary with pipeline execution details::

            {
                "status": "success" | "failed",
                "coins_fetched": int,
                "rows_inserted": int,
                "timestamp": str,
                "error": str | None,
            }
    """
    start_time = datetime.now(timezone.utc)
    logger.info("=" * 70)
    logger.info("CRYPTO DATA PIPELINE — STARTING")
    logger.info("Execution time (UTC): %s", start_time.isoformat())
    logger.info("=" * 70)

    summary = {
        "status": "failed",
        "coins_fetched": 0,
        "rows_inserted": 0,
        "timestamp": start_time.isoformat(),
        "error": None,
    }

    try:
        # Step 1: Fetch
        raw_data = run_fetch()
        summary["coins_fetched"] = len(raw_data)

        # Step 2: Transform
        df = run_transform(raw_data)

        # Step 3: Store
        rows = run_store(df)
        summary["rows_inserted"] = rows

        # All steps succeeded
        summary["status"] = "success"

    except Exception as exc:
        summary["error"] = str(exc)
        logger.error("Pipeline failed: %s", exc)
        logger.debug("Full traceback:\n%s", traceback.format_exc())
        # Re-raise so Airflow (or the caller) can handle the failure
        raise

    finally:
        elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
        logger.info("=" * 70)
        logger.info(
            "PIPELINE %s in %.2f seconds",
            summary["status"].upper(),
            elapsed,
        )
        logger.info("Summary: %s", summary)
        logger.info("=" * 70)

    return summary


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        result = run_pipeline()
        print(f"\n[SUCCESS] Pipeline completed successfully!")
        print(f"   Coins fetched : {result['coins_fetched']}")
        print(f"   Rows inserted : {result['rows_inserted']}")
        print(f"   Timestamp     : {result['timestamp']}")
    except Exception:
        print("\n[FAILED] Pipeline failed. Check logs for details.")
        sys.exit(1)
